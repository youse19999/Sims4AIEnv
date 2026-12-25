"""Bounded read-only Live Mode Tuning inventory command."""

_MANAGER_TYPES = (
    ('INTERACTION', 'interaction'),
    ('STATISTIC', 'statistic'),
    ('BUFF', 'buff'),
    ('TRAIT', 'trait'),
    ('SNIPPET', 'snippet'),
)
_SAMPLES_PER_MANAGER = 3
_MAX_TOTAL_SAMPLES = 15
_registered = False


def _safe_identity(manager, key, tuning):
    """Read only known identity slots; never inspect arbitrary tuned fields."""
    name = type(tuning).__name__
    blueprint = name == 'TuningBlueprint'
    try:
        tuning_name = tuning.tuning_name if blueprint else tuning.__name__
    except Exception:
        tuning_name = None
    try:
        looked_up = manager.get(key.instance)
        if looked_up is tuning:
            lookup = 'same'
        elif looked_up is None:
            lookup = 'none'
        else:
            lookup = 'different'
    except Exception:
        lookup = 'error'
    return '%s id=%s name=%s shape=%s lookup=%s' % (
        name, key.instance, tuning_name or '<unnamed>',
        'blueprint' if blueprint else 'class', lookup)


def probe_text(types_module):
    """Build bounded output, injectable with a synthetic fixture Types object."""
    import services
    lines = ['Tuning Patch Library phase1: read-only; values and saves are not read.']
    sampled = 0
    for type_name, label in _MANAGER_TYPES:
        if sampled >= _MAX_TOTAL_SAMPLES:
            break
        try:
            resource_type = getattr(types_module, type_name)
            manager = services.get_instance_manager(resource_type)
            if manager is None:
                lines.append('%s unavailable: manager is None' % label)
                continue
            entries = manager.types
            count = len(entries)
            lines.append('%s count=%d' % (label, count))
            limit = min(_SAMPLES_PER_MANAGER, _MAX_TOTAL_SAMPLES - sampled)
            index = 0
            for key, tuning in entries.items():
                if index >= limit:
                    break
                lines.append('  ' + _safe_identity(manager, key, tuning))
                index += 1
                sampled += 1
        except Exception as exc:
            # Avoid exception text: it may include paths or unrelated runtime data.
            lines.append('%s unavailable: %s' % (label, type(exc).__name__))
    lines.append('samples=%d cap=%d; no mutation available' % (sampled, _MAX_TOTAL_SAMPLES))
    return '\n'.join(lines)


def counts_text(types_module, service_api):
    """Compact allowlisted manager counts for console output."""
    parts = []
    for type_name, label in _MANAGER_TYPES:
        try:
            resource_type = getattr(types_module, type_name)
            manager = service_api.get_instance_manager(resource_type)
            if manager is None:
                parts.append('%s=unavailable' % label)
            else:
                parts.append('%s=%d' % (label, len(manager.types)))
        except Exception as exc:
            parts.append('%s=unavailable(%s)' % (label, type(exc).__name__))
    return 'TPL counts: ' + ' '.join(parts)


def probe_type_text(type_name, types_module, service_api):
    """One identity sample from one exact allowlisted manager type."""
    requested = str(type_name).upper()
    selected = None
    for allowed_type, label in _MANAGER_TYPES:
        if requested in (allowed_type, label.upper()):
            selected = (allowed_type, label)
            break
    if selected is None:
        return 'TPL probe_type: unsupported type (INTERACTION, STATISTIC, BUFF, TRAIT, SNIPPET)'
    allowed_type, label = selected
    try:
        manager = service_api.get_instance_manager(getattr(types_module, allowed_type))
        if manager is None:
            return 'TPL %s: unavailable(manager is None)' % label
        entries = manager.types
        for key, tuning in entries.items():
            return 'TPL %s: ' % label + _safe_identity(manager, key, tuning)
        return 'TPL %s: count=0 sample=none' % label
    except Exception as exc:
        return 'TPL %s: unavailable(%s)' % (label, type(exc).__name__)


def register_commands():
    global _registered
    if _registered:
        return
    import sims4.commands
    _registered = True

    @sims4.commands.Command('tuning_patch_library.probe', command_type=sims4.commands.CommandType.Live)
    def _probe(_connection=None):
        try:
            import sims4.resources
            output = probe_text(sims4.resources.Types)
        except Exception as exc:
            output = 'Tuning probe unavailable: %s' % type(exc).__name__
        sims4.commands.CheatOutput(_connection)(output)

    @sims4.commands.Command('tuning_patch_library.counts', command_type=sims4.commands.CommandType.Live)
    def _counts(_connection=None):
        try:
            import sims4.resources
            import services
            output = counts_text(sims4.resources.Types, services)
        except Exception as exc:
            output = 'TPL counts unavailable: %s' % type(exc).__name__
        sims4.commands.CheatOutput(_connection)(output)

    @sims4.commands.Command('tuning_patch_library.probe_type', command_type=sims4.commands.CommandType.Live)
    def _probe_type(type_name, _connection=None):
        try:
            import sims4.resources
            import services
            output = probe_type_text(type_name, sims4.resources.Types, services)
        except Exception as exc:
            output = 'TPL probe_type unavailable: %s' % type(exc).__name__
        sims4.commands.CheatOutput(_connection)(output)

    @sims4.commands.Command('tuning_patch_library.ipc_start', command_type=sims4.commands.CommandType.Live)
    def _ipc_start(token, _connection=None):
        from . import ipc_game
        sims4.commands.CheatOutput(_connection)(ipc_game.start(token))

    @sims4.commands.Command('tuning_patch_library.ipc_status', command_type=sims4.commands.CommandType.Live)
    def _ipc_status(_connection=None):
        from . import ipc_game
        sims4.commands.CheatOutput(_connection)(ipc_game.status())

    @sims4.commands.Command('tuning_patch_library.ipc_stop', command_type=sims4.commands.CommandType.Live)
    def _ipc_stop(_connection=None):
        from . import ipc_game
        sims4.commands.CheatOutput(_connection)(ipc_game.stop('manual'))


try:
    register_commands()
except Exception:
    # Game import order may not have command infrastructure ready yet.
    pass
