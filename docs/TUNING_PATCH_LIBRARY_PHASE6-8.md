# Phase 6: workspace patch store

Phase 6 adds `store.PatchStore`, rooted in the caller-selected workspace (CLI `--store`, or `TPL_PATCH_STORE`; fallback is `tuning_patch_library_store` in the current workspace). It stores one validated patch document per patch ID as sorted canonical JSON, preserves schema/version 1, reports SHA256, validates all data on read, and surfaces corrupt files as `corrupt` without silently replacing them. Writes use a same-directory temporary file, flush/fsync, and atomic replace. The append-only journal records registration, removal, install/uninstall outcomes, and partial/failure details. Removing a stored definition does not claim to uninstall a live patch. Runtime state is session-only; no prior registry is restored after game restart and nothing applies at startup.

Reapply is explicit through the API/IPC install call. It revalidates document schema, current expected values, allowlisted adapter status and the supplied game version (`unknown` compatibility stays explicitly unverified). A caller must separately inspect current state. Store definitions and runtime-installed status are shown independently.

# Phase 7: AI-facing API and CLI

`api.py` exposes bounded identity-only `search_tuning`, allowlisted `inspect_tuning`, `create_patch`, `validate_patch`, offline `preview_patch`, explicit `install_stored`/`uninstall_stored`, `list_status`, and store journal access. Runtime adapter support remains exact Buff 32943 (`Buff_Near_MyChild`) `ui_sort_order` integer. Other attributes are unsupported; unknown values remain unknown. No inferred field is written. CLI accepts machine JSON and status through `tools/tuning_patch_library.py`: `validate`, `dry-run`, `register`, `list`, `show`, `remove`, `preview`, and `journal`; errors exit 2. Store registration is not runtime installation.

# Phase 8: structured IPC

The existing authenticated loopback socket, explicit in-game start/stop, bounded queue, one-request-per-game-thread alarm, and raw Python `exec` investigation path remain. Host `IpcServer.send_api(operation, payload)` sends a structured JSON operation. In-game structured operations include bounded `search_tuning`, allowlisted `inspect_tuning`, and explicit `install`/`uninstall` with a validated patch document. Runtime registry remains only in the current game session. `_safe_value` supports bounded string-key dictionaries and the existing typed list/tuple encoding, with depth/item/string caps and no arbitrary `repr`. The client continues returning result/stdout/stderr/errors using the existing frame protocol. Host-side store remains separate from game process state.

## Synthetic verification and limitations

Run `..\.venv37\Scripts\python.exe -m unittest discover -s tuning_patch_library\tests -v` from repository root. Fixtures cover prior regressions, cross-document target conflict, dependent uninstall refusal, corruption detection, store/journal round trip, structured IPC dict results, and unsupported structured operations. Phase 8 in-game API has not been exercised live; previously proven game mutation remains only the approved Buff 32943 field. Do not save the game during manual verification.

Suggested Phase 9: CLI ergonomics and store backup/repair workflow. Phase 10: broader adapter evidence only after per-field explicit runtime proof.
