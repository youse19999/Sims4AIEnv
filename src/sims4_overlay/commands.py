"""Read-only in-game console commands and local diagnostics."""
import os
import time

import sims4.commands

from . import integration
from .telemetry import active_sim_snapshot

_DIAGNOSTIC_PATH = os.path.join(os.path.expanduser('~'), 'sims4_overlay_phase2_4.log')
_registration_attempted = False


def _mark(event):
    try:
        with open(_DIAGNOSTIC_PATH, 'a') as diagnostic:
            diagnostic.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), event))
    except Exception:
        pass


_mark('module_loaded v10')


def register_commands():
    global _registration_attempted
    if _registration_attempted:
        return
    _registration_attempted = True

    @sims4.commands.Command('sims4_overlay.status', command_type=sims4.commands.CommandType.Live)
    def _status(_connection=None):
        _mark('command_executed status')
        sims4.commands.CheatOutput(_connection)(integration.status_text())

    @sims4.commands.Command('sims4_overlay.connect', command_type=sims4.commands.CommandType.Live)
    def _connect(_connection=None):
        _mark('command_executed connect')
        sims4.commands.CheatOutput(_connection)(integration.connect())

    @sims4.commands.Command('sims4_overlay.ping', command_type=sims4.commands.CommandType.Live)
    def _ping(_connection=None):
        _mark('command_executed ping')
        sims4.commands.CheatOutput(_connection)(integration.ping())

    @sims4.commands.Command('sims4_overlay.snapshot', command_type=sims4.commands.CommandType.Live)
    def _snapshot(_connection=None):
        _mark('command_executed snapshot')
        try:
            snapshot = active_sim_snapshot()
            if snapshot is None:
                text = 'No active Sim snapshot is available.'
            elif integration.send_snapshot(snapshot):
                text = 'Read-only active Sim snapshot sent to the local panel.'
            else:
                text = 'Snapshot not sent; connect to the local server first.'
        except Exception as exc:
            _mark('snapshot_error %s: %s' % (type(exc).__name__, str(exc)))
            text = 'Snapshot failed; see the overlay log.'
        sims4.commands.CheatOutput(_connection)(text)

    @sims4.commands.Command('sims4_overlay.disconnect', command_type=sims4.commands.CommandType.Live)
    def _disconnect(_connection=None):
        _mark('command_executed disconnect')
        sims4.commands.CheatOutput(_connection)(integration.disconnect())

    @sims4.commands.Command('sims4_overlay.arm_test_control', command_type=sims4.commands.CommandType.Live)
    def _arm(_connection=None):
        _mark('command_executed arm_test_control')
        sims4.commands.CheatOutput(_connection)(integration.arm_mutations())

    @sims4.commands.Command('sims4_overlay.disarm_test_control', command_type=sims4.commands.CommandType.Live)
    def _disarm(_connection=None):
        _mark('command_executed disarm_test_control')
        integration.disarm_mutations('manual')
        sims4.commands.CheatOutput(_connection)('Opt-in test control disarmed.')

    _mark('command_registered v10')


try:
    register_commands()
except Exception as exc:
    _mark('registration_error %s: %s' % (type(exc).__name__, str(exc)[:200]))
