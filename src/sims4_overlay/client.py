"""Non-blocking-to-game-thread TCP worker. Game APIs must stay in tick()."""
import collections
import json
import queue
import socket
import threading
import time

from .protocol import VERSION, MAX_FRAME, encode, decode


class GameClient:
    def __init__(self, token, host='127.0.0.1', port=47631, out_capacity=128,
                 in_capacity=128, connect_timeout=0.5, retry_seconds=2.0,
                 on_error=None):
        if host != '127.0.0.1':
            raise ValueError('client may only connect to 127.0.0.1')
        if not token:
            raise ValueError('session token required')
        self.token, self.host, self.port = token, host, port
        self.connect_timeout, self.retry_seconds = connect_timeout, retry_seconds
        self.on_error = on_error
        self.outgoing = queue.Queue(maxsize=out_capacity)
        self.incoming = queue.Queue(maxsize=in_capacity)
        self._stop = threading.Event()
        self._thread = None
        self.connected = False

    def start(self):
        if self._thread and self._thread.is_alive(): return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name='s4-overlay-client')
        self._thread.daemon = True
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread: self._thread.join(timeout=1.0)

    def send(self, message):
        try:
            self.outgoing.put_nowait(message)
            return True
        except queue.Full:
            return False

    def _put_incoming(self, message):
        try: self.incoming.put_nowait(message)
        except queue.Full:
            try: self.incoming.get_nowait()
            except queue.Empty: pass
            try: self.incoming.put_nowait(message)
            except queue.Full: pass

    def _run(self):
        while not self._stop.is_set():
            try:
                self._session()
            except (OSError, ValueError, UnicodeError) as exc:
                self.connected = False
                if self.on_error:
                    try:
                        self.on_error(exc)
                    except Exception:
                        pass
                self._stop.wait(self.retry_seconds)

    def _session(self):
        sock = socket.create_connection((self.host, self.port), self.connect_timeout)
        sock.settimeout(0.1)
        sock.sendall(encode({'v': VERSION, 'type': 'hello', 'token': self.token}))
        buffer = bytearray()
        welcome = self._read(sock, buffer, deadline=time.time() + 2.0)
        if welcome.get('type') != 'welcome': raise ValueError('server rejected session')
        self.connected = True
        try:
            while not self._stop.is_set():
                try:
                    message = self._read(sock, buffer)
                    self._put_incoming(message)
                    if message.get('type') == 'request' and message.get('action') == 'ping':
                        self.send({'v': VERSION, 'type': 'response', 'id': message.get('id'),
                                   'ok': True, 'result': 'pong'})
                except socket.timeout:
                    pass
                try: outgoing = self.outgoing.get_nowait()
                except queue.Empty: continue
                sock.sendall(encode(outgoing))
        finally:
            self.connected = False
            sock.close()

    def _read(self, sock, buffer, deadline=None):
        while True:
            newline = buffer.find(b'\n')
            if newline >= 0:
                if newline > MAX_FRAME: raise ValueError('frame too large')
                line = bytes(buffer[:newline])
                del buffer[:newline + 1]
                return decode(line)
            if deadline is not None and time.time() >= deadline:
                raise socket.timeout()
            try: chunk = sock.recv(4096)
            except socket.timeout:
                if deadline is None: raise
                continue
            if not chunk: raise OSError('server disconnected')
            buffer.extend(chunk)
            if buffer.find(b'\n') < 0 and len(buffer) > MAX_FRAME:
                raise ValueError('frame too large')
