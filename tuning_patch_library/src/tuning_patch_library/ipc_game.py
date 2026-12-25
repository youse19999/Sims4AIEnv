"""Opt-in loopback Python development IPC; exec is not a security sandbox."""
from __future__ import print_function

import collections
import atexit
import contextlib
import io
import json
import math
import socket
import threading
import time
import traceback

VERSION = 1
PORT = 47632
MAX_FRAME = 16384
MAX_CODE = 8192
MAX_OUTPUT = 4096
MAX_QUEUE = 16
MAX_IDS = 128
MAX_REQUESTS = 100
MAX_SESSION_SECONDS = 1800
_API_REGISTRY = {}
_CLIENT = None
_ALARM = None
_SEEN = collections.deque()
_NAMESPACE = {}
_ZONE_HOOK_CLASS = None
_REQUEST_COUNT = 0
_STARTED_AT = 0.0
_GAME_THREAD_ID = None


def _encode(message):
    raw = json.dumps(message, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    if len(raw) > MAX_FRAME:
        raise ValueError('frame too large')
    return raw + b'\n'


def _decode(raw):
    if len(raw) > MAX_FRAME:
        raise ValueError('frame too large')
    value = json.loads(raw.decode('utf-8'))
    if not isinstance(value, dict) or value.get('v') != VERSION:
        raise ValueError('invalid protocol')
    return value


def _safe_value(value, depth=0, budget=None):
    if budget is None:
        budget = [256]
    budget[0] -= 1
    if budget[0] < 0:
        return {'type': 'unsupported', 'reason': 'item_limit'}
    if depth > 8:
        return {'type': 'unsupported', 'reason': 'depth_limit'}
    if value is None or type(value) in (bool, int, str):
        if type(value) is str and len(value) > 2048:
            return value[:2048]
        if type(value) is int and abs(value) > 9007199254740991:
            return {'type': 'integer', 'value': str(value)}
        return value
    if type(value) is float:
        return value if math.isfinite(value) else {'type': 'float', 'value': 'nonfinite'}
    if type(value) in (list, tuple):
        items = []
        for item in value[:64]:
            items.append(_safe_value(item, depth + 1, budget))
        if len(value) > 64:
            items.append({'type': 'unsupported', 'reason': 'container_limit'})
        return {'type': 'tuple' if type(value) is tuple else 'list', 'items': items}
    if type(value) is dict:
        result = {}
        for key, item in list(value.items())[:64]:
            if type(key) is not str:
                return {'type': 'unsupported', 'reason': 'non_string_dict_key'}
            result[key[:128]] = _safe_value(item, depth + 1, budget)
        if len(value) > 64:
            result['_tpl_truncated'] = True
        return result
    return {'type': 'unsupported', 'class': type(value).__name__[:100]}


def _dispatch_api(payload):
    """Bounded structured API. Definitions and process registry are session-local."""
    from . import api
    op = payload.get('op')
    if op == 'search_tuning':
        import services, sims4.resources
        return api.search_tuning(sims4.resources.Types, services, payload.get('query', ''), payload.get('tuning_type', 'BUFF'), payload.get('limit', 25))
    if op == 'inspect_tuning':
        return api.inspect_tuning(make_live_adapter(), payload.get('manager', ''), payload.get('tuning_type', ''), payload.get('tuning_id', ''), payload.get('field', ''))
    if op in ('install', 'uninstall'):
        from .patches import validate_document
        from .runtime import install_patch, uninstall_patch
        document = payload.get('document')
        validate_document(document)
        game_version = payload.get('game_version', 'unknown')
        for patch in document['patches']:
            expected_game = patch['compatibility']['game']
            if expected_game not in ('unknown', game_version):
                raise ValueError('game version mismatch for ' + patch['id'])
        adapter = make_live_adapter()
        return (install_patch(document, adapter, _API_REGISTRY) if op == 'install'
                else uninstall_patch(document, adapter, _API_REGISTRY))
    if op == 'list':
        return {'status': 'known', 'items': [{'id': key, 'target_key': list(value['target_key'])}
                for key, value in sorted(_API_REGISTRY.items())]}
    if op in ('journal', 'register', 'show', 'remove', 'preview', 'validate'):
        raise ValueError('operation requires host-side store/CLI')
    raise ValueError('unsupported structured API operation')


def _execute(request):
    global _REQUEST_COUNT
    request_id = request.get('id')
    code = request.get('code')
    if not isinstance(request_id, str) or not request_id or len(request_id) > 80:
        return {'v': VERSION, 'type': 'error', 'code': 'invalid_id'}
    if request_id in _SEEN:
        return {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': False,
                'error': {'type': 'ValueError', 'message': 'duplicate request id'}}
    if _REQUEST_COUNT >= MAX_REQUESTS:
        return {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': False,
                'error': {'type': 'RequestLimit', 'message': 'session request limit reached'}}
    _REQUEST_COUNT += 1
    _SEEN.append(request_id)
    if len(_SEEN) > MAX_IDS:
        _SEEN.popleft()
    action = request.get('action')
    if action == 'api':
        try:
            payload = request.get('payload')
            if not isinstance(payload, dict):
                raise ValueError('payload must be an object')
            result_value = _dispatch_api(payload)
            return {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': True,
                    'value': _safe_value(result_value), 'stdout': '', 'stderr': ''}
        except BaseException as exc:
            return {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': False,
                    'stdout': '', 'stderr': '', 'error': {'type': type(exc).__name__[:100], 'message': str(exc)[:1000]}}
    if action != 'exec' or not isinstance(code, str) or len(code.encode('utf-8')) > MAX_CODE:
        return {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': False,
                'error': {'type': 'ValueError', 'message': 'invalid action or code size'}}
    stdout, stderr = io.StringIO(), io.StringIO()
    try:
        compiled = compile(code, '<tuning-patch-ipc>', 'exec')
        _NAMESPACE.pop('_result', None)
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exec(compiled, _NAMESPACE, _NAMESPACE)
        result = {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': True,
                  'value': _safe_value(_NAMESPACE.get('_result')),
                  'stdout': stdout.getvalue()[:MAX_OUTPUT],
                  'stderr': stderr.getvalue()[:MAX_OUTPUT]}
    except BaseException as exc:
        result = {'v': VERSION, 'type': 'result', 'id': request_id, 'ok': False,
                  'stdout': stdout.getvalue()[:MAX_OUTPUT],
                  'stderr': stderr.getvalue()[:MAX_OUTPUT],
                  'error': {'type': type(exc).__name__[:100],
                            'message': str(exc)[:1000],
                            'traceback': ''.join(traceback.format_exception(
                                type(exc), exc, exc.__traceback__))[-3000:]}}
    try:
        encoded = json.dumps(result, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    except Exception:
        encoded = b''
    if len(encoded) > MAX_FRAME:
        result['value'] = {'type': 'unsupported', 'reason': 'result_too_large'}
        result['stdout'] = result.get('stdout', '')[:2048]
        result['stderr'] = result.get('stderr', '')[:2048]
        if 'error' in result:
            result['error']['traceback'] = result['error'].get('traceback', '')[-1000:]
    return result


class GameClient(object):
    """Socket thread only handles bytes and bounded queues."""
    def __init__(self, token):
        self.token = token
        self.incoming = collections.deque()
        self.lock = threading.Lock()
        self.send_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.connected = False
        self.ever_connected = False
        self.error = None
        self.sock = None

    def start(self):
        self.thread = threading.Thread(target=self._run, name='tpl-ipc-client')
        self.thread.daemon = True
        self.thread.start()

    def _run(self):
        try:
            sock = socket.create_connection(('127.0.0.1', PORT), 1.0)
            self.sock = sock
            sock.settimeout(0.1)
            sock.sendall(_encode({'v': VERSION, 'type': 'hello', 'token': self.token}))
            buffer = bytearray()
            deadline = time.time() + 3.0
            while time.time() < deadline and not self.stop_event.is_set():
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    continue
                if not data:
                    raise IOError('server disconnected')
                buffer.extend(data)
                if len(buffer) > MAX_FRAME:
                    raise ValueError('frame too large')
                if b'\n' in buffer:
                    line, rest = buffer.split(b'\n', 1)
                    if rest:
                        raise ValueError('unexpected handshake data')
                    reply = _decode(line)
                    if reply.get('type') != 'welcome':
                        raise ValueError('authentication rejected')
                    break
            else:
                raise IOError('handshake timeout')
            self.connected = self.ever_connected = True
            buffer = bytearray()
            while not self.stop_event.is_set():
                try:
                    chunk = sock.recv(4096)
                    if not chunk:
                        raise IOError('server disconnected')
                    buffer.extend(chunk)
                    if len(buffer) > MAX_FRAME and b'\n' not in buffer:
                        raise ValueError('frame too large')
                    while b'\n' in buffer:
                        line, _, remainder = buffer.partition(b'\n')
                        buffer = bytearray(remainder)
                        request = _decode(line)
                        if request.get('type') != 'request':
                            raise ValueError('request expected')
                        with self.lock:
                            if len(self.incoming) >= MAX_QUEUE:
                                with self.send_lock:
                                    sock.sendall(_encode({'v': VERSION, 'type': 'result',
                                        'id': request.get('id'), 'ok': False,
                                        'error': {'type': 'QueueFull', 'message': 'main-thread queue full'}}))
                            else:
                                self.incoming.append(request)
                except socket.timeout:
                    continue
        except Exception as exc:
            self.error = type(exc).__name__
        finally:
            self.connected = False
            try:
                if self.sock is not None:
                    self.sock.close()
            except Exception:
                pass

    def pop(self):
        with self.lock:
            return self.incoming.popleft() if self.incoming else None

    def send(self, message):
        if not self.connected or self.sock is None:
            return False
        try:
            with self.send_lock:
                self.sock.sendall(_encode(message))
            return True
        except Exception:
            return False

    def stop(self):
        self.stop_event.set()
        try:
            if self.sock is not None:
                self.sock.shutdown(socket.SHUT_RDWR)
                self.sock.close()
        except Exception:
            pass
        if self.thread is not None:
            self.thread.join(0.5)


def _tick(*_args, **_kwargs):
    global _CLIENT, _GAME_THREAD_ID
    _GAME_THREAD_ID = threading.current_thread().ident
    client = _CLIENT
    if client is None:
        return
    if time.time() - _STARTED_AT > MAX_SESSION_SECONDS:
        stop('session_expired')
        return
    if client.error is not None and not client.ever_connected:
        stop('connection_failed')
        return
    if client.ever_connected and not client.connected:
        stop('connection_lost')
        return
    if not client.connected:
        return
    request = client.pop()
    if request is not None:
        client.send(_execute(request))


def start(token, alarms_module=None, clock_module=None):
    global _CLIENT, _ALARM, _REQUEST_COUNT, _STARTED_AT
    if not isinstance(token, str) or len(token) < 32 or len(token) > 128:
        return 'IPC start rejected: token must be 32–128 characters.'
    if _CLIENT is not None:
        return 'IPC already started; use tuning_patch_library.ipc_stop first.'
    if alarms_module is None:
        import alarms as alarms_module
    if clock_module is None:
        import clock as clock_module
    _install_zone_hook()
    client = GameClient(token)
    alarm = alarms_module.add_alarm_real_time(
        client, clock_module.interval_in_real_seconds(1), _tick,
        repeating=True, use_sleep_time=False, cross_zone=True)
    if alarm is None:
        return 'IPC start failed: real-time alarm was unavailable.'
    _CLIENT, _ALARM = client, alarm
    _REQUEST_COUNT = 0
    _STARTED_AT = time.time()
    client.start()
    return 'IPC connection requested on localhost port 47632; run ipc_status to check.'


def _install_zone_hook():
    global _ZONE_HOOK_CLASS
    if _ZONE_HOOK_CLASS is not None:
        return
    try:
        import zone
        zone_class = zone.Zone
        original = zone_class.on_teardown
    except Exception:
        return
    if getattr(zone_class, '_tpl_ipc_hook_installed', False):
        _ZONE_HOOK_CLASS = zone_class
        return
    def on_teardown(instance, *args, **kwargs):
        stop('zone_teardown')
        return original(instance, *args, **kwargs)
    zone_class.on_teardown = on_teardown
    zone_class._tpl_ipc_hook_installed = True
    _ZONE_HOOK_CLASS = zone_class


def status():
    if _CLIENT is None:
        return 'IPC stopped.'
    if _CLIENT.connected:
        return 'IPC connected; queued requests execute one per game-thread alarm.'
    return 'IPC connecting.' if not _CLIENT.ever_connected else 'IPC disconnected; stopping.'


def stop(reason='manual'):
    global _CLIENT, _ALARM
    client, alarm = _CLIENT, _ALARM
    _CLIENT = _ALARM = None
    if alarm is not None:
        try:
            alarm.cancel()
        except Exception:
            pass
    if client is not None:
        client.stop()
    return 'IPC stopped (%s).' % reason


def make_live_adapter():
    """Create the narrow live adapter; calls still require the IPC game thread."""
    from .runtime_adapter import LiveAdapter
    import services
    import sims4.resources
    return LiveAdapter(services, sims4.resources.Types,
                       lambda: threading.current_thread().ident == _GAME_THREAD_ID)


atexit.register(stop, 'game_shutdown')
