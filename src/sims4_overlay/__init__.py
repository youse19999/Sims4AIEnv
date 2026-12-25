"""Minimal game-side entry wiring; game APIs load only on explicit registration."""


def register_commands():
    from .commands import register_commands as register
    return register()


__all__ = ('register_commands',)
