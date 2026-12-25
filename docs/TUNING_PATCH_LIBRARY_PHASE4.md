# Phase 4: explicit live install and restore

**Status:** implemented; synthetic runtime fixtures passed. This phase adds `runtime.install_patch(document, adapter, registry=None)` and `uninstall_patch(...)`. Calls are explicit; there is no launch, startup, save, or UI hook. Install validates the full document and preflights every target and expected value before its first write, writes in dependency order, and reads each result back. Failure attempts reverse-order restoration only when the current value still equals the value this operation proposed. Uninstall preflights all entries and refuses to overwrite a drifted value.

The live adapter is deliberately allowlisted to manager `buff`, tuning type `BUFF`, resource ID `32943` (`0x80AF`, `Buff_Near_MyChild`), public `ui_sort_order`, exact integer type. It checks `get_tunables()` before reading/writing, re-resolves through the instance manager, and requires the thread captured by the IPC game-thread alarm. Numeric range is nonnegative signed 32-bit. Other fields, IDs, types, references, and nested paths remain unsupported by this live adapter. `visible`, mood weights, and other observed fields are not enabled.

The existing Phase D test (1→2→1, separate reread) establishes mutability and restoration for this specific target field. It does not establish UI effects, other tuning fields, save persistence, or effects on existing instances. Phase 4 has not been run in game. Its runtime fixture is synthetic.

Short development IPC example, run as code on the game thread (target currently must have expected integer value 1):

```python
from tuning_patch_library.patches import loads
from tuning_patch_library.runtime import install_patch, uninstall_patch
from tuning_patch_library.ipc_game import make_live_adapter
doc = loads(PATCH_JSON_TEXT)
adapter = make_live_adapter()
installed = install_patch(doc, adapter)
# Only after reviewing installed result and current state:
# restored = uninstall_patch(doc, adapter)
```

For an eventual live fixture, first read and confirm the exact target and expected value, submit one install request through the already verified IPC, inspect its result, then submit uninstall and read back the value. Do not save. That procedure is documentation only; no Phase 4 game write was performed.
