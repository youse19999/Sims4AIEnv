# Phase 0 record: independent library design

**Status:** complete as a design record. No game behavior is claimed.

The new project is `tuning_patch_library/`, outside the overlay's source tree and build pipeline. It produces its own `dist/TuningPatchLibrary-phase1.ts4script` archive from only its own source files. The initial interface is a game-console command, suitable for an AI or operator to invoke directly. There is no browser, WebView, panel, or dependency on the overlay's socket.

The staged scope and exit evidence are in [TUNING_PATCH_LIBRARY_PHASES.md](TUNING_PATCH_LIBRARY_PHASES.md). The first release boundary is discovery and reflection validation only. The future patch contract should carry resource type, instance ID, field path, declared type, proposed value, source/schema version, and explicit preconditions. Validation should distinguish syntax, identity, declared field, type conversion, range/enum/reference, conflict, and runtime application. Unknown cases remain unknown; no silent coercion or implicit reapply.

Phase 1 will use `services.get_instance_manager(Types.X)`, its loaded `types` mapping, and small capped samples. Instance managers can return tuned classes; `InstancedClassManager` can contain `TuningBlueprint` objects. The probe therefore reports a representation category and known identity fields only, and does not assume every result is a normal class. A dictionary's `INSTANCE_TUNABLES` declaration names are a possible schema lead, not the same as safe current values. Arbitrary `getattr`, descriptor evaluation, or recursive value dumping is out of scope.

**Not established:** which live managers are ready at a particular command time; complete per-field schema availability; safe reflective current values; a supported public runtime reload route; write/restore semantics; and in-game load/command behavior for this package.
