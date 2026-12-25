"""Owned fixtures for game-thread scheduling and stale snapshot clearing."""
import pathlib
import inspect
import shutil
import subprocess
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from external_app.state import State
from external_app.window_tracker import HudWindow
try:
    import webview
except ImportError:
    sys.modules['webview'] = types.ModuleType('webview')
if 'clock' not in sys.modules:
    clock_fixture = types.ModuleType('clock')
    clock_fixture.interval_in_real_seconds = lambda seconds: ('real-seconds', seconds)
    sys.modules['clock'] = clock_fixture
from external_app.webview_host import Api, _exposed_functions
from external_app.state import State
from sims4_overlay.runtime import ReadOnlyTracker, start_tracking
from sims4_overlay import integration
import sims4_overlay.runtime as runtime
from sims4_overlay.telemetry import active_sim_snapshot


class SimInfo:
    def __init__(self, sim_id, household):
        self.id, self.household_id = sim_id, household
        self.full_name = 'Fixture Sim %s' % sim_id
        self.get_mood = lambda: 'Fixture mood'


class Sim:
    def __init__(self, sim_id, household):
        self.sim_info = SimInfo(sim_id, household)


class Services:
    sim = Sim(1, 10)
    zone = type('Zone', (), {'id': 100})()
    clock = type('Clock', (), {'clock_speed': 1})()

    @classmethod
    def get_active_sim(cls): return cls.sim
    @classmethod
    def current_zone(cls): return cls.zone
    @classmethod
    def game_clock_service(cls): return cls.clock


