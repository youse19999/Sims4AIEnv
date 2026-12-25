"""Mock-only tests for the v4 Sims command registration and diagnostics."""
import importlib
import os
import pathlib
import sys
import tempfile
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


class OverlayCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.log_path = pathlib.Path(self.temp.name) / 'sims4_overlay_phase2_4.log'
        self.original_expanduser = os.path.expanduser
        os.path.expanduser = lambda path: self.temp.name if path == '~' else self.original_expanduser(path)
        self.registered = {}
        self.output = []
        sims4 = types.ModuleType('sims4')
        commands = types.ModuleType('sims4.commands')
        commands.CommandType = types.SimpleNamespace(Live='Live')
        def command(name, command_type):
            def decorate(handler):
                self.registered[name] = (command_type, handler)
                return handler
            return decorate
        commands.Command = command
        commands.CheatOutput = lambda connection: (lambda message: self.output.append((connection, message)))
        sims4.commands = commands
        self.old_sims4 = sys.modules.get('sims4')
        self.old_commands = sys.modules.get('sims4.commands')
        sys.modules['sims4'] = sims4
        sys.modules['sims4.commands'] = commands
        sys.modules.pop('sims4_overlay.commands', None)
        self.module = importlib.import_module('sims4_overlay.commands')

    def tearDown(self):
        os.path.expanduser = self.original_expanduser
        if self.old_sims4 is None:
            sys.modules.pop('sims4', None)
        else:
            sys.modules['sims4'] = self.old_sims4
        if self.old_commands is None:
            sys.modules.pop('sims4.commands', None)
        else:
            sys.modules['sims4.commands'] = self.old_commands
        sys.modules.pop('sims4_overlay.commands', None)
        self.temp.cleanup()

    def test_load_register_and_handler_markers_and_console_output(self):
        self.assertTrue(self.log_path.exists())
        self.assertIn('module_loaded v10', self.log_path.read_text())
        self.module.register_commands()
        self.module.register_commands()
        self.assertEqual(len(self.registered), 7)
        self.assertIn('command_registered v10', self.log_path.read_text())
        handler = self.registered['sims4_overlay.status'][1]
        handler(73)
        self.assertEqual(len(self.output), 1)
        self.assertEqual(self.output[0][0], 73)
        self.assertIn('v10 loaded', self.output[0][1])
        log = self.log_path.read_text()
        self.assertIn('command_executed', log)
        self.assertEqual(log.count('command_registered v10'), 1)


if __name__ == '__main__':
    unittest.main()
