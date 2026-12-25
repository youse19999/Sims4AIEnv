"""Read-only command and game-thread sampling integration."""
import atexit
import json
import os
import threading
import time
import math
import traceback

from .client import GameClient

_LOCK = threading.Lock()
_CLIENT = None
_MONITOR = None
_STOP_MONITOR = None
_PING_NUMBER = 0
_LAST_LOGGED_SNAPSHOT = None
_LAST_NO_SIM_LOG = 0.0
_LOG_PATH = os.path.join(os.path.expanduser('~'), 'sims4_overlay_phase2_4.log')
_CONFIG_PATH = os.path.join(os.path.expanduser('~'), 'Documents',
                            'Electronic Arts', 'The Sims 4', 'sims4_overlay.json')
_LIFECYCLE = None
_ZONE_HOOK_CLASS = None
_ARMED_TARGET = None
_PENDING_OPERATIONS = []
_OPERATION_LOCK = threading.Lock()
_SEEN_OPERATION_IDS = set()
_SEEN_OPERATION_ORDER = []


def _exception_detail(exc):
    frames = traceback.extract_tb(exc.__traceback__)[-4:]
    return '%s frames=%s' % (type(exc).__name__, ','.join(
        '%s:%d' % (frame.name, frame.lineno) for frame in frames))


def _log(event, detail=None):
    try:
        line = '%s %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), event)
        if detail:
            line += ' ' + str(detail).replace('\r', ' ').replace('\n', ' ')[:512]
        with open(_LOG_PATH, 'a') as stream:
            stream.write(line + '\n')
    except Exception:
        pass


def _monitor_client(client, stopped):
    was_connected = False
    while not stopped.is_set():
        connected = client.connected
        if connected != was_connected:
            _log('connection_state', 'connected' if connected else 'disconnected')
            was_connected = connected
        try:
            message = client.incoming.get(timeout=0.2)
        except Exception:
            continue
        message_id = message.get('id')
        if message.get('type') == 'request' and message.get('action') == 'set_hunger':
            with _OPERATION_LOCK:
                if len(_PENDING_OPERATIONS) < 16:
                    _PENDING_OPERATIONS.append(message)
                else:
                    client.send({'v': 1, 'type': 'response', 'id': message_id,
                                 'ok': False, 'error': 'operation_queue_full'})
        elif (message.get('type') == 'response' and isinstance(message_id, str)
                and message_id.startswith('game-ping-')):
            _log('ping_response', str(message.get('result'))[:80])
        elif message.get('type') == 'error':
            _log('server_error', message.get('code', 'unknown'))


def connect():
    """Start/restart the loopback worker using a user-created local JSON config."""
    global _CLIENT, _MONITOR, _STOP_MONITOR
    with _LOCK:
        if _CLIENT is not None and _CLIENT.connected:
            if _LIFECYCLE is None:
                try:
                    start_tracking()
                except Exception as exc:
                    _log('tracking_start_error', _exception_detail(exc))
            return 'Already connected to the local overlay server.'
        if _CLIENT is not None:
            _CLIENT.stop()
        stop_tracking()
        try:
            with open(_CONFIG_PATH, 'r') as stream:
                config = json.load(stream)
            token = config.get('token')
            port = int(config.get('port', 47631))
            if not isinstance(token, str) or not token:
                raise ValueError('config token must be a non-empty string')
            if port < 1 or port > 65535:
                raise ValueError('config port must be between 1 and 65535')
        except Exception as exc:
            # Config parser errors can echo nearby text; keep the secret out of logs.
            _log('connect_config_error', type(exc).__name__)
            return 'Cannot read local config; see the overlay log.'
        client = GameClient(token, host='127.0.0.1', port=port,
                            on_error=lambda exc: _log('transport_error', '%s: %s' %
                                                      (type(exc).__name__, str(exc))))
        stopped = threading.Event()
        monitor = threading.Thread(target=_monitor_client, args=(client, stopped),
                                   name='s4-overlay-monitor')
        monitor.daemon = True
        client.start()
        monitor.start()
        _CLIENT, _MONITOR, _STOP_MONITOR = client, monitor, stopped
        _log('connect_requested', 'host=127.0.0.1 port=%d' % port)
        try:
            start_tracking()
        except Exception as exc:
            _log('tracking_start_error', _exception_detail(exc))
        return 'Local connection started; run sims4_overlay.status to check it.'


def disconnect():
    global _CLIENT, _MONITOR, _STOP_MONITOR
    with _LOCK:
        client, monitor, stopped = _CLIENT, _MONITOR, _STOP_MONITOR
        _CLIENT = _MONITOR = _STOP_MONITOR = None
    disarm_mutations('disconnect')
    stop_tracking()
    if stopped is not None:
        stopped.set()
    if client is not None:
        client.stop()
    if monitor is not None:
        monitor.join(timeout=0.5)
    _log('disconnect_requested')
    return 'Local overlay connection stopped.'


