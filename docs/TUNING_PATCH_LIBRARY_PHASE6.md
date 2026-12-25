# Phase 6: workspace patch store

`PatchStore` stores one strict schema/version 1 patch document per patch ID in the selected workspace. JSON is canonicalized with stable key ordering, SHA256 is reported, stored data is revalidated on every read, and corrupt legacy files are surfaced instead of overwritten. Same-directory temp writes are flushed and atomically replaced. Append-only journal entries capture register/remove and runtime install/uninstall statuses, including partial result details. Store definition state is distinct from the in-memory current-session installed registry. Startup never applies definitions; a previous session registry is never restored.

Use `--store <workspace-dir>` or `TPL_PATCH_STORE`; default is `tuning_patch_library_store` under current working directory. `remove` removes an inert definition and does not claim to undo live changes. Explicit reapply rechecks document validity, expected live snapshot, allowlist, and supplied game version. Compatibility marked `unknown` remains unverified.

Fixture evidence: round-trip, journal, and corrupt document reporting passed. Atomic replace is implemented on the local workspace filesystem; crash injection and concurrent writers are not covered.
