# Merumeru Buff R2 package verification

Generated `dist\MerumeruBuff.Experimental.r2.package` from the Package Builder manifest. The prior experimental package was left untouched. No Mods directory, game process, save, or EA asset was changed.

## What is in the package

- Buff tuning: `0x6017E896:0x00000000:0xD5FC314C681703A3` (instance decimal `15419253428443349923`), with `c="Buff"`, `i="buff"`, `m="buffs.buff"`, the matching tuning name, and explicit `visible=True`.
- SimData: `0x545AC67A:0x0017E8F6:0xD5FC314C681703A3`; its Buff row has that same name, `buff_name=0x0595B5A9`, `buff_description=0x4209FD00`, icon key `2F7D0004-00000000-83A3738C13BF28FB`, mood type `14640` (Mood_Happy), weight `0`, and both timeout keys zero. No additional commodity/effect fields are authored.
- STBL: `0x220557DA:0x00000000:0x00E73E1810ED5B8F` (ENG_US) and `0x220557DA:0x00000000:0x0CE73E1810ED5B8F` (JPN_JP). Both use low-56-bit instance `0xE73E1810ED5B8F` and contain the same two localization keys. FNV64 of `merumeru.buff.stbl.20261225` verified as `0x6DE73E1810ED5B8F`.

## Evidence and limits

The tuning name, ID, Happy mood, zero weight, no-timeout configuration, and icon key are grounded in the existing runtime probe record in `TUNING_PATCH_LIBRARY_DYNAMIC_BUFF_RUNTIME.md`. The icon has a prior live-game display proof in a notification. Its exact TGI was not found in a read-only scan of the current installed package indexes; absence from those indexes does not outweigh the runtime evidence.

The CLI reopened the new package in a separate process and listed exactly four resources. It extracted the Buff XML and SimData payload, reported the expected Buff row and a 684-byte `ActualData` buffer, and reopened both STBLs with their locale and localized values. The build-time Buff consistency gate checks XML TGI/name linkage, SimData values, stable localization keys, locale-byte encoding, and both locale tables. Generic synthetic manifests keep their prior build path.

The generic synthetic manifest also built and reopened with three entries after the gate change. A second attempt to rebuild R2 was refused because the no-overwrite guard found the already generated R2 destination; the existing artifact was then independently reopened again.

Read-only collision checks covered 716 installed game `.package` indexes and 11 package indexes in `%USERPROFILE%\Documents\Electronic Arts\The Sims 4\Mods`; no entries matched the target Buff, SimData, or STBL TGIs. A separate scan found no package entry for the referenced icon TGI. No scan parse errors were reported.

These checks establish DBPF structure and the builder's serialization round trip. They do not prove the game's parser accepts this authored tuning or that the native moodlet UI displays it. No game install or in-game validation was performed.

## Build and inspect

```powershell
$env:S4STUDIO_DLL = 'G:\funya\Sad\s4s\S4Studio.dll'
dotnet build .\package_builder\PackageBuilder.csproj --no-restore
dotnet .\package_builder\bin\Debug\net6.0-windows\PackageBuilder.dll build .\package_builder\examples\merumeru-buff.manifest.json
dotnet .\package_builder\bin\Debug\net6.0-windows\PackageBuilder.dll list .\dist\MerumeruBuff.Experimental.r2.package
```

After a separate game-parse/integration review approves this artifact, a manual install command is:

```powershell
Copy-Item -LiteralPath 'G:\funya\Sad\Sims4AIEnv\dist\MerumeruBuff.Experimental.r2.package' -Destination (Join-Path $env:USERPROFILE 'Documents\Electronic Arts\The Sims 4\Mods\MerumeruBuff.Experimental.r2.package')
```

The install command is documentation only; it was not run.
