"""One-controller localhost NDJSON server for Tuning Patch Library IPC."""
from __future__ import print_function

import hmac
import json
import queue
import secrets
import socket
import threading
import time

VERSION = 1
PORT = 47632
MAX_FRAME = 16384
MAX_CODE = 8192


def _encode(value):
    raw = json.dumps(value, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    if len(raw) > MAX_FRAME:
        raise ValueError('frame too large')
    return raw + b'\n'


def _read_one(sock, buffer, deadline=None):
    while b'\n' not in buffer:
        if deadline is not None and time.time() >= deadline:
            raise TimeoutError('timed out waiting for frame')
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError('game client disconnected')
        buffer.extend(chunk)
        if len(buffer) > MAX_FRAME:
            raise ValueError('frame too large')
    line, _, rest = buffer.partition(b'\n')
    if len(line) > MAX_FRAME or rest:
        raise ValueError('invalid frame boundary')
    buffer.clear()
    value = json.loads(line.decode('utf-8'))
    if not isinstance(value, dict) or value.get('v') != VERSION:
        raise ValueError('invalid protocol frame')
    return value


class IpcServer(object):
    """A small reusable API. Stop closes listener and game connection."""
    def __init__(self, token=None, host='127.0.0.1', port=PORT):
        if host != '127.0.0.1':
            raise ValueError('server must bind loopback only')
        self.token = token if token is not None else secrets.token_hex(32)
        if not isinstance(self.token, str) or len(self.token) < 32 or len(self.token) > 128:
            raise ValueError('token must be 32–128 characters')
        self.host, self.port = host, int(port)
        self.listener = None
        self.conn = None
        self.thread = None
        self.stop_event = threading.Event()
        self.ready = threading.Event()
        self.connected = threading.Event()
        self.result_queue = queue.Queue(maxsize=64)
        self.send_lock = threading.Lock()
        self.request_lock = threading.Lock()
        self.sequence = 0
        self.request_prefix = 'host-' + secrets.token_hex(8)
        self.error = None
        self._buffer = bytearray()

    def start(self):
        self.thread = threading.Thread(target=self._serve, name='tpl-ipc-server', daemon=True)
        self.thread.start()
        if not self.ready.wait(2.0):
            raise RuntimeError('listener did not start')
        if self.error:
            raise OSError(self.error)
        return self

    def _serve(self):
        try:
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((self.host, self.port))
            self.port = listener.getsockname()[1]
            listener.listen(2)
            listener.settimeout(0.2)
            self.listener = listener
            self.ready.set()
            while not self.stop_event.is_set() and not self.connected.is_set():
                try:
                    conn, peer = listener.accept()
                except socket.timeout:
                    continue
                if peer[0] != '127.0.0.1':
                    conn.close()
                    continue
                conn.settimeout(0.2)
                authenticated = False
                try:
                    hello = _read_one(conn, bytearray(), time.time() + 3.0)
                    given = hello.get('token')
                    valid = (hello.get('type') == 'hello' and isinstance(given, str)
                             and hmac.compare_digest(given, self.token))
                    if not valid:
                        conn.sendall(_encode({'v': VERSION, 'type': 'error', 'code': 'authentication_failed'}))
                        conn.close()
                        continue
                    conn.sendall(_encode({'v': VERSION, 'type': 'welcome'}))
                    authenticated = True
                    self.conn = conn
                    self.connected.set()
                    self._read_responses(conn)
                except (OSError, ValueError, UnicodeError, TimeoutError, ConnectionError) as exc:
                    if not self.stop_event.is_set():
                        self.error = type(exc).__name__
                finally:
                    if self.conn is conn:
                        self.conn = None
                        self.connected.clear()
                    try:
                        conn.close()
                    except Exception:
                        pass
                if authenticated:
                    # A session is single-connection even after an authenticated disconnect.
                    break
            listener.close()
        except Exception as exc:
            self.error = type(exc).__name__
            self.ready.set()
        finally:
            self.connected.clear()

    def _read_responses(self, conn):
        while not self.stop_event.is_set():
            try:
                response = _read_one(conn, self._buffer)
            except socket.timeout:
                continue
            if response.get('type') not in ('result', 'error'):
                raise ValueError('unexpected game frame')
            if not isinstance(response.get('id'), str) and response.get('type') != 'error':
                raise ValueError('result id missing')
            try:
                self.result_queue.put_nowait(response)
            except queue.Full:
                raise ValueError('result queue full')

    def send_api(self, operation, payload=None, timeout=30.0):
        if not isinstance(operation, str) or not operation or len(operation) > 40:
            raise ValueError('invalid operation')
        if payload is None: payload = {}
        if not isinstance(payload, dict): raise ValueError('payload must be a JSON object')
        if set(payload).intersection(('action', 'op', 'v', 'id', 'type')):
            raise ValueError('payload contains reserved protocol keys')
        request = {'action': 'api', 'payload': dict(payload, op=operation)}
        return self._send_request(request, timeout)

    def send_code(self, code, timeout=30.0):
        if not isinstance(code, str) or not code.strip():
            raise ValueError('code must be non-empty text')
        if len(code.encode('utf-8')) > MAX_CODE:
            raise ValueError('code exceeds 8192 bytes')
        return self._send_request({'action': 'exec', 'code': code}, timeout)

    def _send_request(self, request, timeout):
        if not self.connected.is_set():
            raise ConnectionError('game client is not connected')
        with self.request_lock:
            self.sequence += 1
            request_id = '%s-%d' % (self.request_prefix, self.sequence)
            request.update({'v': VERSION, 'type': 'request', 'id': request_id})
            raw = _encode(request)
            with self.send_lock:
                self.conn.sendall(raw)
            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    response = self.result_queue.get(timeout=max(0.01, deadline - time.time()))
                except queue.Empty:
                    break
                if response.get('id') == request_id:
                    return response
            raise TimeoutError('no result arrived before wait deadline; running code cannot be cancelled')

    def stop(self):
        self.stop_event.set()
        for sock in (self.conn, self.listener):
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    sock.close()
                except Exception:
                    pass
        if self.thread is not None:
            self.thread.join(1.0)
