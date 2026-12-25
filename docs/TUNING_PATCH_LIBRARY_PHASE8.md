# Phase 8: structured host/game IPC

Structured JSON requests use existing authenticated localhost IPC and the existing game-thread queue. The host controller exposes `IpcServer.send_api(operation, payload)`; `tools/tuning_patch_library_ipc.py` provides a one-shot CLI that starts the authenticated localhost listener, prints its token, waits for an explicit in-game `ipc_start` call, then sends one structured request. Supported operations include bounded `search_tuning`, exact allowlisted `inspect_tuning`, explicit `install` and `uninstall` with a validated document, and current-session `list`. All adapter calls execute on the established game thread. The authenticated start/stop lifecycle, queue caps, response envelope, stdout/stderr/error handling, and raw Python `send_code` investigation route remain available.

`_safe_value` returns primitive JSON values directly, accepts only plain string-key dictionaries within existing per-container/depth limits, encodes list/tuple with the existing tagged format, and reports unsupported values without calling `repr`. Fixture coverage confirms dictionary output through the real `_execute` result path and rejects unsupported operations. Host CLI store files do not automatically mirror into the running game process; the caller passes the validated document in the explicit install request.

## Root manual check (only previously approved field)

After the established IPC session is connected, use a one-patch document targeting BUFF `0x80AF` (`32943`) / `ui_sort_order`, expected integer `1`, proposed integer `2`:

1. `send_api('install', {'document': doc})`; require `status=installed`.
2. Separate `send_api('inspect_tuning', {'manager':'buff','tuning_type':'BUFF','tuning_id':'0x80AF','field':'ui_sort_order'})`; require `2`.
3. `send_api('uninstall', {'document': doc})`; require `status=uninstalled`.
4. Separate inspect again; require `1`.
5. Do not save the game.

The one-shot CLI closes its host session after each request; for each separate step, launch it again and explicitly connect with its newly printed token. A persistent Python host `IpcServer` can instead issue several `send_api` calls in one session. This manual check has not been run for Phase 8. The earlier Phase D experiment remains the only live mutation proof. Do not broaden testing to other fields or targets.
