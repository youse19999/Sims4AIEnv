from __future__ import print_function

import os
import re
import socket
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tuning_patch_library', 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tuning_patch_library', 'host'))
from tuning_patch_library import ipc_game
from ipc_server import IpcServer


class FakeAlarm(object):
    def __init__(self, owner, callback):
        self.owner, self.callback, self.cancelled = owner, callback, False
    def cancel(self):
        self.cancelled = True
    def fire(self):
        if not self.cancelled:
            self.callback()


class FakeAlarms(object):
    def add_alarm_real_time(self, owner, timespan, callback, **kwargs):
        self.alarm = FakeAlarm(owner, callback)
        return self.alarm


class FakeClock(object):
    @staticmethod
    def interval_in_real_seconds(value):
        return value


class TuningIpcTests(unittest.TestCase):
    def setUp(self):
        ipc_game.stop('test_reset')
        ipc_game._SEEN.clear()
        ipc_game._NAMESPACE.clear()

    def tearDown(self):
        ipc_game.stop('test_cleanup')

    def _request(self, server, alarm, code):
        holder = {}
        def submit():
            try:
                holder['result'] = server.send_code(code, timeout=4)
            except Exception as exc:
                holder['error'] = exc
        thread = threading.Thread(target=submit)
        thread.start()
        deadline = time.time() + 2
        while time.time() < deadline:
            client = ipc_game._CLIENT
            if client is not None and client.incoming:
                break
            time.sleep(0.01)
        alarm.fire()
        thread.join(4)
        self.assertFalse(thread.is_alive())
        self.assertNotIn('error', holder)
        return holder['result']

    def test_authenticated_loopback_exec_stdout_stderr_tuple_and_main_thread(self):
        server = IpcServer(port=0).start()
        port = server.port
        alarms = FakeAlarms()
        # The production game client uses its fixed port; point the fixture at the same test-only port.
        old_port = ipc_game.PORT
        ipc_game.PORT = port
        try:
            ipc_game.start(server.token, alarms, FakeClock)
            deadline = time.time() + 2
            while time.time() < deadline and not server.connected.is_set():
                time.sleep(0.01)
            self.assertTrue(server.connected.is_set())
            self.assertTrue(ipc_game._CLIENT.connected)
            result = self._request(server, alarms.alarm,
                                   "import threading\n_thread_name=threading.current_thread().name\nprint('hello')\nimport sys\nprint('detail', file=sys.stderr)\n_result=(7, 'raw')")
            self.assertTrue(result['ok'])
            self.assertEqual('hello\n', result['stdout'])
            self.assertEqual('detail\n', result['stderr'])
            self.assertEqual({'type': 'tuple', 'items': [7, 'raw']}, result['value'])
            self.assertEqual(threading.current_thread().name, ipc_game._NAMESPACE['_thread_name'])
        finally:
            ipc_game.PORT = old_port
            ipc_game.stop('test')
            server.stop()

    def test_exception_capture_duplicate_and_code_bounds(self):
        first = ipc_game._execute({'v': 1, 'type': 'request', 'action': 'exec',
                                   'id': 'same', 'code': "print('before')\nraise RuntimeError('fixture')"})
        self.assertFalse(first['ok'])
        self.assertEqual('before\n', first['stdout'])
        self.assertEqual('RuntimeError', first['error']['type'])
        self.assertIn('fixture', first['error']['message'])
        duplicate = ipc_game._execute({'v': 1, 'type': 'request', 'action': 'exec',
                                       'id': 'same', 'code': '_result=99'})
        self.assertFalse(duplicate['ok'])
        too_large = ipc_game._execute({'v': 1, 'type': 'request', 'action': 'exec',
                                       'id': 'large', 'code': 'x' * (ipc_game.MAX_CODE + 1)})
        self.assertFalse(too_large['ok'])

    def test_start_rejects_short_token_and_stop_cancels_alarm(self):
        alarms = FakeAlarms()
        result = ipc_game.start('short', alarms, FakeClock)
        self.assertIn('rejected', result)
        ipc_game.start('x' * 40, alarms, FakeClock)
        alarm = ipc_game._ALARM
        ipc_game.stop('manual')
        self.assertTrue(alarm.cancelled)
        self.assertIsNone(ipc_game._CLIENT)

    def test_wrong_token_is_rejected_and_request_count_is_bounded(self):
        server = IpcServer(port=0).start()
        client = ipc_game.GameClient('wrong-token-' + ('x' * 32))
        client.start()
        try:
            deadline = time.time() + 2
            while time.time() < deadline and client.error is None:
                time.sleep(0.01)
            self.assertIsNotNone(client.error)
            self.assertFalse(server.connected.is_set())
            ipc_game._REQUEST_COUNT = ipc_game.MAX_REQUESTS
            denied = ipc_game._execute({'v': 1, 'type': 'request', 'action': 'exec',
                                        'id': 'over-limit', 'code': '_result=1'})
            self.assertFalse(denied['ok'])
            self.assertEqual('RequestLimit', denied['error']['type'])
        finally:
            client.stop()
            server.stop()

    def test_default_token_is_lowercase_hex_and_first_authenticated_disconnect_closes_listener(self):
        server = IpcServer(port=0).start()
        self.assertRegex(server.token, r'^[0-9a-f]{64}$')
        client = socket.create_connection(('127.0.0.1', server.port), 1)
        client.sendall(b'{"v":1,"type":"hello","token":"' + server.token.encode('ascii') + b'"}\n')
        self.assertIn(b'"welcome"', client.recv(1024))
        client.close()
        deadline = time.time() + 2
        while time.time() < deadline and server.thread.is_alive():
            time.sleep(0.01)
        self.assertFalse(server.thread.is_alive())
        self.assertFalse(server.connected.is_set())
        server.stop()

    def test_request_ids_are_unique_across_authenticated_host_sessions(self):
        old_port = ipc_game.PORT
        ids = []
        try:
            for _ in range(2):
                server = IpcServer(port=0).start()
                ipc_game.PORT = server.port
                alarms = FakeAlarms()
                try:
                    ipc_game.start(server.token, alarms, FakeClock)
                    deadline = time.time() + 2
                    while time.time() < deadline and not server.connected.is_set():
                        time.sleep(0.01)
                    self.assertTrue(server.connected.is_set())
                    result = self._request(server, alarms.alarm, '_result=1')
                    ids.append(result['id'])
                    self.assertTrue(result['ok'])
                finally:
                    ipc_game.stop('session_test')
                    server.stop()
            self.assertNotEqual(ids[0], ids[1])
            self.assertLessEqual(max(map(len, ids)), 80)
            duplicate = ipc_game._execute({'v': 1, 'type': 'request', 'action': 'exec',
                                           'id': ids[0], 'code': '_result=2'})
            self.assertFalse(duplicate['ok'])
            self.assertEqual('duplicate request id', duplicate['error']['message'])
        finally:
            ipc_game.PORT = old_port


if __name__ == '__main__':
    unittest.main()
