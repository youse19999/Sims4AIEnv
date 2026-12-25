# Package Builder status

## Phase status (2026-12-25)

| Phase | State | Evidence / limit |
|---|---|---|
| 0: API/dependency/runtime | Done | S4Studio 3.2.6.6 loaded headlessly from `G:\funya\Sad\s4s\S4Studio.dll` on .NET 6.0.36. Synthetic XML resource save/reopen TGI smoke passed. No DLL copied into this repository. |
| 1: read/list/extract | Core done | `list`, `extract`, and `scan-id` run through DBPFPackage. Synthetic package CLI roundtrip passed. `scan-id` checked all 716 local installed `.package` indexes; no matching target Buff/SimData ID, zero parse errors. Game packages were opened read-only. |
| 2: create/add/replace/remove/save | Core done | `create`, `add-xml` (exact TGI replacement), `remove`, safe no-overwrite output, and temporary-save promotion are implemented. Synthetic package roundtrip passed. |
| 3: FNV/TGI/collision behavior | Passed for local R3 | FNV32/64 and TGI supported; read-only R2 collision scans covered 716 installed game packages and 11 Mods packages and found no matching Buff, SimData or STBL TGIs; other libraries/versions unverified. |
| 4: Buff XML manifest | Passed for R3 Buff | R3 XML resource instance and internal `s` match; module, name, visible, localization, icon, mood and timeout verified by extraction and actual game load. Arbitrary tuning types not yet validated. |
| 5: baseline Buff SimData | Passed for R3 Buff | Authored 12-column Buff schema derived from a read-only reference; S4Studio generated 684-byte R3 `ActualData`, reopened and game native moodlet rendered. Arbitrary SimData schemas remain unverified. |
| 6: Japanese/English STBL and icon | Passed for R3 use case | Both STBL locales independently reopened, and Japanese name/description and reused programming icon were displayed on the native game HUD. English UI and custom icon encoding not tested. |
| 7: assembled target package | Passed for R3 Buff | `dist/MerumeruBuff.Experimental.r3.package`, SHA256 `BE12D199ECF0F987086323EFFC37C26AD5AFC83658D3718452C11814A9BACAC3`, four resources, server XML/SimData/STBL cross-resource consistency gate and separate reopen verified. R1/R2 retained as historical experiments. |
| 8: in-game check | Passed for R3 Buff case | [`MERUMERU_BUFF_R3_RUNTIME.md`](MERUMERU_BUFF_R3_RUNTIME.md): exact R3 hash, fresh game load, ActiveSim 14→15, pre-existing buffs retained, Japanese name/description and programming icon shown in native moodlet UI. Game left paused; no save; IPC stopped; exact test package remains for inspection. |
| 9: Python interface | Done | [`PACKAGE_BUILDER_PYTHON_BRIDGE.md`](PACKAGE_BUILDER_PYTHON_BRIDGE.md) records CPython 3.7.5 wrapper tests for smoke, multi-resource build/list/reopen, failure exit, no-overwrite, and output-root checks. Wrapper and usage are in `tools/package_builder.py` and `package_builder/README.md`; no added Python dependencies. |

## Build and run

The adapter is reflection-based so S4Studio remains at its existing local path and is not bundled. Set the environment variable per shell:

```powershell
$env:S4STUDIO_DLL = 'G:\funya\Sad\s4s\S4Studio.dll'
dotnet run --project .\package_builder\PackageBuilder.csproj -- smoke
dotnet run --project .\package_builder\PackageBuilder.csproj -- list .\some.package
dotnet run --project .\package_builder\PackageBuilder.csproj -- extract .\some.package 0x6017E896 0 7 .\buff.xml
dotnet run --project .\package_builder\PackageBuilder.csproj -- create .\build\empty.package
dotnet run --project .\package_builder\PackageBuilder.csproj -- add-xml .\build\empty.package 0x6017E896 0 7 .\buff.xml .\build\updated.package
dotnet run --project .\package_builder\PackageBuilder.csproj -- remove .\build\updated.package 0x6017E896 0 7 .\build\without-buff.package
dotnet run --project .\package_builder\PackageBuilder.csproj -- hash32 'fixture_buff'
dotnet run --project .\package_builder\PackageBuilder.csproj -- hash64 'fixture_buff'
dotnet run --project .\package_builder\PackageBuilder.csproj -- scan-id 'G:\The Sims 4' 0x545AC67A 15419253428443349923
dotnet run --project .\package_builder\PackageBuilder.csproj -- build .\package_builder\examples\synthetic-manifest.json
dotnet run --project .\package_builder\PackageBuilder.csproj -- build .\package_builder\examples\merumeru-buff.manifest.json
dotnet run --project .\package_builder\PackageBuilder.csproj -- simdata-info .\dist\MerumeruBuff.Experimental.package 0x0017E8F6 0xD5FC314C681703A3
dotnet run --project .\package_builder\PackageBuilder.csproj -- stbl-info .\dist\MerumeruBuff.Experimental.package 0 0x0C00000000000002
```

