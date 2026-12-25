# Self-authored Sims 4 script-mod entry point.
# Sims script archives in the local read-only comparison use root-level .pyc files.
import sims4_overlay
from sims4_overlay import commands

sims4_overlay.register_commands()
commands.register_commands()
