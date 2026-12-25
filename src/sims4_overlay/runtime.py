"""Game-thread polling for read-only telemetry and lifecycle invalidation."""
import clock
import traceback
from .telemetry import active_sim_snapshot


def _read_identity(services_module):
    sim = services_module.get_active_sim()
    if sim is None:
        sim_id = household_id = None
    else:
        info = getattr(sim, 'sim_info', None) or sim
        raw_id = getattr(info, 'id', None)
        sim_id = str(raw_id) if raw_id is not None else None
        household = getattr(sim, 'household_id', None)
        if household is None:
            household = getattr(info, 'household_id', None)
        household_id = str(household) if household is not None else None
    zone = getattr(services_module, 'current_zone', None)
    try:
        zone = zone() if callable(zone) else zone
    except Exception:
        zone = None
    zone_id = getattr(zone, 'id', None) if zone is not None else None
    if zone_id is None:
        getter = getattr(services_module, 'current_zone_id', None)
        try:
            zone_id = getter() if callable(getter) else getter
        except Exception:
            zone_id = None
    clock_getter = getattr(services_module, 'game_clock_service', None)
    try:
        clock = clock_getter() if callable(clock_getter) else None
        # GameClockService exposes clock_speed as a property.  Its enum has
        # PAUSED == 0; is_time_paused is not part of this API.
        speed = getattr(clock, 'clock_speed', None) if clock is not None else None
        paused = (int(speed) == 0) if speed is not None else None
    except Exception:
        paused = None
    return sim, sim_id, household_id, str(zone_id) if zone_id is not None else None, paused


class ReadOnlyTracker:
    """tick() is called only by the game alarm/main thread."""
    def __init__(self, services_module, snapshot_reader, send_snapshot,
                 send_empty, logger, interval=2.0, connection_reader=None):
        self.services = services_module
        self.snapshot_reader = snapshot_reader
        self.send_snapshot = send_snapshot
        self.send_empty = send_empty
        self.logger = logger
        self.interval = interval
        self.connection_reader = connection_reader or (lambda: True)
        self.last_connected = None
        self.generation = 0
        self.key = None
        self.last_snapshot = None
        self.stopped = False
        self.alarm_handle = None
        self._ticks = 0

    def tick(self, *_args, **_kwargs):
        if self.stopped:
            return
        try:
            connected = bool(self.connection_reader())
            if connected != self.last_connected:
                self.last_connected = connected
                self.generation += 1
                self.last_snapshot = None
                self.logger('connection_generation', 'connected=%s generation=%d' %
                            (connected, self.generation))
            sim, sim_id, household_id, zone_id, paused = _read_identity(self.services)
            key = (zone_id, household_id, sim_id, paused)
            if key != self.key:
                self.key = key
                self.generation += 1
                self.last_snapshot = None
                self.logger('lifecycle_generation', 'generation=%d zone=%s household=%s sim=%s paused=%s' %
                            (self.generation, zone_id, household_id, sim_id, paused))
            # Inbound operation dispatch only runs from this game-thread alarm.
            try:
                from .integration import process_game_operations, _ARMED_TARGET, disarm_mutations
                if _ARMED_TARGET is not None and _ARMED_TARGET != (sim_id, zone_id, self.generation):
                    disarm_mutations('lifecycle_changed')
                process_game_operations()
            except Exception as exc:
                self.logger('operation_dispatch_error', type(exc).__name__)
            if not connected:
                return
            if sim is None:
                if self.send_empty(zone_id, self.generation):
                    self.last_snapshot = 'no-active-sim'
                return
            snapshot = self.snapshot_reader(self.services)
            # Every successful sample is a heartbeat.  This lets the external
            # panel distinguish a live unchanged Sim from a dead sampler.
            if self.send_snapshot(snapshot, zone_id, self.generation):
                self.last_snapshot = snapshot
        except Exception as exc:
            frames = traceback.extract_tb(exc.__traceback__)[-4:]
            detail = '%s frames=%s' % (type(exc).__name__, ','.join(
                '%s:%d' % (frame.name, frame.lineno) for frame in frames))
            self.logger('tracking_error', detail)

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        handle = self.alarm_handle
        cancel = getattr(handle, 'cancel', None)
        if callable(cancel):
            try:
                cancel()
            except Exception:
                pass
        self.generation += 1
        self.logger('tracking_stopped', 'generation=%d' % self.generation)

    def zone_teardown(self, *_args, **_kwargs):
        """Invalidate old-zone data before EA begins dismantling its services."""
        zone_id = self.key[0] if self.key else None
        self.generation += 1
        try:
            from .integration import disarm_mutations
            disarm_mutations('zone_teardown')
        except Exception:
            pass
        self.key = None
        self.last_snapshot = None
        if self.connection_reader() and self.send_empty(zone_id, self.generation):
            self.last_snapshot = 'no-active-sim'
        self.logger('zone_teardown', 'generation=%d zone=%s' %
                    (self.generation, zone_id))

    def zone_loaded(self, *_args, **_kwargs):
        """Rearm the alarm after loading; cross-zone alarms may be discarded."""
        handle = self.alarm_handle
        cancel = getattr(handle, 'cancel', None)
        if callable(cancel):
            try:
                cancel()
            except Exception:
                pass
        self.stopped = False
        self.alarm_handle = None
        self.generation += 1
        self.key = None
        self.last_snapshot = None
        timespan = clock.interval_in_real_seconds(max(1, int(round(self.interval))))
        import alarms
        self.alarm_handle = alarms.add_alarm_real_time(
            self, timespan, self.tick, repeating=True,
            use_sleep_time=False, cross_zone=True)
        self.logger('tracking_alarm_rescheduled', 'handle=%s repeating=True cross_zone=True' %
                    ('available' if self.alarm_handle is not None else 'none'))
        if self.alarm_handle is not None:
            self.tick()


def start_tracking(send_snapshot, send_empty, logger, services_module=None,
                   alarms_module=None, interval=2.0, connection_reader=None):
    """Schedule a small recurring callback; the worker thread never reads game APIs."""
    if services_module is None:
        import services as services_module
    if alarms_module is None:
        import alarms as alarms_module
    tracker = ReadOnlyTracker(services_module, active_sim_snapshot,
                              send_snapshot, send_empty, logger, interval,
                              connection_reader)
    timespan = clock.interval_in_real_seconds(max(1, int(round(interval))))
    tracker.alarm_handle = alarms_module.add_alarm_real_time(
        tracker, timespan, tracker.tick, repeating=True,
        use_sleep_time=False, cross_zone=True)
    logger('tracking_alarm_scheduled', 'handle=%s repeating=True cross_zone=True' %
           ('none' if tracker.alarm_handle is None else 'available'))
    if tracker.alarm_handle is None:
        raise RuntimeError('real-time alarm scheduling returned no handle')
    tracker.tick()
    return tracker