class RuntimeTests(unittest.TestCase):
    def test_real_time_alarm_uses_exact_game_api_shape(self):
        class ServicesFixture:
            @classmethod
            def get_active_sim(cls): return None
        class Handle:
            def __init__(self): self.cancelled = False
            def cancel(self): self.cancelled = True
        class Alarms:
            def __init__(self): self.calls = []
            def add_alarm_real_time(self, owner, time_span, callback,
                                    repeating=False, use_sleep_time=True,
                                    cross_zone=False):
                handle = Handle()
                self.calls.append((owner, time_span, callback, repeating,
                                   use_sleep_time, cross_zone, handle))
                return handle
        alarms, empty, logged, seconds = Alarms(), [], [], []
        original = runtime.clock.interval_in_real_seconds
        runtime.clock.interval_in_real_seconds = lambda n: seconds.append(n) or ('real-seconds', n)
        try:
            tracker = start_tracking(lambda *_args: True,
                                     lambda *args: empty.append(args) or True,
                                     lambda *args: logged.append(args), ServicesFixture, alarms,
                                     interval=2.0, connection_reader=lambda: True)
        finally:
            runtime.clock.interval_in_real_seconds = original
        self.assertEqual(seconds, [2])
        self.assertEqual(len(alarms.calls), 1)
        owner, span, callback, repeating, sleep_time, cross_zone, handle = alarms.calls[0]
        self.assertIs(owner, tracker)
        self.assertEqual(span, ('real-seconds', 2))
        self.assertEqual(callback, tracker.tick)
        self.assertTrue(repeating)
        self.assertFalse(sleep_time)
        self.assertTrue(cross_zone)
        self.assertIn(('tracking_alarm_scheduled', 'handle=available repeating=True cross_zone=True'), logged)
        self.assertEqual(len(empty), 1)
        tracker.stop()
        self.assertTrue(handle.cancelled)

    def test_none_alarm_handle_is_reported_and_rejected(self):
        class Alarms:
            @staticmethod
            def add_alarm_real_time(*_args, **_kwargs): return None
        original = runtime.clock.interval_in_real_seconds
        runtime.clock.interval_in_real_seconds = lambda _n: object()
        logged = []
        try:
            with self.assertRaisesRegex(RuntimeError, 'returned no handle'):
                start_tracking(lambda *_args: True, lambda *_args: True,
                               lambda *args: logged.append(args), Services, Alarms())
        finally:
            runtime.clock.interval_in_real_seconds = original
        self.assertIn(('tracking_alarm_scheduled', 'handle=none repeating=True cross_zone=True'), logged)

    def test_empty_send_failure_retries_instead_of_caching(self):
        class NoSim:
            @staticmethod
            def get_active_sim(): return None
        attempts = []
        tracker = ReadOnlyTracker(NoSim, lambda _services: None,
                                  lambda *_args: True,
                                  lambda *_args: attempts.append(1) or False,
                                  lambda *_args: None)
        tracker.tick()
        tracker.tick()
        self.assertEqual(len(attempts), 2)

    def test_periodic_tracker_emits_and_invalidates_zone_household_pause(self):
        sent, empty, events = [], [], []
        reader = lambda _services: {'sim_id': str(Services.sim.sim_info.id), 'needs': {}}
        tracker = ReadOnlyTracker(Services, reader,
                                  lambda *args: sent.append(args) or True,
                                  lambda *args: empty.append(args) or True,
                                  lambda *args: events.append(args))
        tracker.tick()
        self.assertEqual(sent[-1][0]['sim_id'], '1')
        generation = tracker.generation
        tracker.tick()
        self.assertEqual(len(sent), 2)  # unchanged state still refreshes freshness
        Services.sim = Sim(2, 10)
        tracker.tick()
        self.assertGreater(tracker.generation, generation)
        Services.clock.clock_speed = 0
        tracker.tick()
        Services.zone = type('Zone', (), {'id': 101})()
        tracker.tick()
        self.assertEqual(tracker.generation, generation + 3)
        Services.sim = None
        tracker.tick()
        self.assertEqual(len(empty), 1)
        tracker.stop()
        self.assertTrue(tracker.stopped)
        Services.sim = Sim(1, 10)
        Services.zone = type('Zone', (), {'id': 100})()
        Services.clock.clock_speed = 1

    def test_clock_speed_property_drives_pause_generation(self):
        sent, events = [], []
        tracker = ReadOnlyTracker(Services, lambda _services: {'sim_id': '1'},
                                  lambda *args: sent.append(args) or True,
                                  lambda *_args: True, lambda *args: events.append(args))
        Services.clock.clock_speed = 1
        tracker.tick()
        generation = tracker.generation
        Services.clock.clock_speed = 0
        tracker.tick()
        self.assertGreater(tracker.generation, generation)
        self.assertTrue(any('paused=True' in detail for event, detail in events
                            if event == 'lifecycle_generation'))
        Services.clock.clock_speed = 1

    def test_zone_teardown_sends_empty_and_load_rearms_alarm(self):
        sent, empty, logged = [], [], []
        class Handle:
            def __init__(self): self.cancelled = False
            def cancel(self): self.cancelled = True
        class Alarms:
            def __init__(self): self.calls = []
            def add_alarm_real_time(self, owner, span, callback, **kwargs):
                handle = Handle(); self.calls.append((owner, callback, kwargs, handle)); return handle
        alarms = Alarms()
        sys.modules['alarms'] = alarms
        original = runtime.clock.interval_in_real_seconds
        runtime.clock.interval_in_real_seconds = lambda _seconds: 'fixture-span'
        try:
            tracker = ReadOnlyTracker(Services, lambda _services: {'sim_id': '1'},
                                      lambda *args: sent.append(args) or True,
                                      lambda *args: empty.append(args) or True,
                                      lambda *args: logged.append(args), interval=2)
            tracker.alarm_handle = Handle()
            tracker.tick()
            old_generation = tracker.generation
            tracker.zone_teardown()
            self.assertEqual(tracker.last_snapshot, 'no-active-sim')
            self.assertEqual(empty[-1][0], '100')
            self.assertGreater(tracker.generation, old_generation)
            tracker.zone_loaded()
        finally:
            runtime.clock.interval_in_real_seconds = original
            sys.modules.pop('alarms', None)
        self.assertTrue(alarms.calls[0][0] is tracker)
        self.assertTrue(alarms.calls[0][2]['cross_zone'])
        self.assertTrue(tracker.last_snapshot)
        Services.zone = type('Zone', (), {'id': 100})()

    def test_zone_hook_wrappers_call_owned_transition_callbacks(self):
        calls = []
        class ZoneFixture:
            def on_teardown(self, client): calls.append(('original_teardown', client))
            def on_loading_screen_animation_finished(self): calls.append(('original_loaded',))
        class TrackerFixture:
            def zone_teardown(self): calls.append(('teardown_callback',))
            def zone_loaded(self): calls.append(('loaded_callback',))
        module = types.ModuleType('zone')
        module.Zone = ZoneFixture
        old_module = sys.modules.get('zone')
        old_class, old_tracker, old_log = (integration._ZONE_HOOK_CLASS,
                                           integration._LIFECYCLE, integration._log)
        sys.modules['zone'] = module
        integration._ZONE_HOOK_CLASS = None
        integration._LIFECYCLE = TrackerFixture()
        integration._log = lambda *_args: None
        try:
            integration._install_zone_hooks()
            fixture = ZoneFixture()
            fixture.on_teardown('client')
            fixture.on_loading_screen_animation_finished()
        finally:
            ZoneFixture.on_teardown = lambda self, client: calls.append(('original_teardown', client))
            ZoneFixture.on_loading_screen_animation_finished = lambda self: calls.append(('original_loaded',))
            integration._ZONE_HOOK_CLASS, integration._LIFECYCLE = old_class, old_tracker
            integration._log = old_log
            if old_module is None:
                sys.modules.pop('zone', None)
            else:
                sys.modules['zone'] = old_module
        self.assertEqual(calls, [('teardown_callback',), ('original_teardown', 'client'),
                                 ('original_loaded',), ('loaded_callback',)])

    def test_external_state_expires_old_snapshot_without_disconnect(self):
        state = State(stale_after=-1)
        state.connected()
        state.update({'type': 'event', 'event': 'active_sim', 'generation': 1,
                      'zone_id': 'z', 'data': {'sim_id': '4', 'name': 'Old Sim'}})
        view = state.snapshot()
        self.assertTrue(view['connected'])
        self.assertTrue(view['stale'])
        self.assertIsNone(view['active_sim'])


    def test_state_clears_no_sim_and_rejects_old_generation(self):
        state = State()
        self.assertTrue(state.update({'type': 'event', 'event': 'active_sim',
                                      'generation': 3, 'zone_id': 'z',
                                      'data': {'sim_id': '4'}}))
        self.assertFalse(state.update({'type': 'event', 'event': 'active_sim',
                                       'generation': 2, 'data': {'sim_id': '3'}}))
        self.assertTrue(state.update({'type': 'event', 'event': 'active_sim',
                                      'generation': 3, 'data': None}))
        self.assertIsNone(state.snapshot()['active_sim'])

    def test_reconnect_generation_forces_snapshot_replay(self):
        sent, connected = [], [True]
        tracker = ReadOnlyTracker(Services,
                                  lambda _services: {'sim_id': '1'},
                                  lambda *args: sent.append(args) or True,
                                  lambda *_args: True, lambda *_args: None,
                                  connection_reader=lambda: connected[0])
        tracker.tick()
        first_generation = tracker.generation
        tracker.tick()
        self.assertEqual(len(sent), 2)  # periodic heartbeat
        connected[0] = False
        tracker.tick()
        connected[0] = True
        tracker.tick()
        self.assertEqual(len(sent), 3)
        self.assertGreater(tracker.generation, first_generation)

    def test_reconnect_and_zone_change_invalidate_snapshot_generation(self):
        sent, connected = [], [True]
        tracker = ReadOnlyTracker(Services,
                                  lambda _services: {'sim_id': '1'},
                                  lambda *args: sent.append(args) or True,
                                  lambda *_args: True, lambda *_args: None,
                                  connection_reader=lambda: connected[0])
        tracker.tick()
        connected[0] = False
        tracker.tick()
        disconnected_generation = tracker.generation
        connected[0] = True
        tracker.tick()
        reconnect_generation = tracker.generation
        Services.zone = type('Zone', (), {'id': 999})()
        tracker.tick()
        self.assertGreater(reconnect_generation, disconnected_generation)
        self.assertEqual(len(sent), 3)
        self.assertGreater(sent[-1][2], sent[0][2])
        Services.zone = type('Zone', (), {'id': 100})()

    def test_siminfo_commodity_tracker_uses_existing_stats_without_creation(self):
        class Hunger:
            pass
        class Statistic:
            stat_type = Hunger
            def get_value(self): return 62.25
        class CommodityTracker:
            def __init__(self): self.reads = 0
            def get_all_commodities(self):
                self.reads += 1
                return (Statistic(),)
        class Info:
            id = 501
            full_name = 'Fixture Needs'
            def __init__(self): self.commodity_tracker = CommodityTracker()
        class FixtureSim:
            def __init__(self): self.sim_info = Info()
        class FixtureServices:
            sim = FixtureSim()
            @classmethod
            def get_active_sim(cls): return cls.sim
        snapshot = active_sim_snapshot(FixtureServices)
        self.assertEqual(snapshot['needs'], {})
        self.assertEqual(FixtureServices.sim.sim_info.commodity_tracker.reads, 1)

    def test_needs_accept_only_exact_known_motive_names_and_keep_values(self):
        names = ('motive_Hunger', 'motive_Hygiene', 'motive_Social',
                 'motive_Bladder', 'motive_Fun', 'motive_Energy', 'commodity_Social_Media')
        stats = []
        expected = {}
        for index, name in enumerate(names):
            stat_type = type(name, (), {})
            stat_type.__name__ = name
            value = 86.75 - index
            stats.append(type('Statistic', (), {'stat_type': stat_type,
                                                  'get_value': lambda self, v=value: v})())
            if name in names[:6]: expected[name] = value
        class Info:
            id = 502
            full_name = 'Fixture Exact Motives'
            commodity_tracker = type('Tracker', (), {'get_all_commodities': lambda self: tuple(stats)})()
        class FixtureSim:
            sim_info = Info()
        class FixtureServices:
            @staticmethod
            def get_active_sim(): return FixtureSim()
        self.assertEqual(active_sim_snapshot(FixtureServices)['needs'], expected)

    def test_frontend_javascript_updates_dom_and_reports_render_complete(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is not installed; frontend runtime fixture unavailable')
        harness = r'''const fs=require('fs'),vm=require('vm'),assert=require('assert');
const ids={}; for (const id of ['connection','sim-name','mood','needs','follow','interactive','topmost','minimize','restore','geometry','test-enable','hunger-value','hunger-submit','operation-status','hunger-form']) ids[id]={textContent:'',style:{},classList:{toggle(){}},onclick:null,onsubmit:null,disabled:true};
let refreshFn; const reports=[]; const api={get_state:async()=>({connected:true,active_sim:{name:'Test Sim',mood:'14637',needs:{motive_Hunger:86.75,motive_Energy:79.72}}}),report_render:async(...args)=>reports.push(args),set_follow:async()=>true,set_hunger:async()=>({ok:true,request_id:'fixture'}),get_operation_result:async()=>null};
const context={document:{getElementById:id=>ids[id],body:{classList:{toggle(){}}}},window:{pywebview:{api},addEventListener(){}},setInterval:fn=>{refreshFn=fn;},Number,Math,Object};
vm.runInNewContext(fs.readFileSync(process.env.S4_FRONTEND_FIXTURE,'utf8'),context); (async()=>{await refreshFn();assert.equal(ids.connection.textContent,'Connected');assert.equal(ids['sim-name'].textContent,'Test Sim');assert.equal(ids.mood.textContent,'Mood: 14637');assert.equal(ids.needs.textContent,'Needs: motive_Hunger 86.8 · motive_Energy 79.7');assert.deepEqual(reports[0],['sim_rendered','Test Sim','14637',2]);})().catch(e=>{console.error(e);process.exitCode=1;});'''
        import os
        env = dict(os.environ, S4_FRONTEND_FIXTURE=str(ROOT / 'external_app' / 'frontend' / 'app.js'))
        result = subprocess.run([node, '-e', harness], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_hud_click_through_uses_native_style_fixture(self):
        class Gui:
            def GetWindowText(self, _hwnd): return 'Sims 4 Overlay HUD'
            def EnumWindows(self, callback, arg): callback(77, arg)
            def GetWindowLong(self, _hwnd, _index): return 0x10
            def SetWindowLong(self, _hwnd, _index, value): self.value = value
            def SetWindowPos(self, *_args): pass
        class Con:
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x20
            SWP_NOMOVE = 1; SWP_NOSIZE = 2; SWP_NOZORDER = 4; SWP_FRAMECHANGED = 8
        gui, hud = Gui(), HudWindow(gui=Gui(), con=Con())
        self.assertTrue(hud.set_click_through(True))
        self.assertEqual(gui.value if hasattr(gui, 'value') else hud._gui.value, 0x30)
        self.assertTrue(hud.set_click_through(False))
        self.assertEqual(hud._gui.value, 0x10)

    def test_pywebview_exposes_only_browser_arguments(self):
        api = Api(State(), None)
        exposed = _exposed_functions(api)
        self.assertEqual([fn.__name__ for fn in exposed][2:],
                         ['set_follow', 'set_click_through', 'set_interactive',
                          'set_topmost', 'minimize', 'restore', 'move_resize',
                          'report_render', 'set_hunger', 'get_operation_result'])
        self.assertEqual(inspect.getfullargspec(exposed[-4]).args,
                         ['x', 'y', 'width', 'height'])
        self.assertEqual(inspect.getfullargspec(exposed[-3]).args,
                         ['status', 'sim_name', 'mood', 'needs_count'])

    def test_render_diagnostic_is_opt_in_deduplicated_and_minimal(self):
        records = []
        api = Api(State(), None, render_logger=lambda *args: records.append(args))
        self.assertTrue(api.report_render('sim_rendered', 'Fixture Sim', '14637', 2))
        self.assertTrue(api.report_render('sim_rendered', 'Fixture Sim', '14637', 2))
        self.assertEqual(len(records), 1)
        self.assertIn('status=sim_rendered sim=Fixture Sim mood=14637 needs_count=2', records[0][1])
        self.assertTrue(api.report_render('sim_rendered', 'Fixture Sim 2', 'Happy', 1))
        self.assertNotIn('session_token=', repr(records).lower())
        self.assertFalse(Api(State(), None).report_render('sim_rendered', 'x', 'y', 1))


if __name__ == '__main__': unittest.main()