def ping():
    global _PING_NUMBER
    client = _CLIENT
    if client is None or not client.connected:
        return 'Not connected; run sims4_overlay.connect first.'
    with _LOCK:
        _PING_NUMBER += 1
        request_id = 'game-ping-%d' % _PING_NUMBER
    if not client.send({'v': 1, 'type': 'request', 'id': request_id, 'action': 'ping'}):
        _log('ping_queue_full')
        return 'Ping queue is full; try again shortly.'
    _log('ping_sent', request_id)
    return 'Ping sent; check the overlay log for ping_response.'


def send_snapshot(snapshot, zone_id=None, generation=None):
    client = _CLIENT
    if client is None or not client.connected:
        return False
    message = {'v': 1, 'type': 'event', 'event': 'active_sim',
               'zone_id': str(zone_id) if zone_id is not None else None,
               'generation': generation, 'data': snapshot}
    sent = client.send(message)
    if sent:
        global _LAST_LOGGED_SNAPSHOT
        if snapshot != _LAST_LOGGED_SNAPSHOT:
            _log_snapshot(snapshot)
            _LAST_LOGGED_SNAPSHOT = dict(snapshot) if isinstance(snapshot, dict) else snapshot
    return sent


def send_no_active_sim(zone_id=None, generation=None):
    global _LAST_NO_SIM_LOG
    client = _CLIENT
    if client is None or not client.connected:
        return False
    sent = client.send({'v': 1, 'type': 'event', 'event': 'active_sim',
                        'zone_id': str(zone_id) if zone_id is not None else None,
                        'generation': generation, 'data': None})
    if sent:
        now = time.monotonic()
        if now - _LAST_NO_SIM_LOG >= 30.0:
            _log('no_active_sim')
            _LAST_NO_SIM_LOG = now
    return sent


def _safe_field(value, limit=80):
    return str(value).replace('\r', ' ').replace('\n', ' ')[:limit]


def _log_snapshot(snapshot):
    """Record only the fields sent to the local panel; never include config/token."""
    if not isinstance(snapshot, dict):
        return
    needs = snapshot.get('needs')
    safe_needs = []
    if isinstance(needs, dict):
        for key, value in list(needs.items())[:6]:
            if key in ('motive_Hunger', 'motive_Hygiene', 'motive_Social',
                       'motive_Bladder', 'motive_Fun', 'motive_Energy') and isinstance(value, (int, float)):
                safe_needs.append('%s=%.2f' % (_safe_field(key, 32), value))
    _log('snapshot_sent', 'sim_id=%s name=%s mood=%s needs=%s' % (
        _safe_field(snapshot.get('sim_id') or 'unavailable'),
        _safe_field(snapshot.get('name') or 'unavailable'),
        _safe_field(snapshot.get('mood') or 'unavailable'),
        ','.join(safe_needs) if safe_needs else 'unavailable'))


def start_tracking():
    global _LIFECYCLE
    from .runtime import start_tracking as start
    _install_zone_hooks()
    _LIFECYCLE = start(
        send_snapshot, send_no_active_sim, _log,
        connection_reader=lambda: bool(_CLIENT is not None and _CLIENT.connected))
    return _LIFECYCLE


def _install_zone_hooks():
    """Use existing Zone lifecycle entry points, always on the game thread."""
    global _ZONE_HOOK_CLASS
    if _ZONE_HOOK_CLASS is not None:
        return
    try:
        import zone as zone_module
        zone_class = zone_module.Zone
        original_teardown = zone_class.on_teardown
        original_loaded = zone_class.on_loading_screen_animation_finished
    except Exception as exc:
        _log('zone_hook_unavailable', type(exc).__name__)
        return
    if getattr(zone_class, '_s4_overlay_hooks_installed', False):
        _ZONE_HOOK_CLASS = zone_class
        return

    def on_teardown(instance, *args, **kwargs):
        tracker = _LIFECYCLE
        if tracker is not None:
            try:
                tracker.zone_teardown()
            except Exception as exc:
                _log('zone_teardown_hook_error', type(exc).__name__)
        return original_teardown(instance, *args, **kwargs)

    def on_loaded(instance, *args, **kwargs):
        result = original_loaded(instance, *args, **kwargs)
        tracker = _LIFECYCLE
        if tracker is not None:
            try:
                tracker.zone_loaded()
            except Exception as exc:
                _log('zone_loaded_hook_error', type(exc).__name__)
        return result

    zone_class.on_teardown = on_teardown
    zone_class.on_loading_screen_animation_finished = on_loaded
    zone_class._s4_overlay_hooks_installed = True
    _ZONE_HOOK_CLASS = zone_class
    _log('zone_hooks_installed', 'on_teardown,on_loading_screen_animation_finished')


def stop_tracking():
    global _LIFECYCLE
    lifecycle, _LIFECYCLE = _LIFECYCLE, None
    if lifecycle is not None:
        lifecycle.stop()


