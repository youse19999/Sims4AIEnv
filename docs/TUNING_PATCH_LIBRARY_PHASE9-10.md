# Phase 9–10: host integration and distribution notes

## Phase 9: host-side integration

- Fixed `IpcServer.send_api` to emit the protocol shape the game dispatcher expects: `action: "api"` with `payload: {op: operation, ...}`. Payloads remain object-only and reserved protocol keys are rejected.
- Added `--game-version` to host CLI install/uninstall. This is an explicit observed value passed to the game compatibility check; the host does not claim to detect or verify the installed game version.
- CLI install/uninstall now exit nonzero unless the game response has `ok: true` and the matching `installed`/`uninstalled` status. Other results, including failed/partial restore, remain in returned JSON and are recorded as the actual game status in the optional journal.
- Added `api <JSON>` to the interactive controller to issue multiple structured requests within one authenticated session. Raw `exec` remains a development-only escape hatch and is not an OS sandbox.
- Added an end-to-end synthetic test through public `send_api`, the live fixture socket, `GameClient` queue, game `_execute` dispatcher on the fixture main-thread alarm, and response. It verifies nested payload contents and preserves failed and partial status data. The API dispatcher is replaced by a synthetic test function; no game modules or real game session are used.

## Host reconnect correction

- A live read-only reconnect attempt found that a newly started public interactive CLI reused `host-1`; the game retains its duplicate-ID replay set across authenticated IPC sessions, so the first `inspect_tuning` was rejected. Each host server now creates a random per-session request prefix and appends its sequence number. IDs remain below the game's 80-character limit, and game-side replay protection is unchanged.
- Added a focused fixture that makes requests in two distinct authenticated host sessions without clearing game replay state, verifies distinct bounded IDs, and confirms that replaying the earlier ID is still rejected.
- Fixture verification: `..\.venv37\Scripts\python.exe -m unittest discover -s tuning_patch_library\tests -v` — 34 tests; `..\.venv37\Scripts\python.exe -m unittest discover -s tests -p 'test_tuning_patch_ipc.py' -v` — 6 tests. The final read-only live retest passed; see the final evidence below.

Verification: `.venv37\Scripts\python.exe -m unittest discover -s tuning_patch_library\tests -v` passed 34/34 tests. Repository CLI validate, dry-run, register/list/show/journal/remove/journal were run with the synthetic `patch_minimal.json` in a temporary workspace and returned expected JSON. Both IPC `--help` entry points and the structured CLI `--help` were checked. No live IPC request was issued by the implementing worker; the final integration retest is documented below.

## Phase 10: artifact and distribution

- Preserved the live-verified Phase 8 r4 archive without rebuilding it. Rechecked SHA256: `3F98F208904F5120DCE4419ABFC305BF82AA7ACCAFDA438F150FA84D61BEF313`.
- Added the library-specific README and AGENTS guidance. The game-side install already observed in the earlier Root session remains the same artifact. Updating this `.ts4script` would require a game restart to load the changed file; host-only changes do not.
- Earlier Root live-session evidence is documented in `TUNING_PATCH_LIBRARY_PHASE8_RUNTIME.md`. The reconnect correction is host-only; no game source or archive change is needed. The parent reused the paused session and verified the fresh host session no longer collided with retained replay IDs.

## Evidence boundaries

Live observed: the approved Buff 32943 `Buff_Near_MyChild.ui_sort_order` 1→2→1 workflow and structured install/list/uninstall in Phase 8, plus the final public interactive CLI read-only reconnect and raw exec/exception results. Synthetic: additional host/fixture cases. Unverified: additional targets/fields, UI effects, public one-shot install/uninstall CLI against the live game. No save was written.

## Final live verification (2026-12-25 JST)

- Independent tests: 34 library + 6 IPC = 40/40 passed; archive SHA256 and 11 pyc magic unchanged.
- In the existing paused OverlayTest session, with no game restart, the fixed public interactive CLI connected on 127.0.0.1:47632; `inspect_tuning` succeeded with a session-unique request ID and integer value 1. The next public `list` returned an empty list.
- Benign `exec` printed `tpl final smoke` and returned 42; a deliberate `ValueError` returned ok=false, exception type, message, and traceback. No tuning changes made in this final read-only session.
- External CLI `:quit` exited normally; no port 47632 listener remained; game console `ipc_stop` displayed `IPC stopped (manual)`. Game remained paused; no save written. Earlier approved JSON install and uninstall, including 1→2→1, are documented in Phase 8 runtime evidence.
- Artifact: `dist/TuningPatchLibrary-phase8-r4.ts4script`, SHA256 `3F98F208904F5120DCE4419ABFC305BF82AA7ACCAFDA438F150FA84D61BEF313`. Host fixes require no archive rebuild.
