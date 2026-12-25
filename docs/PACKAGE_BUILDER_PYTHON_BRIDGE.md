# Package Builder Python bridge verification

Verified 2026-12-26 with the project `.venv37` interpreter (`Python 3.7.5`), `dotnet 10.0.400`, local S4Studio 3.2.6.6 at `G:\funya\Sad\s4s\S4Studio.dll`, and no added Python dependencies. All writes below were under the workspace `build/` directory. No game, Mods, or save operation was part of this verification.

The tested entry point was `python .\tools\package_builder.py --workspace-root .`; S4Studio was selected through `S4STUDIO_DLL`. Results:

| Check | Result |
|---|---|
| `smoke` | Exit 0; reflection loaded S4Studio and CLI created/reopened its disposable XML package with the expected TGI. `build/phase9-smoke-result.json` records argv, stdout, stderr, duration, and exit code. |
| Three-resource JSON build | Exit 0; synthetic Buff XML plus Japanese and English STBL resources wrote `build/phase9-multi.package`. |
| `list` reopen | Exit 0; showed all three entries, including locale encoded in the Japanese STBL instance. |
| `extract` reopen | Exit 0; extracted Buff XML matched the manifest fixture. |
| Existing output | Re-running build refused the already existing package with CLI exit 1. SHA256 immediately before and after was identical. The pre-existing `build/package_builder-fixture.package` was also left intact when the example manifest correctly refused to overwrite it. |
| CLI failure | Listing a deliberately malformed synthetic package returned exit 1. `build/phase9-invalid-result.json` captured that exit code and stderr. |
| Workspace output guard | A manifest targeting `../outside.package` was refused by the bridge with exit 2 before the CLI ran. |
| Ignore coverage | `git check-ignore` matched `package_builder/bin/.../PackageBuilder.dll`, `package_builder/obj/project.assets.json`, and the generated R3 `.package`. `git ls-files package_builder/bin package_builder/obj` returned no tracked build files. |

The tested build used a uniquely named `build/phase9-multi.package` synthetic artifact; the example manifest's previous fixture was not overwritten. The R3 runtime artifact still hashes to `BE12D199ECF0F987086323EFFC37C26AD5AFC83658D3718452C11814A9BACAC3`. Its game proof and scope are recorded in [`MERUMERU_BUFF_R3_RUNTIME.md`](MERUMERU_BUFF_R3_RUNTIME.md). No commit or push was made.

## Known bounds

The wrapper validates its project root and CLI output destinations, but passes read inputs and CLI syntax through to the existing C# CLI. The C# CLI's `list` currently treats a nonexistent package as an empty package (exit 0); the explicit failure check therefore used malformed package bytes. The wrapper preserves that CLI behavior and its exit code. Buff-specific custom image encoding, arbitrary SimData schemas, persistent save behavior, and English in-game display remain unverified.
