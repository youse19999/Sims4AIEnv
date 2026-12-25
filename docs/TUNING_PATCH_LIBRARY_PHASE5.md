# Phase 5: conflicts, transaction tracking, and packaging

**Status:** implemented; synthetic fixtures passed. Phase 5 preserves the Phase 2 JSON validator and Phase 3 offline read-only adapter/dry-run. The new independent artifact is built by `tuning_patch_library/build_phase5.py` under project CPython 3.7.5; it refuses to overwrite an existing candidate and writes a SHA256 manifest.

The runtime operation rejects duplicate patch IDs with differing content, reinstallation of an identical ID, duplicate target-field claims in one operation, unresolved dependencies, and dependency cycles. Dependencies among the submitted patches determine install order; uninstall reverses it. The in-memory registry binds ID to canonical patch content, snapshot, and installed value. This registry only tracks operations made through this library in the current Python session. It cannot see writes by other mods or external code. Uninstall checks the live value before restoring and leaves drift untouched.

Adapter write/restore outcomes are verified by rereading. A failed install attempts reverse-order guarded rollback and reports each restoration outcome. A partial rollback can leave a changed field; its status is returned explicitly. Registry state is recorded only after all writes verify. No automatically applied patches and no UI exist.

Compatibility: only Buff 32943 (`Buff_Near_MyChild`).`ui_sort_order` integer has prior game evidence of a 1→2→1 change and independent reread. Phase 4/5 implementation, fixture runs, and artifact build do not add an in-game Phase 4/5 test. All other fields, tuning targets, and runtime effects remain unverified/unsupported.

Verification in the synthetic suite covers successful install/restore, stale expected value, verification failure and guarded rollback reporting, restore drift protection, duplicate target/ID, unresolved/cyclic dependency, exact type and numeric bounds, and thread ownership. Existing Phase 2/3 and IPC regression suites are also run. The live manual procedure is described in Phase 4; no game or save access is needed for this build.
