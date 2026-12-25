# Phase 1 record: bounded read-only Tuning probe

**Status:** implementation and independent package evidence recorded; in-game execution pending.

## Static evidence

Primary local inputs are `decompile/outputs/ea-xml-analysis-20261225/INDEX.txt`, its seven analysis TXT/CSV outputs, and `decompile/outputs/ea-verification-20261225/{core,simulation}/converted`.

- `simulation/converted/services/__init__.py` exposes `get_instance_manager`; `core/converted/sims4/tuning/instance_manager.py` exposes `types` as `_tuned_classes` and `get(...)` through the registered key lookup. `types` access warns if loading is incomplete.
- `core/converted/sims4/tuning/instances.py` defines `TunedInstanceMetaclass`, `TuningBlueprintBase`, and dynamically created `TuningBlueprint`; `instanced_class_manager.py` defines `InstancedClassManager`. Static resource declarations show BUFF and TRAIT use instanced-class managers. Treat these as distinct shapes.
- A resource key has type, instance, and group. `get(id)` lookup uses the manager type and can return no match. The displayed manager key is not proof of the original group or winning package source.
- `INSTANCE_TUNABLES` is a declaration map, not a safe inventory of live values. XML values are converted against a declared template; tags alone do not establish value types. `TunableReference` resolution depends on manager type, load order, and restrictions.
- Merged tuning and native resource loading cross a native boundary. Static evidence does not establish arbitrary XML loading, external hot reload, complete mod precedence, or safe mutation.

## Owned implementation

`tuning_patch_library/src/` holds a standalone root-level entrypoint and `tuning_patch_library` package. `tuning_patch_library/fixtures/` contains synthetic metadata only. The command `tuning_patch_library.probe` is read-only and intended for Live Mode. It only inspects an allowlist of manager types, limits the total sample count, emits manager counts and up to three identity samples per type, compares each sampled manager entry with `manager.get(instance_id)`, and does not dump fields/values, access user saves, write diagnostics, or use networking. Missing Types/manager states are reported as unavailable.

The offline synthetic probe contract was exercised through a stubbed Sims API: four fixture entries yielded a reported count of four, the three-entry per-manager cap held, class and Blueprint shapes were distinguished, and all sample ID lookups returned the same object. The output remained within the fifteen-sample total cap. This confirms owned code against the synthetic contract only.

The independent archive is built to `dist/TuningPatchLibrary-phase1-r2.ts4script` using CPython 3.7.5. It contains exactly `tuning_patch_library_entry.pyc`, `tuning_patch_library/__init__.pyc`, and `tuning_patch_library/commands.pyc`, each with magic `420d0d0a`. SHA256: `a0658688ad604cc1bbcdff55665f4c1351b7109ee325da87ebac86c4b4dc3f93`. The earlier first build remains as `dist/TuningPatchLibrary-phase1.ts4script` (SHA256 `dad93e3ca89297f1b69ce194074fc422e11c2eb3ff4f06ba547369763775ac64`); the builder refuses to overwrite it. The fixture contract is `tuning_patch_library/fixtures/probe_contract.json`. These are archive/bytecode and synthetic fixture evidence, not proof that Sims loads it or that the console command runs.

## In-game probe to run later

After separately placing this archive through the user's normal approved workflow and entering Live Mode, run `tuning_patch_library.probe`. Capture only the command output. Repeat once if a manager is reported unavailable after load settles. Do not run any write/restore action; this version contains none. Record manager counts, sample shapes, and actual errors without taking save files or tokens. This handoff is a procedure only; no game was launched, no Mods folder was changed, and no save was read or modified in this phase.

## Unknowns

In-game import, registration and command execution; manager readiness and counts for the current build; exact blueprint sample behavior; whether declared tuning fields can be reflected without descriptor side effects; and whether specific fields can be safely applied/restored. No current tuning field value is emitted yet because a safe schema-to-runtime-value reflection path has not been established. Phase 2+ must not infer these from the offline archive build.
