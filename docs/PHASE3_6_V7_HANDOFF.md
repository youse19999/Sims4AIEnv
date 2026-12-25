# Phase 3-6 v7 handoff (historical)

The v7 artifact and instructions below are retained for audit. The parent’s 2026-12-25 live test found that module load, command registration, local authentication, connection, and a manually requested snapshot succeeded, while recurring tracking failed with `TypeError` at 19:10:39. The next artifact is v8; use [`PHASE3_6_V8_HANDOFF.md`](PHASE3_6_V8_HANDOFF.md) for it. v7 is not a Phase 4/6 completion.

Artifact: `dist/Sims4Overlay-phase3-6-v7.ts4script`

Build with the workspace's CPython 3.7.5 and no sample module:

```powershell
.\.venv37\Scripts\python.exe tools\s4env.py build --output dist\Sims4Overlay-phase3-6-v7.ts4script --exclude sample_mod.py
.\.venv37\Scripts\python.exe tools\s4env.py verify dist\Sims4Overlay-phase3-6-v7.ts4script
Get-FileHash dist\Sims4Overlay-phase3-6-v7.ts4script -Algorithm SHA256
```

The external panel uses the already installed Python 3.14.6 and pywebview 6.2.1:

```powershell
$env:S4_OVERLAY_TOKEN = '<same-local-session-token>'
python -m external_app.main --host 127.0.0.1 --port 47631
```

Append `--hud` to opt in to transparency, topmost, and game-window following. Normal mode is frameless with no transparent or click-through style. HUD controls expose follow, pointer pass-through/input mode, topmost, minimize/restore, and explicit move/resize. When the game is minimized or not found, follow leaves the panel at its last position. The panel retains connected/disconnected and active/no-active display state.

In game, `sims4_overlay.connect` starts recurring read-only sampling from a Sims alarm callback on the game thread. It detects connection/reconnect, zone, household, active Sim, and pause changes and attaches an increasing generation to snapshots; reconnection causes current state to be resent. A missing active Sim sends an explicit empty event so the external state clears. `sims4_overlay.disconnect` cancels the alarm and stops the client; interpreter shutdown also calls disconnect. `sims4_overlay.snapshot` remains available for an immediate one-off read.

The local log `%USERPROFILE%\sims4_overlay_phase2_4.log` records bounded Sim ID/name/mood/need values when a snapshot is queued, plus lifecycle event identifiers. It never writes the JSON config or token. No real values were present in the parent's v6 logs; the new log only records values after the v7 build is run.

The fixture suite and archive checks are recorded in `TEST_RESULTS.md`. The parent must still verify the v7 game-thread alarm API, actual live fields, real panel rendering, HUD transparency/click-through/focus/follow, lifecycle changes, and graceful game shutdown. Do not treat fixture success as live confirmation. Phase 7 game-state mutation was not added.
