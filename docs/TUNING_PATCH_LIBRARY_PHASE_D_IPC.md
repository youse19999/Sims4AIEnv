# Phase D: opt-in Python IPC

## Scope and boundary

Phase D adds a development-only, one-controller TCP/NDJSON path independent of Overlay v11. The game connects outbound to `127.0.0.1:47632`; Overlay's `47631` port, config, package, and archive are unchanged. No browser or tuning UI is involved. The existing patch schema, validator, dry-run, `probe`, `counts`, and `probe_type` remain in the independent package.

The game starts disconnected. A user starts the external CLI, then explicitly runs `tuning_patch_library.ipc_start <token>` in the game console. A one-second real-time alarm dispatches at most one accepted request per tick on the game thread. Socket threads only handle bytes and bounded queues. `ipc_stop`, connection loss, zone teardown, interpreter shutdown, or the 30-minute session limit stop the alarm and client. Only one authenticated localhost controller is accepted per server session.

This executes arbitrary Python in the Sims process with that process's privileges. It is not an OS sandbox: snippets can import modules, access files, block the game thread, or change live game state. There is no reliable hard cancellation for infinite loops or blocking native calls. Keep requests short and read-only. Only synthetic harmless snippets were tested here; no user code was sent to Sims and no live game values were changed.

`_result` is the explicit returned value. JSON-safe scalars are returned directly; lists and tuples carry a `type` and `items`; non-finite floats, oversized integers, and unsupported objects use bounded typed markers. `stdout`, `stderr`, exception type/message, and traceback are capped. A wait timeout only limits how long the CLI waits; it does not interrupt game execution.

## Manual use

1. Place `dist\TuningPatchLibrary-phase-d-ipc-r2.ts4script` through the user's normal approved mod workflow. This task did not install it, start the game, or touch Mods/profile/save data.
2. In PowerShell from the project root, start the external controller:

   ```powershell
   .\.venv37\Scripts\python.exe .\tools\tuning_patch_ipc.py
   ```

   Keep this terminal open. It prints a fresh one-session token and the exact game-console start command. Treat the token as private. The server binds only to IPv4 loopback and accepts one authenticated controller.
3. In the already-running game console, paste the printed `tuning_patch_library.ipc_start <token>` command. Check the external prompt with `:status` and the game with `tuning_patch_library.ipc_status`.
4. Use only a short, harmless read-only fixture snippet while validating the path. For example, enter `exec print('probe ok'); _result=(1, 'fixture')` in the external prompt. The CLI prints one correlated response containing `stdout`, `stderr`, and `_result`.
5. Enter `exec` by itself for multiline input, then finish with a line containing only `.`. Use `:status` to check connection state.
6. Stop from the game with `tuning_patch_library.ipc_stop`, then enter `:quit` in the external CLI. The CLI's `finally` closes the listener. If the game loses the connection or tears down the zone, the game-side client and alarm stop automatically.

If a game command is unavailable, the archive is not loaded or command registration did not succeed. This fixture work cannot establish in-game loading or behavior; do not paste an actual game-changing snippet as a test.

## Verification

Run owned fixtures with the project CPython 3.7.5:

```powershell
.\.venv37\Scripts\python.exe -m unittest discover -s tests -p 'test_tuning_patch_ipc.py' -v
.\.venv37\Scripts\python.exe -m unittest discover -s tuning_patch_library\tests -v
```

The first suite exercises the external TCP server against the game-client fixture using a mocked alarm dispatch. The code snippet records the executing thread, which matches the test/main thread. It also covers authentication rejection, bounded frames/code/requests, duplicate request IDs, stdout/stderr, exception details, tuple result encoding, and alarm stop. All IPC network resources are closed by test cleanup. The second suite is the pre-existing Phase 2–3 patch/probe fixture regression.

The separate archive is `dist\TuningPatchLibrary-phase-d-ipc-r2.ts4script`; its SHA256, Python version, bytecode magic, and members are recorded in the adjacent `.manifest.json`. Build it with:

```powershell
.\.venv37\Scripts\python.exe .\tuning_patch_library\build_phase_d.py
```

Then inspect it using the project verifier (under a Python 3.7 environment):

```powershell
.\.venv37\Scripts\python.exe .\tools\s4env.py verify .\dist\TuningPatchLibrary-phase-d-ipc-r2.ts4script
```

Owned fixtures prove only the protocol and dispatch behavior against synthetic endpoints. They do not prove the Sims loader, console command registration, `alarms.add_alarm_real_time` availability in the target game, or actual in-game socket behavior. A separately authorized in-game check is still needed.

## Runtime evidence update

The earlier authorized runtime work is recorded in `TUNING_PATCH_LIBRARY_PHASE_D_RUNTIME.md`: the Phase D archive connected to the running game over localhost, returned values/stdout/stderr and exception details, and performed a separately authorized Buff 32943 `ui_sort_order` change from 1 to 2 and restoration to 1 with an independent reread. This does not validate the Phase 4/5 install/uninstall API or any other live field.

The host server now defaults to a 64-character lowercase hexadecimal token (`secrets.token_hex(32)`). A rejected handshake receives only the fixed `authentication_failed` code; the token is never included in diagnostics. Once the first valid controller has authenticated, disconnect ends that server session and closes its listener. Start a new server to get a fresh token. These host-side changes are synthetic-tested; they were not used to re-run the game IPC.
