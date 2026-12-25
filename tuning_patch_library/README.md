# Tuning Patch Library

Independent Sims 4 tuning inspection and patch management library. Offline patch definitions are validated and stored as inert documents. Live operations require an explicit request through the authenticated localhost IPC controller. There is no UI and no auto-apply on startup or save.

## Verified game artifact

The current game-side candidate is `../dist/TuningPatchLibrary-phase8-r4.ts4script`, SHA256 `3F98F208904F5120DCE4419ABFC305BF82AA7ACCAFDA438F150FA84D61BEF313`. It was observed in the dedicated paused OverlayTest session. Keep this exact artifact when using the current proof. The Phase 5 and Phase D archives are preserved. Building a new candidate does not update the installed game artifact; any game-side archive change needs a separate game restart and verification.

The real game session proved only the approved Buff 32943 (`Buff_Near_MyChild`) `ui_sort_order` integer change 1→2→1 via the corrected structured request envelope. No save was manually written. Search/inspect/list/install/uninstall claims should be read alongside the Phase 8 record; the UI behavior of other objects and other fields is not established.

## Structured IPC

Start the host listener using the CLI entry point:

```powershell
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library_ipc.py inspect_tuning --manager buff --tuning-type BUFF --tuning-id 32943 --field ui_sort_order
```

The CLI prints a one-session token. In the game console, explicitly start IPC with `tuning_patch_library.ipc_start <token>`. The listener binds only to `127.0.0.1`, allows one authenticated client, and can be stopped with `tuning_patch_library.ipc_stop` in game and Ctrl+C/exit on the host. Do not publish the token. The default token is random lowercase hex and is not logged by the server.

For an install/uninstall of a document whose target is supported by the live adapter, pass the patch document and the observed game version (the CLI does not independently detect or attest this value). Live writes are currently limited to Buff 32943 `Buff_Near_MyChild.ui_sort_order` as an integer; `fixtures/patch_minimal.json` is synthetic and is not a live-write example:

```powershell
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library_ipc.py install --patch-file <approved-patch-document.json> --game-version 1.130.87.1020 --store .\tpl-store
```

Supported operations: `search_tuning`, `inspect_tuning`, `install`, `uninstall`, and `list`. Install/uninstall exit successfully only for the corresponding game result status (`installed` or `uninstalled`). A transport-success response with `failed`, `partial_restore`, or another status is reported as non-success and journaled with that actual status. The optional store is a workspace-local host store; it does not install anything by itself.

The interactive controller `tools/tuning_patch_ipc.py` keeps one authenticated session open. Enter `api {"operation":"inspect_tuning","payload":{"manager":"buff","tuning_type":"BUFF","tuning_id":"32943","field":"ui_sort_order"}}` for structured operations. It also offers `exec <Python>` for development investigation. That REPL runs with game-process privileges and is not an operating-system sandbox; use only trusted code.

Every host listener uses a fresh random request-ID prefix, followed by a per-session sequence number. This prevents a restarted host CLI's first request from colliding with the game's replay IDs retained across IPC reconnects. Game-side duplicate-ID rejection remains active. A live read-only reconnect test exposed this issue; the host correction passed the fixture and the final live reconnect retest.

## Offline library and AI use

```powershell
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py validate .\tuning_patch_library\fixtures\patch_minimal.json
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py --store .\tpl-store register .\tuning_patch_library\fixtures\patch_minimal.json
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py --store .\tpl-store list
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py --store .\tpl-store show <patch-id>
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py --store .\tpl-store journal
```

Python consumers can import `tuning_patch_library` from `src/` and use the `PatchStore`, `loads`/`validate_document`, `dry_run`, and structured API helpers. Keep patch documents as JSON; do not turn untrusted input into Python source. Structured game writes remain limited to the exact supported/approved targets and validated public attributes.

## Evidence boundaries

- `docs/TUNING_PATCH_LIBRARY_PHASE8_RUNTIME.md`: Root-observed game session results, exact approved target and artifact hash.
- `tuning_patch_library/tests/`: user-authored synthetic fixtures. They exercise host-to-game wire contract and response handling, not Sims runtime behavior.
- Phase 9–10 host edits passed 40 synthetic tests and the public interactive CLI was live-retested after reconnect: inspect returned integer 1, list returned empty, raw exec returned stdout and 42, and a deliberate ValueError was returned. The JSON install/uninstall roundtrip was live-proven earlier through the same underlying host request sender; other targets/fields remain unverified.
- No game source, EA files, Mods/profile/save directories, or existing game-side archive were changed for Phase 9–10.
