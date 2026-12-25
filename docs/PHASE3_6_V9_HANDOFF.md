# Phase 3–6 v9 candidate handoff

Artifact: `dist/Sims4Overlay-phase3-6-v9.ts4script`

This is a separate artifact; the existing v8 archive remains unchanged. The build uses the workspace CPython 3.7.5 and excludes the sample module:

```powershell
.\.venv37\Scripts\python.exe tools\s4env.py build --output dist\Sims4Overlay-phase3-6-v9.ts4script --exclude sample_mod.py
.\.venv37\Scripts\python.exe tools\s4env.py verify dist\Sims4Overlay-phase3-6-v9.ts4script
Get-FileHash (Resolve-Path dist\Sims4Overlay-phase3-6-v9.ts4script) -Algorithm SHA256
python -m unittest discover -s tests -p 'test_overlay*.py' -v
```

## Changes

- Polling now imports the Sims game `clock` module and calls its module-level `interval_in_real_seconds(seconds)` function. The prior v8 call through `services.game_clock_service()` caused the live `tracking_start_error RuntimeError`. The alarm is logged as scheduled, including whether a handle was returned; a `None` handle raises a clear tracking start error. Runtime diagnostics include bounded traceback frame names and line numbers, never exception text, config or token data.
- Needs collection accepts only the exact names `motive_Hunger`, `motive_Hygiene`, `motive_Social`, `motive_Bladder`, `motive_Fun`, and `motive_Energy`. The six observed values are carried as floats without rounding or inference. Unrelated names such as `commodity_Social_Media` are ignored. The game log cap was expanded so all six fields fit in one `snapshot_sent` record.
- The external frontend reports `disconnected`, `connected_empty`, or `sim_rendered` after updating the DOM. Local render logging is opt-in with `S4_OVERLAY_RENDER_DIAGNOSTICS=1`; records include only render state, displayed Sim name/mood and needs count, are deduplicated, and go to `%USERPROFILE%\sims4_overlay_render.log`. No token or config data is included. This verifies software data-to-JS-to-DOM flow in a fixture; it does not replace visual inspection.

## Evidence and validation

- Parent's v8 live log recorded module registration at 19:19:04; connection, authentication and `tracking_start_error RuntimeError` at 19:20:58; and a snapshot at 19:21:18 for Sim `353840093550149646`, `ヨシキ アイバ`, mood `14637`. The snapshot values were Hunger 86.75, Hygiene 80.43, Social 15.39, Bladder 46.63, Fun 31.97 and Energy 79.72. Other commodity entries in that snapshot motivated exact filtering. The parent also observed v7 panel stdout receipt at the corresponding time.
- Local fixture suite: `python -m unittest discover -s tests -p 'test_overlay*.py' -v` — 22 tests passed. It includes the real frontend `app.js` running in Node against a mock DOM, reporting `sim_rendered` after DOM assignments; exact-motive filtering; module-level clock scheduling; and a `None` alarm-handle failure fixture.
- Python 3.7.5 build and archive verification: 9 `.pyc` members, magic `420d0d0a`; details and hashes are in `V9_ARCHIVE_MANIFEST.txt`.
- The static EA source finding supplied by the parent is `simulation/converted/clock.py:46`: top-level `interval_in_real_seconds(seconds)` returns `TimeSpan(seconds * date_and_time.TICKS_PER_REAL_WORLD_SECOND)`. `zone.py:259` uses that module-level function when calling `alarms.add_alarm_real_time`. No EA code was imported or executed. No static pause-getter source proving a mismatch was found in the local review outputs, so the existing `is_time_paused` read remains unchanged.
- The parent owns the next live run and will verify v9 tracking and the six-value log. Phase 4/6 visual inspection remains unverified and pending the user's UI permission. This fixture and archive do not establish actual game alarm timing, WebView visual correctness, or HUD behavior.

## Parent-run check

Keep v8 as a rollback file and use the v9 filename for the authorized OverlayTest run. In the Sims log, verify `tracking_alarm_scheduled handle=available`, no `tracking_start_error`, and one full `snapshot_sent` line with only the six exact motive names. Let more than one polling interval pass and verify fresh snapshots. In the external app, optionally set `S4_OVERLAY_RENDER_DIAGNOSTICS=1` before launch, then inspect `sims4_overlay_render.log` for deduplicated `render_complete status=sim_rendered` records. This software record does not establish visual correctness. Do not use this procedure to infer Phase 4/6 visual completion.
