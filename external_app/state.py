"""Thread-safe read-only game state model; never invents connected data."""
import threading
import time


class State:
    def __init__(self, stale_after=6.0):
        self._lock = threading.Lock()
        self._connected = False
        self._last_seen = None
        self._stale_after = float(stale_after)
        self._sim = None
        self._zone_id = None
        self._generation = None

    def disconnected(self):
        with self._lock:
            self._connected = False
            self._sim = None
            self._zone_id = None
            self._generation = None

    def connected(self):
        with self._lock:
            self._connected = True

    def update(self, message):
        if message.get('type') != 'event' or message.get('event') != 'active_sim':
            return False
        data = message.get('data')
        if data is None:
            with self._lock:
                generation = message.get('generation')
                if (isinstance(generation, int) and self._generation is not None
                        and generation < self._generation):
                    return False
                self._sim = None
                self._zone_id = None
                self._generation = generation if isinstance(generation, int) else None
                self._last_seen = time.monotonic()
            return True
        if not isinstance(data, dict):
            return False
        sim_id = data.get('sim_id')
        if sim_id is not None and not isinstance(sim_id, str):
            return False
        with self._lock:
            generation = message.get('generation')
            if (isinstance(generation, int) and self._generation is not None
                    and generation < self._generation):
                return False
            self._sim = dict(data)
            self._zone_id = str(message.get('zone_id')) if message.get('zone_id') is not None else None
            self._generation = generation if isinstance(generation, int) else None
            self._last_seen = time.monotonic()
        return True

    def snapshot(self):
        with self._lock:
            stale = (self._connected and
                     (self._last_seen is None or
                      time.monotonic() - self._last_seen > self._stale_after))
            return {'connected': self._connected, 'last_seen': self._last_seen,
                    'stale': stale,
                    'active_sim': dict(self._sim) if self._sim is not None and not stale else None,
                    'zone_id': self._zone_id, 'generation': self._generation}
