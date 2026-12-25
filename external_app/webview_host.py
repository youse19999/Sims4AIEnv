"""Frameless external panel and optional transparent follow-HUD."""
import os
import time
import webview
from external_app.window_tracker import HudWindow, WindowTracker


class Api:
    def __init__(self, state, window, server=None, hud=None, render_logger=None):
        self._state, self._window, self._server, self._hud = state, window, server, hud
        self._render_logger = render_logger
        self._last_render = None
    def get_state(self): return self._state.snapshot()
    def get_game_window(self): return WindowTracker().snapshot()
    def set_follow(self, enabled):
        return self._hud.follow_game() if enabled and self._hud else False
    def set_click_through(self, enabled):
        return self._hud.set_click_through(bool(enabled)) if self._hud else False
    def set_interactive(self, enabled):
        return self._hud.set_input_mode(bool(enabled)) if self._hud else False
    def set_topmost(self, enabled):
        self._window.on_top = bool(enabled); return True
    def minimize(self): self._window.minimize(); return True
    def restore(self): self._window.restore(); return True
    def move_resize(self, x, y, width, height):
        self._window.move(int(x), int(y)); self._window.resize(int(width), int(height)); return True
    def set_hunger(self, value):
        if self._server is None: return {'ok': False, 'error': 'server_unavailable'}
        snap = self._state.snapshot(); sim = snap.get('active_sim')
        if not snap.get('connected') or snap.get('stale') or not sim:
            return {'ok': False, 'error': 'no_fresh_active_sim'}
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return {'ok': False, 'error': 'invalid_value'}
        ok, detail = self._server.request_set_hunger(
            value, sim.get('sim_id'), snap.get('zone_id'), snap.get('generation'))
        return {'ok': ok, 'request_id': detail if ok else None,
                'error': None if ok else detail}
    def get_operation_result(self, request_id):
        if self._server is None or not isinstance(request_id, str) or len(request_id) > 80: return None
        return self._server.operation_result(request_id)
    def report_render(self, status, sim_name, mood, needs_count):
        """Accept only the small, explicitly displayable JS render summary."""
        if self._render_logger is None:
            return False
        if status not in ('disconnected', 'connected_empty', 'sim_rendered'):
            return False
        def safe(value, limit):
            return str(value or '').replace('\r', ' ').replace('\n', ' ')[:limit]
        count = max(0, min(6, int(needs_count)))
        record = (status, safe(sim_name, 80), safe(mood, 80), count)
        if record == self._last_render:
            return True
        self._last_render = record
        self._render_logger('render_complete', 'status=%s sim=%s mood=%s needs_count=%d' % record)
        return True


def _exposed_functions(api):
    """Expose closures so pywebview sees only JS-callable parameters, no `self`."""
    def get_state(): return api.get_state()
    def get_game_window(): return api.get_game_window()
    def set_follow(enabled): return api.set_follow(enabled)
    def set_click_through(enabled): return api.set_click_through(enabled)
    def set_interactive(enabled): return api.set_interactive(enabled)
    def set_topmost(enabled): return api.set_topmost(enabled)
    def minimize(): return api.minimize()
    def restore(): return api.restore()
    def move_resize(x, y, width, height): return api.move_resize(x, y, width, height)
    def report_render(status, sim_name, mood, needs_count):
        return api.report_render(status, sim_name, mood, needs_count)
    def set_hunger(value): return api.set_hunger(value)
    def get_operation_result(request_id): return api.get_operation_result(request_id)
    return (get_state, get_game_window, set_follow, set_click_through,
            set_interactive, set_topmost, minimize, restore, move_resize,
            report_render, set_hunger, get_operation_result)


def run_panel(state, server, hud_enabled=False):
    root = os.path.join(os.path.dirname(__file__), 'frontend')
    title = 'Sims 4 Overlay HUD' if hud_enabled else 'Sims 4 External Panel'
    panel = webview.create_window(title, os.path.join(root, 'index.html'),
                                  js_api=None, width=400, height=300,
                                  frameless=True, transparent=hud_enabled,
                                  on_top=hud_enabled, easy_drag=False)
    hud = HudWindow(title=title) if hud_enabled else None
    panel._s4_hud = hud
    panel._s4_state = state
    render_logger = None
    if os.environ.get('S4_OVERLAY_RENDER_DIAGNOSTICS') == '1':
        log_path = os.path.join(os.path.expanduser('~'), 'sims4_overlay_render.log')
        def render_logger(event, detail):
            try:
                with open(log_path, 'a', encoding='utf-8') as stream:
                    stream.write('%s %s %s\n' %
                                 (time.strftime('%Y-%m-%d %H:%M:%S'), event, detail[:240]))
            except OSError:
                pass
    def bind_api():
        api = Api(state, panel, server, hud, render_logger)
        panel.expose(*_exposed_functions(api))
        panel.evaluate_js('document.body.classList.toggle("hud", %s)' %
                          ('true' if hud_enabled else 'false'))
        if hud_enabled:
            hud.window = panel
    panel.events.loaded += bind_api
    webview.start(gui='edgechromium')
