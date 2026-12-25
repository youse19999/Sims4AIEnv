"""Loopback-only single-session TCP server with bounded NDJSON handling."""
import collections
import secrets
import socket
import threading
import time

from .protocol import PROTOCOL_VERSION, MAX_FRAME_BYTES, encode, decode_line


class OverlayServer:
    def __init__(self, state, token, host='127.0.0.1', port=47631,
                 accept_timeout=0.25, io_timeout=1.0):
        if host != '127.0.0.1':
            raise ValueError('server must bind to 127.0.0.1')
        if not token:
            raise ValueError('a session token is required')
        self.state, self.token = state, token
        self.host, self.port = host, port
        self.accept_timeout, self.io_timeout = accept_timeout, io_timeout
        self._stop = threading.Event()
        self._thread = None
        self._sock = None
        self._ready = threading.Event()
        self._start_error = None
        self._outgoing = collections.deque(maxlen=128)
        self._lock = threading.Lock()
        self._request_number = 0
        self._request_prefix = secrets.token_hex(8)
        self._operation_results = {}

    def start(self):
        self._thread = threading.Thread(target=self._run, name='overlay-server', daemon=True)
        self._thread.start()
        if not self._ready.wait(2.0):
            raise RuntimeError('server did not become ready')
        if self._start_error:
            raise RuntimeError('server failed to start: %s' % self._start_error)

    def stop(self):
        self._stop.set()
        if self._sock:
            try: self._sock.close()
            except OSError: pass
        if self._thread:
            self._thread.join(timeout=2.0)

    def request_set_hunger(self, value, sim_id, zone_id, generation):
        """Queue a single explicit UI request for the authenticated game client."""
        with self._lock:
            self._request_number += 1
            request_id = 'panel-hunger-%s-%d' % (self._request_prefix, self._request_number)
            if len(self._outgoing) >= 16:
                return False, 'queue_full'
            self._outgoing.append({'v': PROTOCOL_VERSION, 'type': 'request',
                                   'id': request_id, 'action': 'set_hunger',
                                   'sim_id': sim_id, 'zone_id': zone_id,
                                   'generation': generation, 'value': value,
                                   'created_at': time.time()})
        return True, request_id

    def operation_result(self, request_id):
        with self._lock:
            return self._operation_results.pop(request_id, None)

    def _run(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock = server
        try:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            self.port = server.getsockname()[1]
            server.listen(1)
            server.settimeout(self.accept_timeout)
            self._ready.set()
            while not self._stop.is_set():
                try: conn, _addr = server.accept()
                except socket.timeout: continue
                except OSError: break
                try: self._session(conn)
                except (OSError, ValueError, UnicodeError): pass
                finally:
                    self.state.disconnected()
                    try: conn.close()
                    except OSError: pass
        except OSError as exc:
            self._start_error = exc
            self._ready.set()
        finally:
            try: server.close()
            except OSError: pass

    def _read_message(self, conn, buffer):
        while True:
            newline = buffer.find(b'\n')
            if newline >= 0:
                if newline > MAX_FRAME_BYTES:
                    raise ValueError('frame exceeds configured limit')
                line = bytes(buffer[:newline])
                del buffer[:newline + 1]
                return decode_line(line)
            if len(buffer) > MAX_FRAME_BYTES:
                raise ValueError('frame exceeds configured limit')
            chunk = conn.recv(4096)
            if not chunk:
                raise OSError('peer disconnected')
            buffer.extend(chunk)

    def _session(self, conn):
        conn.settimeout(self.io_timeout)
        buffer = bytearray()
        hello = self._read_message(conn, buffer)
        if hello.get('type') != 'hello' or hello.get('token') != self.token:
            print('%s auth_failed peer=%s' % (time.strftime('%Y-%m-%d %H:%M:%S'), conn.getpeername()[0]))
            conn.sendall(encode({'v': PROTOCOL_VERSION, 'type': 'error', 'code': 'auth_failed'}))
            return
        conn.sendall(encode({'v': PROTOCOL_VERSION, 'type': 'welcome'}))
        self.state.connected()
        print('%s authenticated peer=%s' % (time.strftime('%Y-%m-%d %H:%M:%S'), conn.getpeername()[0]))
        while not self._stop.is_set():
            try:
                message = self._read_message(conn, buffer)
            except socket.timeout:
                continue
            if message.get('type') == 'request' and message.get('action') == 'ping':
                conn.sendall(encode({'v': PROTOCOL_VERSION, 'type': 'response',
                                     'id': message.get('id'), 'ok': True, 'result': 'pong'}))
                print('%s ping_pong id=%s' % (time.strftime('%Y-%m-%d %H:%M:%S'),
                                               str(message.get('id'))[:80]))
            else:
                if (message.get('type') == 'response'
                        and isinstance(message.get('id'), str)
                        and message.get('id', '').startswith('panel-hunger-')):
                    with self._lock:
                        self._operation_results[message['id']] = {
                            'ok': bool(message.get('ok')),
                            'error': message.get('error'), 'result': message.get('result')}
                        if len(self._operation_results) > 64:
                            self._operation_results.pop(next(iter(self._operation_results)))
                if self.state.update(message):
                    print('%s active_sim_snapshot_received' % time.strftime('%Y-%m-%d %H:%M:%S'))
            with self._lock:
                outgoing = self._outgoing.popleft() if self._outgoing else None
            if outgoing is not None:
                conn.sendall(encode(outgoing))
