# Package Builder and Python bridge

The C# `PackageBuilder` CLI uses the existing, locally installed S4Studio assembly. The bridge needs only the Python 3.7.5 standard library and the installed `dotnet` command. Neither S4Studio nor EA/game files are copied into this project.

From the workspace root in PowerShell:

```powershell
$env:S4STUDIO_DLL = 'G:\funya\Sad\s4s\S4Studio.dll'
.\.venv37\Scripts\python.exe .\tools\package_builder.py --workspace-root . smoke
.\.venv37\Scripts\python.exe .\tools\package_builder.py --workspace-root . --result-json .\build\package-builder-smoke.json smoke
.\.venv37\Scripts\python.exe .\tools\package_builder.py --workspace-root . list .\dist\MerumeruBuff.Experimental.r3.package
.\.venv37\Scripts\python.exe .\tools\package_builder.py --workspace-root . build .\package_builder\examples\synthetic-manifest.json
```

`--studio-dll PATH` overrides `S4STUDIO_DLL`. `--workspace-root PATH` is required and defines the working directory for relative CLI paths. Build, create, extract, add-xml, and remove destinations must resolve inside that root. Build manifests default to their existing `dist/` destination when their `output` says so. The bridge never selects the game's Mods directory. C# CLI checks the final output does not already exist; choose a fresh filename for every build. Result JSON also refuses to overwrite an existing file and records argv, cwd, stdout, stderr, duration, and exit code. Captured stdout/stderr are forwarded unchanged, and the bridge exits with the CLI's code.

The bridge forwards CLI verbs and arguments without a shell: `smoke`, `list`, `extract`, `simdata-info`, `stbl-info`, `create`, `add-xml`, `remove`, `hash32`, `hash64`, `scan-id`, and `build`. See `examples/` for synthetic and Buff manifests. Run the wrapper with no CLI verb to see the C# usage after specifying bridge options.

## Verified R3 package

`dist/MerumeruBuff.Experimental.r3.package` is the user-inspection artifact. SHA256: `BE12D199ECF0F987086323EFFC37C26AD5AFC83658D3718452C11814A9BACAC3`. Runtime evidence is in [`../docs/MERUMERU_BUFF_R3_RUNTIME.md`](../docs/MERUMERU_BUFF_R3_RUNTIME.md): a new game load showed the Japanese name and description and programming icon in the native moodlet UI; ActiveSim buffs changed 14→15 while all prior entries stayed intact. The previous session was exited without saving before installing R3. After the verified R3 session, the game remained paused with the Buff attached; no save was written, IPC was stopped, and the R3 package remains installed for inspection.

To install for a separate manual inspection, copy only this exact package into the user's Mods folder and verify its SHA256 there before launching. To roll it back, exit the game without saving, verify the Mods file has this exact SHA256, then remove only `MerumeruBuff.Experimental.r3.package`. Do not replace other Mods or touch saves.

Limits: only this Buff schema and one game build were exercised; arbitrary SimData schemas, custom image encoding, persistent save behavior, and English in-game UI were not demonstrated. The English STBL exists and was read offline. Existing S4Studio and game files must stay local.

Wrapper verification, all on disposable synthetic files and the CPython 3.7.5 entry point, is recorded in [`../docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md`](../docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md). Do not rebuild the R3 path: CLI outputs are intentionally no-overwrite.
