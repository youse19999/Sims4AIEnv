"""Self-authored offline fixtures for overlay transport and safety helpers."""
import pathlib
import socket
import sys
import threading
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from external_app.operations import OperationGate
from external_app.protocol import encode, decode_line
from external_app.server import OverlayServer
from external_app.state import State
from sims4_overlay.client import GameClient
from sims4_overlay.lifecycle import Lifecycle


class ProtocolTests(unittest.TestCase):
    def test_ndjson_round_trip_and_limit(self):
        msg = {'v': 1, 'type': 'event', 'name': 'fixture'}
        self.assertEqual(decode_line(encode(msg)[:-1]), msg)
        with self.assertRaises(ValueError): encode({'x': 'z' * 70000})


class IntegrationTests(unittest.TestCase):
    def test_authenticated_client_ping_and_disconnect(self):
        state = State()
        server = OverlayServer(state, 'fixture-token', port=0)
        server.start()
        deadline = time.time() + 2
        while server.port == 0 and time.time() < deadline: time.sleep(.01)
        client = GameClient('fixture-token', port=server.port, retry_seconds=.1)
        client.start()
        try:
            deadline = time.time() + 2
            while not client.connected and time.time() < deadline: time.sleep(.01)
            self.assertTrue(client.connected)
            self.assertTrue(client.send({'v': 1, 'type': 'request', 'id': 'fixture-1', 'action': 'ping'}))
            response = client.incoming.get(timeout=2)
            self.assertEqual(response.get('result'), 'pong')
            self.assertTrue(response.get('ok'))
        finally:
            server.stop()
            client.stop()
        self.assertFalse(client.connected)

    def test_coalesced_requests_and_bad_token_rejection(self):
        state = State()
        server = OverlayServer(state, 'fixture-token', port=0)
        server.start()
        try:
            conn = socket.create_connection(('127.0.0.1', server.port), timeout=2)
            conn.settimeout(2)
            conn.sendall(encode({'v': 1, 'type': 'hello', 'token': 'wrong'}))
            self.assertEqual(decode_line(conn.recv(4096).split(b'\n', 1)[0])['code'], 'auth_failed')
            conn.close()

            conn = socket.create_connection(('127.0.0.1', server.port), timeout=2)
            conn.settimeout(2)
            conn.sendall(encode({'v': 1, 'type': 'hello', 'token': 'fixture-token'}))
            self.assertEqual(decode_line(conn.recv(4096).split(b'\n', 1)[0])['type'], 'welcome')
            batch = encode({'v': 1, 'type': 'request', 'id': 'a', 'action': 'ping'})
            batch += encode({'v': 1, 'type': 'request', 'id': 'b', 'action': 'ping'})
            conn.sendall(batch)
            data = b''
            while data.count(b'\n') < 2: data += conn.recv(4096)
            replies = [decode_line(line) for line in data.splitlines()]
            self.assertEqual([reply['id'] for reply in replies], ['a', 'b'])
            conn.close()
        finally:
            server.stop()

    def test_game_initiated_ping_and_snapshot_reach_external_state(self):
        state = State()
        server = OverlayServer(state, 'fixture-token', port=0)
        server.start()
        client = GameClient('fixture-token', port=server.port, retry_seconds=.1)
        client.start()
        try:
            deadline = time.time() + 2
            while not client.connected and time.time() < deadline: time.sleep(.01)
            self.assertTrue(client.connected)
            self.assertTrue(client.send({'v': 1, 'type': 'request', 'id': 'game-ping-1',
                                         'action': 'ping'}))
            deadline = time.time() + 2
            response = None
            while response is None and time.time() < deadline:
                try: message = client.incoming.get(timeout=.1)
                except Exception: continue
                if message.get('type') == 'response': response = message
            self.assertIsNotNone(response)
            self.assertEqual(response.get('result'), 'pong')
            self.assertTrue(client.send({'v': 1, 'type': 'event', 'event': 'active_sim',
                                         'zone_id': None, 'data': {'sim_id': 'fixture-17',
                                         'name': 'Fixture Sim', 'mood': 'Fixture mood',
                                         'needs': {'Hunger': 50.0}}}))
            deadline = time.time() + 2
            while state.snapshot()['active_sim'] is None and time.time() < deadline:
                time.sleep(.01)
            self.assertEqual(state.snapshot()['active_sim']['sim_id'], 'fixture-17')
        finally:
            client.stop()
            server.stop()

    def test_state_rejects_unshaped_data_and_operation_gate_is_mock_only(self):
        state = State()
        self.assertFalse(state.update({'type': 'event', 'event': 'active_sim', 'data': []}))
        self.assertTrue(state.update({'v': 1, 'type': 'event', 'event': 'active_sim',
                                      'zone_id': 'z1', 'data': {'sim_id': '17', 'name': 'Fixture'}}))
        self.assertEqual(state.snapshot()['active_sim']['name'], 'Fixture')
        gate = OperationGate()
        request = {'id': 'r1', 'action': 'overlay.ping', 'created_at': 100,
                   'zone_id': 'z1', 'sim_id': '17'}
        self.assertEqual(gate.validate(request, 'z1', '17', now=101), (True, 'validated_mock_only'))
        self.assertEqual(gate.validate(request, 'z1', '17', now=101)[1], 'duplicate_request')
        stale = dict(request, id='r2', zone_id='old')
        self.assertEqual(gate.validate(stale, 'z1', '17', now=101)[1], 'stale_zone')

    def test_lifecycle_invalidates_old_zone_generation(self):
        lifecycle = Lifecycle()
        generation = lifecycle.enter_zone(44)
        self.assertTrue(lifecycle.accepts('44', generation))
        lifecycle.enter_zone(45)
        self.assertFalse(lifecycle.accepts('44', generation))


if __name__ == '__main__': unittest.main()
