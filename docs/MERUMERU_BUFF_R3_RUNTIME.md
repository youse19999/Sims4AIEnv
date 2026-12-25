# Merumeru Buff R3: actual game test (2026-12-26 JST)

## Verified artifact

`dist/MerumeruBuff.Experimental.r3.package` SHA256 `BE12D199ECF0F987086323EFFC37C26AD5AFC83658D3718452C11814A9BACAC3`; four DBPF entries, matching source XML and SimData, and English/Japanese STBLs. Independent root CLI `list` and `extract` confirmed the XML resource contains all eight fields and the TGI matches `s=15419253428443349923`. See R3 verification document for offline evidence and ID checks.

## Game result

The previously paused test save was exited WITHOUT saving. Only the R3 test package was copied to `%USERPROFILE%\Documents\Electronic Arts\The Sims 4\Mods\MerumeruBuff.Experimental.r3.package`; its SHA256 matched source. The existing Phase8-r4 Tuning Patch Library and other Mods were not replaced. The game was restarted using EA Desktop. Startup MOD list showed `MerumeruBuff.Experimental.r3`; game version `1.130.87.1020 DX11`. Explicitly selected existing `OverlayTest` save (2026-12-25 18:22), Aiba household, paused in Live mode.

Authenticated local IPC read-only probe (no manual dynamic class generation or registration) returned:

- `m.get(15419253428443349923)` exists and name `z_merumeru_ipc_probe_buff_20261225`.
- manager count 8596 (prior baseline 8595); target visible True, Mood_Happy, mood_weight 0, no timeout, commodity None, same icon as source `2F7D0004-00000000-83A3738C13BF28FB`.
- server-side localized hashes title 93697449 (`0x0595B5A9`) and description 1107950848 (`0x4209FD00`).
- Active Sim ID 353840093550149646, pre-existing buff count 14, target absent.

Applied the existing package-loaded blueprint via `bc.add_buff(T, update_mood=False, apply_buff_loot=False, remove_on_zone_unload=True)` with no new dynamic registration. Handle 14, 14 -> 15 buffs, all pre-existing Buff entries retained identity, existing mood remained Fine. Independent subsequent read `has_buff=True`, package-loaded ID still identical, icon/visible/hash verified.

**Native moodlet HUD UI proof (not notification):** clicking the left-bottom green moodlet display expanded a visible programming icon on a green tile. Tooltip showed `幸せ`, `めるめるのテストバフ`, and `IPCから動的に作成されたバフ` (as reason and description). Verified by direct game screenshot at 1920x1032. This empirically establishes that the authored Buff XML, SimData and STBL load and synchronize with the client. Previously dynamic-only Python creation succeeded server-side but did not render a native moodlet.

The game window was returned to original size, remained paused with the new Buff visibly attached. The exact verified R3 package remains in Mods for the user's inspection. No save was made; no existing personal save or other Mods altered. Game console `ipc_stop` confirmed `IPC stopped (manual)`; external CLI quit and port 47632 had no listener. To remove the test package later, close the game without saving and remove only the R3 test file after verifying SHA; do not delete original files or unrelated cache/save data.

## Boundaries

Only this Buff schema, one game build, one existing icon reference, and the Japanese in-game localized display were tested. English STBL was read back offline. Generic arbitrary SimData schemas, custom image encoding and persistent save behavior were not proven. Existing game resources and S4Studio DLLs are not bundled. Phase 8 passed for the requested Buff use case.
