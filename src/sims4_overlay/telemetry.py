"""Read-only game-thread snapshot adapter; only call from a game callback."""

_KNOWN_NEEDS = frozenset((
    'motive_Hunger', 'motive_Hygiene', 'motive_Social',
    'motive_Bladder', 'motive_Fun', 'motive_Energy'))


def active_sim_snapshot(services_module=None):
    if services_module is None:
        import services as services_module
    sim = services_module.get_active_sim()
    if sim is None:
        return None
    info = getattr(sim, 'sim_info', None)
    if info is None:
        info = sim
    sim_id = getattr(info, 'id', None)
    name = getattr(info, 'full_name', None) or getattr(info, 'name', None)
    mood_value = None
    get_mood = getattr(info, 'get_mood', None)
    if callable(get_mood):
        mood = get_mood()
        if mood is not None:
            mood_value = getattr(mood, 'guid64', None) or str(mood)
    needs = _read_needs(sim, info)
    return {'sim_id': str(sim_id) if sim_id is not None else None,
            'name': str(name) if name is not None else None,
            'mood': str(mood_value) if mood_value is not None else None,
            'needs': needs}


def _read_needs(sim, info=None):
    """Best-effort read of already exposed commodity statistics; never mutates them."""
    tracker = getattr(info, 'commodity_tracker', None) if info is not None else None
    if tracker is None:
        tracker = getattr(sim, 'commodity_tracker', None)
    if tracker is None:
        return {}
    get_all = getattr(tracker, 'get_all_commodities', None)
    if not callable(get_all):
        get_all = getattr(tracker, 'get_all', None)
    if not callable(get_all):
        return {}
    result = {}
    try:
        statistics = get_all()
    except Exception:
        return result
    try:
        for statistic in statistics:
            stat_type = getattr(statistic, 'stat_type', None)
            if stat_type is None:
                stat_type = getattr(statistic, '__class__', None)
            name = getattr(stat_type, '__name__', None) or getattr(stat_type, '__class__', type(None)).__name__
            name = str(name)
            if name not in _KNOWN_NEEDS:
                continue
            get_value = getattr(statistic, 'get_value', None)
            value = get_value() if callable(get_value) else getattr(statistic, 'value', None)
            if isinstance(value, (int, float)):
                result[name] = float(value)
    except Exception:
        # Some live statistic wrappers are transient; return only values read so far.
        return result
    return result
