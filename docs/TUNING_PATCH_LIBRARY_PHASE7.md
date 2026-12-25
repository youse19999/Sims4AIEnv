# Phase 7: AI API and CLI

`api.py` provides bounded identity-only search, declared-safe scalar inspection, patch construction, schema validation, offline preview, explicit install/uninstall from the workspace store, independent store/runtime status, and journal access. The exact supported live adapter remains Buff 32943 `Buff_Near_MyChild.ui_sort_order`, integer. Other attributes and targets remain unsupported or unknown.

CLI entry point is `tools/tuning_patch_library.py`; commands are `validate`, `dry-run`, `register`, `list`, `show`, `remove`, `preview`, and `journal`. Results are JSON; errors return exit code 2. Registration only stores an inert definition. Runtime installation still requires an explicit game-thread API call. No code auto-applies stored patches.

Run from repository root:

```powershell
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py validate .\tuning_patch_library\fixtures\patch_minimal.json
.\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py --store .\tuning_patch_library_store register .\tuning_patch_library\fixtures\patch_minimal.json
```

Evidence: CLI validate and dry-run entry points returned JSON; fixtures pass all schema and runtime tests. There is no game-side persistence or UI.
