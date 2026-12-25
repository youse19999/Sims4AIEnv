"""Read-only game window geometry and foreground tracker (Windows only)."""
import sys


class WindowTracker:
    def __init__(self, title_fragment='The Sims 4'):
        self.title_fragment = title_fragment.casefold()

    def snapshot(self):
        if sys.platform != 'win32':
            return {'found': False, 'reason': 'Windows required'}
        import win32gui
        found = []
        def visit(hwnd, _extra):
            if not win32gui.IsWindowVisible(hwnd): return
            title = win32gui.GetWindowText(hwnd)
            if self.title_fragment in title.casefold():
                rect = win32gui.GetClientRect(hwnd)
                left_top = win32gui.ClientToScreen(hwnd, (rect[0], rect[1]))
                right_bottom = win32gui.ClientToScreen(hwnd, (rect[2], rect[3]))
                found.append({'hwnd': int(hwnd), 'title': title,
                              'rect': [left_top[0], left_top[1], right_bottom[0], right_bottom[1]],
                              'foreground': win32gui.GetForegroundWindow() == hwnd,
                              'minimized': bool(win32gui.IsIconic(hwnd))})
        win32gui.EnumWindows(visit, None)
        return found[0] if found else {'found': False}


class HudWindow:
    """Small Win32 adapter for the external pywebview window and game geometry."""
    def __init__(self, title='Sims 4 Overlay HUD', tracker=None, gui=None, con=None):
        self.title = title
        self.tracker = tracker or WindowTracker()
        self._gui, self._con = gui, con
        self.window = None
        self.click_through = False

    def _native(self):
        if self._gui is None:
            import win32gui
            import win32con
            self._gui, self._con = win32gui, win32con
        matches = []
        self._gui.EnumWindows(lambda hwnd, _arg: matches.append(hwnd)
                              if self._gui.GetWindowText(hwnd) == self.title else None, None)
        return matches[0] if matches else None

    def set_click_through(self, enabled):
        hwnd = self._native()
        if hwnd is None:
            return False
        style = self._gui.GetWindowLong(hwnd, self._con.GWL_EXSTYLE)
        # Keep the HWND activatable so keyboard users can Alt+Tab back and
        # switch input mode even while pointer input passes through it.
        mask = self._con.WS_EX_TRANSPARENT
        updated = (style | mask) if enabled else (style & ~mask)
        self._gui.SetWindowLong(hwnd, self._con.GWL_EXSTYLE, updated)
        self.click_through = bool(enabled)
        flags = self._con.SWP_NOMOVE | self._con.SWP_NOSIZE | self._con.SWP_NOZORDER | self._con.SWP_FRAMECHANGED
        self._gui.SetWindowPos(hwnd, 0, 0, 0, 0, 0, flags)
        return True

    def follow_game(self):
        if self.window is None:
            return False
        game = self.tracker.snapshot()
        if not game.get('found') or game.get('minimized'):
            return False
        left, top, right, bottom = game['rect']
        width = max(240, min(420, right - left))
        height = 170
        self.window.move(right - width - 20, top + 20)
        self.window.resize(width, height)
        return True

    def set_input_mode(self, interactive):
        if self.window is None:
            return False
        if interactive:
            self.set_click_through(False)
            self.window.on_top = True
            self.window.restore()
            self.focus()
        else:
            self.set_click_through(True)
        return True

    def focus(self):
        hwnd = self._native()
        if hwnd is None:
            return False
        self._gui.SetForegroundWindow(hwnd)
        return True
