
## Phase 3–6 v10 handoff

Artifact: `dist/Sims4Overlay-phase3-6-v10-r1.ts4script`

Build and verification commands:

```powershell
.\.venv37\Scripts\python.exe -m unittest discover -s tests -p 'test_overlay*.py' -v
.\.venv37\Scripts\python.exe tools\s4env.py build --output dist\Sims4Overlay-phase3-6-v10-r1.ts4script --exclude sample_mod.py
.\.venv37\Scripts\python.exe tools\s4env.py verify dist\Sims4Overlay-phase3-6-v10-r1.ts4script
Get-FileHash (Resolve-Path dist\Sims4Overlay-phase3-6-v10-r1.ts4script) -Algorithm SHA256
```

## v10 changes

- Pause generation reads `services.game_clock_service().clock_speed`, the observed property, and treats enum value `0` as PAUSED.
- The integration installs idempotent wrappers around the existing `Zone.on_teardown` and `Zone.on_loading_screen_animation_finished` entry points. Teardown emits a generation-tagged empty snapshot before EA service destruction. The loading completion hook cancels the previous alarm, advances generation, schedules one replacement recurring main-thread alarm, and immediately samples the new zone.
- Each successful two-second sample is sent as a freshness heartbeat, even when data is unchanged. No-active-Sim periods send a repeated empty event. Game log lines deduplicate unchanged snapshots and throttle repeated no-active diagnostics to 30 seconds.
- The external State keeps transport connection separate from sample freshness. After six seconds without a sample it returns `stale=true` and hides the cached Sim from its public snapshot. The panel shows “Connected · data stale” and “Data stale”. A live no-active-Sim event refreshes the same TTL.
- The network client and monitor remain independent of game APIs. All Sim and zone access occurs in the game-thread alarm or lifecycle methods.

## Validation and scope

- `python -m unittest discover -s tests -p 'test_overlay*.py' -v`: 26 tests passed, including synthetic zone transition/teardown/rearm, exact alarm API shape, real `clock_speed` property fixture, heartbeat/reconnect, TTL expiry, and DOM rendering.
- Archive verification reports Python magic `420d0d0a` for every `.pyc` member; manifest contains per-member hashes and overall SHA256.
- Parent-confirmed v9 evidence is recorded in `TEST_RESULTS.md`: live sampler and data changes succeeded, WebView software diagnostic recorded six needs, and world-management transition left a stale Sim visible. v10 has not yet been tested in the game. Manual parent validation remains necessary for zone transition, no-active Sim, pause/resume, server reconnect, and game shutdown.
- HUD appearance and click-through still need the separately authorized parent Computer Use check. No game write operations were added. Existing v9 artifact, Mods, saves, and running game/panel were left untouched.

## Recommended live check

Keep v9 as rollback and test the distinct v10-r1 artifact only after the parent installs it through their own authorized workflow. Observe automatic snapshots before and after world-management travel, verify an empty event arrives before the old zone disappears, verify the new zone alarm reschedules and samples, pause/unpause, disconnect/reconnect the server, and confirm the panel hides the Sim if samples stop while keeping `Connected · data stale` distinct from `Disconnected`. Do not use a manual snapshot as the sole transition check.