TGI integers accept decimal or `0x` hex strings. Add/remove/build always write a new output path and refuse to overwrite it. `add-xml` replaces only an exact matching TGI in its in-memory input copy before writing the requested output. The package writer may first emit `OUT.pbtmp`; the CLI promotes that to `OUT` only after checking that `OUT` does not already exist.

## JSON manifest

Top-level `output` is the destination path (resolved from the current working directory). `resources` accepts `kind: xml` with `type`, `group`, `instance`, and inline `xml` or a manifest-relative `file`, and `kind: stbl` with `group`, `instance`, `locale`, and `{key,value}` entries. See `examples/synthetic-manifest.json`. The example resources are synthetic fixtures, not a game-ready Buff. STBL locale instance handling is delegated to S4Studio.

`kind: simdata` accepts XML with a `Buff` instance and `Buff` schema, then lets S4Studio build the encoded `ActualData`. `simdata-info PKG GROUP INSTANCE` prints reopened XML/schema and packed-byte summary. `stbl-info PKG GROUP INSTANCE` prints reopened locale and string values. S4Studio encodes the Japanese locale in the high byte of the STBL instance, so inspect the final key printed by `list` (the sample JPN key is `0x0C00000000000002`). The sample `merumeru-buff.manifest.json` assembles the experimental deliverable; its XML and SimData schemas are authored for this workspace, while `Mood_Happy` ID 14640 was observed in a separate installed-game baseline. It has no icon because the supplied baseline icon was not found in installed packages. Game loading and Buff/SimData ID linkage remain unverified. STBL locale instance handling is delegated to S4Studio.

## Validation record

- `dotnet build package_builder\PackageBuilder.csproj --no-restore`: passed (SDK 10.0.400; warnings: .NET 6 is out of support; one inherited invalid Visual C++ LIB path warning).
- `dotnet run ... -- smoke`: `SMOKE_OK`; generated a Buff XML resource to a temporary synthetic package, reopened it, and matched `0x6017E896:0x00000000:0x0000000000000001`.
- CLI create → add XML → list → extract: passed on disposable synthetic package; extracted XML exactly matched the input fixture.
- JSON manifest XML + JPN STBL → reopen/list: passed, 2 resources.
- Installed package index scan: 716 packages, target SimData and Buff type+instance hits 0; package parse errors 0.
- Baseline inspect: `SimulationPreload.package` SimData `0x545AC67A:0x0017E8F6:0x0000000000040A4C` identifies `buff_SimPreference_Likes_Activities_Programming`; S4Studio returned its 12-column Buff schema and `mood_type=14640`.
- Experimental custom Buff build: produced `dist\MerumeruBuff.Experimental.package`; independent CLI reopen listed exactly four resources, re-read the SimData row (`buff_name=0x4D45524D`, `buff_description=0x42554646`, mood 14640, weight 0), and re-read JPN/ENG STBL strings. `ActualData` was generated as a 668-byte byte array.
- No EA/Mods/save files were changed. No real-game execution was performed.

## R2 follow-up

`MerumeruBuff.Experimental.r2.package` replaces the earlier candidate for review; the original `MerumeruBuff.Experimental.package` remains preserved. R2 uses the runtime-proven icon reference and stable localization identities, corrects the tuning module/name/instance, and has a Buff-specific cross-resource consistency gate. See [MERUMERU_BUFF_R2_VERIFICATION.md](MERUMERU_BUFF_R2_VERIFICATION.md) for its separate-process reopen evidence and the updated collision-scan scope. The icon's exact TGI was absent from the current installed package-index scan, while the icon itself had already rendered in a live notification experiment. Game parser acceptance and native moodlet rendering remain unverified.
