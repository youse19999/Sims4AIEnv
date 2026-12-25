"""Owned fake-runtime tests for the opt-in, game-thread operation guard."""
import pathlib
import sys
import types
import unittest
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import sims4_overlay.integration as integration
from sims4_overlay.client import GameClient
from external_app.server import OverlayServer
from external_app.state import State


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.old_client = integration._CLIENT
        self.old_lifecycle = integration._LIFECYCLE
        self.old_target = integration._ARMED_TARGET
        self.old_services = sys.modules.get('services')
        self.responses = []
        self.request_number = 0
        integration._CLIENT = types.SimpleNamespace(send=self.responses.append)
        integration._LIFECYCLE = types.SimpleNamespace(generation=12)
        integration._ARMED_TARGET = ('123', 'zone-a', 12)
        self.hunger = types.SimpleNamespace(stat_type=types.SimpleNamespace(
            __name__='motive_Hunger'), min_value=0.0, max_value=100.0,
            set_value=self._set_value)
        self.changed = []
        tracker = types.SimpleNamespace(get_all_commodities=lambda: [self.hunger])
        info = types.SimpleNamespace(id=123, commodity_tracker=tracker)
        sim = types.SimpleNamespace(sim_info=info, household_id=5)
        self.services = types.ModuleType('services')
        self.services.get_active_sim = lambda: sim
        self.services.current_zone = types.SimpleNamespace(id='zone-a')
        self.services.game_clock_service = lambda: types.SimpleNamespace(clock_speed=1)
        sys.modules['services'] = self.services
        integration._SEEN_OPERATION_IDS.clear()
        integration._SEEN_OPERATION_ORDER[:] = []
        with integration._OPERATION_LOCK: integration._PENDING_OPERATIONS[:] = []

    def _set_value(self, value): self.changed.append(value)

    def tearDown(self):
        integration._CLIENT = self.old_client
        integration._LIFECYCLE = self.old_lifecycle
        integration._ARMED_TARGET = self.old_target
        if self.old_services is None: sys.modules.pop('services', None)
        else: sys.modules['services'] = self.old_services

    def request(self, **changes):
        self.request_number += 1
        request = {'type': 'request', 'id': 'r%d' % self.request_number, 'action': 'set_hunger',
                   'created_at': time.time(), 'sim_id': '123', 'zone_id': 'zone-a',
                   'generation': 12, 'value': 73.25}
        request.update(changes)
        integration._handle_game_operation(request)
        return self.responses[-1]

    def test_armed_exact_target_mutates_fixture_and_correlates_ack(self):
        ack = self.request()
        self.assertEqual(self.changed, [73.25])
        self.assertEqual((ack['id'], ack['ok']), ('r1', True))
        self.assertEqual(ack['result']['need'], 'motive_Hunger')

    def test_wrong_target_stale_duplicate_expired_and_unknown_rejected(self):
        self.assertEqual(self.request(sim_id='other')['error'], 'stale_target')
        self.assertEqual(self.request()['error'], 'not_armed')
        integration._ARMED_TARGET = ('123', 'zone-a', 12)
        self.assertEqual(self.request(created_at=time.time()-8)['error'], 'expired_request')
        integration._ARMED_TARGET = ('123', 'zone-a', 12)
        self.assertEqual(self.request(action='execute arbitrary')['error'], 'operation_not_allowed')
        integration._ARMED_TARGET = ('123', 'zone-a', 12)
        self.assertEqual(self.request(value=100.01)['error'], 'value_out_of_range')
        self.assertFalse(self.changed)

    def test_invalid_number_and_missing_stat_are_rejected(self):
        self.assertEqual(self.request(value=float('nan'))['error'], 'invalid_value')
        self.hunger.stat_type = types.SimpleNamespace(__name__='motive_Energy')
        integration._ARMED_TARGET = ('123', 'zone-a', 12)
        self.assertEqual(self.request(id='r2')['error'], 'hunger_unavailable')


class LocalhostOperationTests(unittest.TestCase):
    def test_authenticated_operation_and_correlated_ack(self):
        state = State()
        server = OverlayServer(state, 'fixture-token', port=0)
        client = GameClient('fixture-token', port=47631)
        server.start()
        client.port = server.port
        client.start()
        try:
            deadline = time.time() + 2
            while not client.connected and time.time() < deadline: time.sleep(.01)
            self.assertTrue(client.connected)
            ok, request_id = server.request_set_hunger(42.0, '123', 'z1', 9)
            self.assertTrue(ok)
            client.send({'v': 1, 'type': 'event', 'event': 'active_sim',
                         'zone_id': 'z1', 'generation': 9,
                         'data': {'sim_id': '123'}})
            request = client.incoming.get(timeout=2)
            self.assertEqual((request['id'], request['action'], request['sim_id']),
                             (request_id, 'set_hunger', '123'))
            client.send({'v': 1, 'type': 'response', 'id': request_id, 'ok': True,
                         'result': {'sim_id': '123', 'generation': 9}})
            result = None
            deadline = time.time() + 2
            while result is None and time.time() < deadline:
                result = server.operation_result(request_id)
                time.sleep(.01)
            self.assertEqual(result['ok'], True)
        finally:
            client.stop()
            server.stop()


if __name__ == '__main__': unittest.main()
