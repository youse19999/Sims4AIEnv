# Phase 2: patch document and schema

**Status:** implemented; offline fixtures and CLI validation exercised. No game code or runtime tuning data is used.

Version 1 documents use `sims4-tuning-patch-library`, a numeric format version, and a bounded list of patches. Each patch has a unique identifier, manager and tuning type labels, a 64-bit resource ID represented as a hex string, exactly one public attribute name, `replace`, an explicit typed expected old value, a typed proposed value, provenance, and library/game compatibility labels. Dependencies have a reserved structured representation (`patch_id`, `minimum_version`) for later resolution. Phase 2 validates their shape but does not load or enforce them.

The machine-readable JSON Schema is `tuning_patch_library/schema/patch-v1.schema.json`; the dependency-free CPython 3.7 validator is authoritative for runtime limits and rejects duplicate JSON keys, unknown keys, NaN/Infinity, booleans passed as numbers, malformed IDs, private/path-like or multi-segment attributes, oversized inputs/arrays, nested arbitrary arrays, and unsupported operations. Reference values carry manager/type/ID strings only. Parsing never imports user-supplied modules or evaluates expressions.

Run from the repository root:

```powershell
\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py validate .\tuning_patch_library\fixtures\patch_minimal.json
```

The root wrapper adds the owned source package to Python's import path. Schema shape and synthetic fixture behavior do not prove game compatibility.

Verification record: all 16 Phase 2–3 fixture tests passed under `.venv37` CPython 3.7.5. The Phase 3 independent `.ts4script` includes validator and dry-run modules; SHA256 `48f3fbd227ae68c75b04f2dbba73735dc01a3ccd56aeff80c8a3f037960b11c5`. The preserved Phase 1 r2 archive remains SHA256 `a0658688ad604cc1bbcdff55665f4c1351b7109ee325da87ebac86c4b4dc3f93`.