def arm_mutations():
    """Explicitly arm one currently active Sim for this exact generation."""
    global _ARMED_TARGET
    lifecycle = _LIFECYCLE
    if lifecycle is None or not _CLIENT or not _CLIENT.connected:
        return 'Cannot arm: connect and wait for live tracking first.'
    sim, sim_id, _household, zone_id, _paused = __import__(
        'sims4_overlay.runtime', fromlist=['_read_identity'])._read_identity(
            __import__('services'))
    if sim is None or sim_id is None or zone_id is None:
        return 'Cannot arm: no active Sim in a loaded zone.'
    _ARMED_TARGET = (sim_id, zone_id, lifecycle.generation)
    _log('mutation_arm_enabled', 'sim=%s zone=%s generation=%d' % _ARMED_TARGET)
    return 'Opt-in test control armed for the current active Sim; it ends on any lifecycle change.'


def disarm_mutations(reason='manual'):
    global _ARMED_TARGET
    if _ARMED_TARGET is not None:
        _log('mutation_arm_disabled', reason)
    _ARMED_TARGET = None


def _handle_game_operation(request):
    client = _CLIENT
    request_id = request.get('id')
    def reply(ok, error=None, result=None):
        if client is not None:
            response = {'v': 1, 'type': 'response', 'id': request_id, 'ok': bool(ok)}
            if error: response['error'] = error
            if result is not None: response['result'] = result
            client.send(response)
    if not isinstance(request_id, str) or not request_id or len(request_id) > 80:
        reply(False, 'invalid_id'); return
    if request_id in _SEEN_OPERATION_IDS:
        reply(False, 'duplicate_request'); return
    _SEEN_OPERATION_IDS.add(request_id); _SEEN_OPERATION_ORDER.append(request_id)
    if len(_SEEN_OPERATION_ORDER) > 1024:
        _SEEN_OPERATION_IDS.discard(_SEEN_OPERATION_ORDER.pop(0))
    if request.get('action') != 'set_hunger': reply(False, 'operation_not_allowed'); return
    try:
        age = time.time() - float(request.get('created_at'))
        if not math.isfinite(age) or age < 0 or age > 5.0:
            reply(False, 'expired_request'); return
    except (TypeError, ValueError, OverflowError):
        reply(False, 'invalid_timestamp'); return
    target = _ARMED_TARGET
    if target is None: reply(False, 'not_armed'); return
    try:
        from .runtime import _read_identity
        import services
        sim, sim_id, _household, zone_id, _paused = _read_identity(services)
    except Exception:
        reply(False, 'sim_unavailable'); return
    lifecycle = _LIFECYCLE
    if (lifecycle is None or (sim_id, zone_id, lifecycle.generation) != target
            or request.get('sim_id') != target[0]
            or request.get('zone_id') != target[1]
            or request.get('generation') != target[2]):
        disarm_mutations('target_changed')
        reply(False, 'stale_target'); return
    value = request.get('value')
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        reply(False, 'invalid_value'); return
    if not math.isfinite(float(value)):
        reply(False, 'invalid_value'); return
    tracker = getattr(getattr(sim, 'sim_info', sim), 'commodity_tracker', None)
    if tracker is None: tracker = getattr(sim, 'commodity_tracker', None)
    getter = getattr(tracker, 'get_all_commodities', None) if tracker is not None else None
    if not callable(getter): reply(False, 'hunger_unavailable'); return
    hunger = None
    for statistic in getter():
        stat_type = getattr(statistic, 'stat_type', None) or type(statistic)
        if getattr(stat_type, '__name__', '') == 'motive_Hunger':
            hunger = statistic; break
    if hunger is None or not callable(getattr(hunger, 'set_value', None)):
        reply(False, 'hunger_unavailable'); return
    lower, upper = getattr(hunger, 'min_value', None), getattr(hunger, 'max_value', None)
    try:
        if lower is None or upper is None or not float(lower) <= float(value) <= float(upper):
            reply(False, 'value_out_of_range'); return
    except (TypeError, ValueError, OverflowError):
        reply(False, 'invalid_value'); return
    try:
        hunger.set_value(float(value))
    except Exception:
        reply(False, 'mutation_failed'); return
    reply(True, result={'sim_id': target[0], 'generation': target[2],
                        'need': 'motive_Hunger', 'value': float(value)})


def process_game_operations():
    """Drain bounded inbound requests on the recurring game-thread alarm."""
    with _OPERATION_LOCK:
        batch = _PENDING_OPERATIONS[:]
        del _PENDING_OPERATIONS[:]
    for request in batch:
        _handle_game_operation(request)


def status_text():
    client = _CLIENT
    return 'Sims4 overlay v10 loaded; local server %s; read-only telemetry active.' % (
        'connected' if client is not None and client.connected else 'disconnected')


atexit.register(disconnect)
