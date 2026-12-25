# Merumeru Buff R4 — Mood Weight 2

- Artifact: `dist/MerumeruBuff.MoodWeight2.r4.package`
- SHA-256: `CE73CA958CCFD4A165A3CEC8B7307E045BAAD340EB7E443C9BFD9D1EB86F1D9E`
- Buff instance: `15419253428443349923` (`0xD5FC314C681703A3`)
- Tuning XML and SimData both contain `mood_weight=2`; the rest of the Buff fields and both locale STBL entries match R3.
- Package Builder readback: 4 resources (Buff XML, SimData, ENG_US STBL, JPN_JP STBL); extracted Buff XML and SimData confirmed weight 2; both STBL readbacks returned the expected name and description.
- R3 was preserved: `dist/MerumeruBuff.Experimental.r3.package` SHA-256 remains `BE12D199ECF0F987086323EFFC37C26AD5AFC83658D3718452C11814A9BACAC3`.
- `package_builder/Program.cs` now accepts nonnegative integer mood weights and checks that tuning XML and SimData agree. Existing weight-0 bundles remain valid.

R3 and R4 use the same resource TGI. Keep only one of them in Mods at a time. This task did not install R4 or launch the game; in-game behavior at weight 2 remains unverified.

## Actual R4 game test (2026-12-26 06:22 JST)

The user restarted Sims 4 and requested IPC attachment of the Buff. Verified the installed sole Merumeru Buff package was R4 with SHA256 `CE73CA958CCFD4A165A3CEC8B7307E045BAAD340EB7E443C9BFD9D1EB86F1D9E`. The active test Sim ID 353840093550149646 was paused and had 14 buffs, mood Fine. The package-loaded blueprint `15419253428443349923` reported weight 2, Mood_Happy, visible true, no commodity. Applied via `bc.add_buff(T, update_mood=True, apply_buff_loot=False, remove_on_zone_unload=True)`. Handle 15; actual `has_buff=True`, weight 2, mood Fine -> Happy; the count became 16 because mood reconciliation also added an internal Buff; all pre-existing entries retained identity. Independent reread confirmed weight 2 and the original localization hashes. Native HUD visibly displayed the green programming icon and `幸せ`. Game remained paused with the Buff attached, no save was made, both IPC ends stopped and port 47632 had no listener. No Mods or EA files were changed during this test.
