# Merumeru Buff R3 verification

R3 corrects the Buff tuning XML itself. R2 remains in `dist/MerumeruBuff.Experimental.r2.package` (SHA256 `F83E3065B4EB581533FC0E632B524588550F404F2A32D034C2E3C0D97CD0DBD2`). R3 is built separately from `package_builder/examples/merumeru-buff.r3.manifest.json`.

## Tuning and consistency gate

The authored tuning now explicitly includes `buff_name=0x0595B5A9`, `buff_description=0x4209FD00`, `default_buff_reason=0x4209FD00`, icon `2f7d0004:00000000:83a3738c13bf28fb`, `mood_type=14640` (Mood_Happy), `mood_weight=0`, `visible=True`, and `show_timeout=False`. It has no commodity or effect fields. The TGI remains Buff `0x6017E896:0x00000000:0xD5FC314C681703A3` and `s` matches that instance.

The XML style was cross-checked against an existing Buff tuning extracted read-only from `%USERPROFILE%\Documents\Electronic Arts\The Sims 4\Mods\mccc\mc_cmd_center.package`: it uses the same `I c="Buff" i="buff" m="buffs.buff"` root, `T n="buff_name"`, `T n="buff_description"`, `T n="icon"`, `T n="show_timeout"`, and `T n="visible"` shape. The actual extracted reference had icon `2f7d0004:00000000:30f0846c783606f9`; the R3 retains the live-probed icon TGI from R2 evidence.

The build gate requires the XML root tuning instance to match the resource instance, requires the exact tuning name to match SimData, and checks localization keys, icon, mood type, weight, visible, and timeout in the XML. It then checks that name/description/icon/mood/weight and timeout fields in SimData match the tuning values and the stable expected keys. Generic manifests without a Buff tuning continue through the original generic path.

## Reopen results

The new R3 package contains exactly four resources: Buff XML `0x6017E896:0x00000000:0xD5FC314C681703A3`, SimData `0x545AC67A:0x0017E8F6:0xD5FC314C681703A3`, and ENG_US/JPN_JP STBLs `0x220557DA:0x00000000:0x00E73E1810ED5B8F` and `0x220557DA:0x00000000:0x0CE73E1810ED5B8F`. The Buff XML was extracted from the built package and contains every field listed above. SimData reopened as a 684-byte `ActualData` payload and preserves `buff_name=0x0595B5A9`, `buff_description=0x4209FD00`, icon `2F7D0004-00000000-83A3738C13BF28FB`, mood `14640`, weight `0`, and zero timeout keys. Both STBL locales reopened with the two expected localization values.

The generic synthetic manifest also built and reopened successfully with its three resources after the gate change. No game was launched, Mods or EA installation files were changed, and no save was accessed or edited. The build and package round trip establish serialization and internal consistency, not game-side acceptance or native moodlet rendering.
