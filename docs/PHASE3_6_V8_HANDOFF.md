# Phase 3–6 v8 candidate handoff

Artifact: `dist/Sims4Overlay-phase3-6-v8.ts4script`

SHA-256: `24E0B25FFE820838CE4C6DC01D29688EAE0109A7458AE4C6FD110949C6E1DD79`

The v7 artifact remains intact (`065C0D9917E7BB906CE0304B9E9C888EF58F3D2A0AD840652D9E1948812A7E55`). Build and verify v8 with the workspace's CPython 3.7.5:

```powershell
.\.venv37\Scripts\python.exe tools\s4env.py build --output dist\Sims4Overlay-phase3-6-v8.ts4script --exclude sample_mod.py
.\.venv37\Scripts\python.exe tools\s4env.py verify dist\Sims4Overlay-phase3-6-v8.ts4script
Get-FileHash dist\Sims4Overlay-phase3-6-v8.ts4script -Algorithm SHA256
python -m unittest discover -s tests -p 'test_overlay*.py' -v
```

## What changed

- Recurring polling uses `services.game_clock_service().interval_in_real_seconds(seconds)` and `alarms.add_alarm_real_time(..., repeating=True, use_sleep_time=False, cross_zone=True)`. The static `alarms.py` source shows `cross_zone=True` selects a cross-zone repeating alarm element, while `False` selects the regular zone-scoped element. Keeping the sampler across zone transitions allows it to observe the new zone and active Sim. Interpreter disconnect still cancels the handle. Actual game load/teardown behavior remains for the parent to test.
- Static `statistics/commodity_tracker.py:191` shows `get_all_commodities()` returning a tuple of existing non-null stats (or an empty tuple). `SimInfo.commodity_tracker.get_all_commodities()` is preferred. It reads only existing statistic objects and returns values for names matching Hunger, Energy, Hygiene, Bladder, Social, or Fun when those objects are exposed. The Sim-level tracker and previous `get_all()` path are compatibility fallbacks. Missing stats remain absent; nothing is created and values are not inferred.
- Failed empty-state event queueing no longer marks the event as delivered, so the next tick retries it. Reconnect, zone, household, active Sim, and pause changes continue to advance generation and force current-state replay.
- Exception diagnostics remain bounded to the exception class for tracking errors; no local token/config values are logged.

## Validation and limits

- 18 owned overlay fixtures passed on Python 3.14.6: `python -m unittest discover -s tests -p 'test_overlay*.py' -v`.
- The Python 3.7.5 package verification passed: 9 `.pyc` members, all magic `420d0d0a`, no path collision reported. Per-member sizes and SHA-256 hashes are in `V8_ARCHIVE_MANIFEST.txt`.
- Parent's v7 live evidence: module load and command registration succeeded; local authentication/connection succeeded; one manual active-Sim snapshot was received with `sim_id=353840093550149646`, `name=ヨシキ アイバ`, `mood=14637`, and unavailable needs; recurring tracking failed with `TypeError`; disconnect was explicit. This is not evidence that the external JS-to-Python bridge rendered correctly: the v7 stdout log contains no bridge error, but panel visibility was not visually confirmed.
- The fixture suite does not execute EA code or prove in-game signatures, actual needs availability, alarm behavior across load/zone teardown, pause tracking, app rendering, or HUD behavior. Do not mark Phase 4/6 complete from this artifact. Parent should run v8 in the test game and continue the live checks.

## Parent-run test sequence

1. Leave v7 in place as a rollback copy; install only the new v8 filename in the disposable test setup when ready. This task did not touch Mods, game processes, saves, or the panel app.
2. Start the existing external panel and confirm its current local session, then load the game. Do not infer bridge success solely from absence of an error log.
3. Run `sims4_overlay.connect`; inspect the log for successful tracking start and periodic snapshots. Check the displayed active Sim and only values the game actually exposes.
4. Pause/unpause, change active Sim, household and zone; test server disconnect/reconnect and `sims4_overlay.disconnect`. Check that current state is replayed and no-active state clears. Observe load and teardown behavior directly.
5. Separately inspect normal panel rendering and any HUD behavior. Record failures and actual values; do not fill unavailable needs with guessed values.
