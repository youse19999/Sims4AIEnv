# Phase 7–8 v11 handoff

Artifact: `dist/Sims4Overlay-phase7-8-v11.ts4script` (separate from v10; archive details in [`V11_ARCHIVE_MANIFEST.txt`](V11_ARCHIVE_MANIFEST.txt))

## What changed

- The external panel includes a disabled-by-default test-control section with an initially blank value field. The user must enable its checkbox and enter/submit a numeric value. The game also requires the explicit Live Mode command `sims4_overlay.arm_test_control`; `sims4_overlay.disarm_test_control` turns it off. Arming binds to the current active Sim, zone, and tracker generation. Disconnect, zone teardown, reconnect, pause/household/Sim generation change, and target mismatch disarm it.
- The only game operation is `set_hunger`. The external process sends a fresh request ID, target Sim ID, zone, generation, value, and creation time. The game client receives bytes on its worker, queues at most 16 requests, then the recurring game-thread alarm validates and dispatches. Requests older than five seconds, duplicate IDs, unknown actions, wrong/stale targets, unavailable hunger stats, non-finite values, and values outside that statistic's current min/max are rejected. Replies carry the original ID and an explicit result/error.
- Range evidence is static and local: `statistics/base_statistic.py` exposes `set_value(value, from_load=False, notify_watchers=True, **kwargs)`; `statistics/continuous_statistic.py` exposes dynamic min/max properties and invokes update/notification logic; `statistics/commodity.py` overrides `set_value` to update commodity effects. The broad class tuning defaults are not treated as the hunger range. Runtime checks use the exact existing hunger statistic's `min_value` and `max_value`. This EA-derived code was read as text only and not imported or executed.
- Phase 8 keeps the existing separate server/panel and adds documented launch, configuration, operation, and rollback steps. No installer, external transmission, or dependency was added.

## Local fixture validation

Run from this directory:

```powershell
.\.venv37\Scripts\python.exe -m unittest discover -s tests -p 'test_overlay*.py' -v
.\.venv37\Scripts\python.exe tools\s4env.py verify dist\Sims4Overlay-phase7-8-v11.ts4script
Get-FileHash dist\Sims4Overlay-phase7-8-v11.ts4script -Algorithm SHA256
```

The owned synthetic suite has 30 passing tests, including fake-stat mutation, target/generation checks, expiry, duplicate IDs, range rejection, missing stats, UI disabled state, localhost authenticated operation/ACK correlation, existing v10 lifecycle fixtures, and transport tests. No EA module or game-derived code was executed by these tests.

## Root runbook and safety boundary

1. Keep v10 as rollback. The v11 `.ts4script` has not been installed. Build/verify it above; manually copy this distinct filename to the chosen disposable test game's Mods folder only through the user's own authorized workflow, then restart Sims 4. Do not use a valuable save for operation testing.
2. In a PowerShell window from the repository, set a fresh local token and start the panel: `$env:S4_OVERLAY_TOKEN = '<fresh token>'; python -m external_app.main`. The default listener is `127.0.0.1:47631`. Create the matching user-side `%USERPROFILE%\Documents\Electronic Arts\The Sims 4\sims4_overlay.json` with `token` and optional `port`; keep it out of logs/source.
3. In Live Mode, run `sims4_overlay.connect`, then explicitly run `sims4_overlay.arm_test_control` for the currently active Sim. The panel checkbox and `Send set hunger request` are additional explicit user actions. Enter a value only after checking the active need and its appropriate game-defined bounds; the game rejects out-of-range input. Check the correlated ACK and subsequent snapshot. Run `sims4_overlay.disarm_test_control` when finished, then `sims4_overlay.disconnect` and stop the panel with Ctrl+C.
4. If anything is unexpected, disarm/disconnect, stop the external process, remove only the v11 test archive from the disposable Mods folder using the user's normal file workflow, restore the preserved v10 archive, and restart the game. No source/release was installed or tested by this task.

Actual set_hunger mutation is **not authorized or performed**. All Phase 7 behavior here is implementation and synthetic fixture evidence only. Phase 4/6 visual/click-through, remaining Phase 5 household/shutdown transitions, v11 load, and real set_hunger behavior remain unverified. Treat v11 as a candidate until those root-run checks are separately authorized and observed.
