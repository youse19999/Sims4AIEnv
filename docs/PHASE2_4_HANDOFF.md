# Phase 2-4 v6 handoff

Historical v6 artifact instructions. Parent-confirmed live v6 connection, ping/pong, snapshot-event receipt, forced disconnect, reconnect, and explicit disconnect are recorded in `TEST_RESULTS.md`. The current Phase 3-6 implementation and v7 procedure are in `PHASE3_6_V7_HANDOFF.md`; this page preserves the v6 setup details.

Artifact: `dist/Sims4Overlay-phase2-4-v6.ts4script` (Python 3.7.5, root/package `.pyc` layout). The archive contains the dedicated entry and seven `sims4_overlay` modules; it excludes `sample_mod.py`.

SHA256: `977E5CBB40BDFAE333EDD50EEB2BB02039821C45CB3947FA5D5311FE3A75C99A`. Every member has bytecode magic `420d0d0a`. Members: `sims4_overlay_entry.pyc`, `sims4_overlay/__init__.pyc`, `sims4_overlay/client.pyc`, `sims4_overlay/commands.pyc`, `sims4_overlay/integration.pyc`, `sims4_overlay/lifecycle.pyc`, `sims4_overlay/protocol.pyc`, `sims4_overlay/telemetry.pyc`.

## Prepare the local shared token

In a PowerShell window at the project directory, create a local token and the game-side config. The same window keeps the token in the external server environment. The config is in the normal Sims 4 Documents folder and is not part of the build.

```powershell
$token = [guid]::NewGuid().ToString('N')
$env:S4_OVERLAY_TOKEN = $token
$configPath = Join-Path $env:USERPROFILE 'Documents\Electronic Arts\The Sims 4\sims4_overlay.json'
$configDir = Split-Path -Parent $configPath
New-Item -ItemType Directory -Force -Path $configDir | Out-Null
@{ token = $token; port = 47631 } | ConvertTo-Json -Compress | Set-Content -Encoding ASCII -Path $configPath
```

## Start and check

Use the normal window to display the WebView panel:

```powershell
python -m external_app.main --host 127.0.0.1 --port 47631
```

For a terminal-only server check, use `python -m external_app.main --host 127.0.0.1 --port 47631 --headless`. Server stdout must show `authenticated peer=127.0.0.1` after the game connects. A successful game ping logs `ping_pong id=game-ping-1` on the server and `ping_response pong` in `%USERPROFILE%\sims4_overlay_phase2_4.log`. The server prints no token.

In Live Mode, run these commands in order:

1. `sims4_overlay.connect` — starts the bounded worker, which dials only `127.0.0.1`.
2. `sims4_overlay.status` — should report `local server connected` after authentication.
3. `sims4_overlay.ping` — should produce the matching pong evidence above.
4. `sims4_overlay.snapshot` — reads the current active Sim on the game thread and sends its string ID, name, mood, and available need values to the panel. No sample values are inserted.
5. `sims4_overlay.disconnect` — stops the worker; status should report disconnected.

The game diagnostics are `%USERPROFILE%\sims4_overlay_phase2_4.log`; they contain connection state, command events, errors, and ping result, but not the token. If configuration or connection fails, `sims4_overlay.status` remains usable and no game state is changed. The real game load, live snapshot APIs, and panel update still require parent-run validation with this new artifact.
