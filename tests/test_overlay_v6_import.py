import importlib
import os
import sys
import tempfile
import types

# This is an owned fixture for the game's command API, not EA code.
home = tempfile.mkdtemp(prefix='s4overlay-v5-mock-')
os.environ['USERPROFILE'] = home
os.environ['HOME'] = home
registered = {}
commands = types.ModuleType('sims4.commands')
class CommandType:
    Live = object()
commands.CommandType = CommandType
commands.CheatOutput = lambda connection: (lambda message: None)
def command(name, command_type=None):
    def decorate(fn):
        registered[name] = fn
        return fn
    return decorate
commands.Command = command
sims4 = types.ModuleType('sims4')
sims4.__path__ = []
sims4.commands = commands
sys.modules['sims4'] = sims4
sys.modules['sims4.commands'] = commands
sys.path.insert(0, os.path.abspath('src'))
module = importlib.import_module('sims4_overlay.commands')
expected = ('sims4_overlay.status', 'sims4_overlay.connect', 'sims4_overlay.ping',
            'sims4_overlay.snapshot', 'sims4_overlay.disconnect',
            'sims4_overlay.arm_test_control', 'sims4_overlay.disarm_test_control')
assert all(name in registered for name in expected), registered
assert module._registration_attempted is True
assert module.register_commands() is None
assert len(registered) == len(expected), registered
log = open(os.path.join(home, 'sims4_overlay_phase2_4.log')).read()
assert 'command_registered v10' in log, log
print('PASS v11 import-only registration; seven commands; idempotent; registration logged')
