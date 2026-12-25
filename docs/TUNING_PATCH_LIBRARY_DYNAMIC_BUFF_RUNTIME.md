# Dynamic Buff runtime experiments (2026-12-25 JST)

## Actual result

Game build 1.130.87.1020, test save OverlayTest, same paused game process and existing Phase8-r4 script archive. Local authenticated IPC only. No game save, production MOD or EA asset written.

The first experiment generated a metaclass Buff using `Buff.generate_tuned_type(name)`, registered a collision-free resource key through the BUFF InstanceManager, verified identity by key, name and numeric ID, and removed only that new key in `finally`. The registry changed 8595 -> 8596 -> 8595; all original instances retained their identity, template set unchanged. A separate read confirmed absence.

The second experiment discovered that the actual live Buff manager is an instanced-class tuning manager, and ordinary loaded Buff objects are tuning blueprints. `Buff.generate_tuned_type_instanced_class(name)` created the appropriate blueprint rather than an ordinary tunable class. Read-only inspection verified the new blueprint had no commodity, temporary commodity, mood, replacement, exclusive index, loot, topics, static commodities, appearance modifier, broadcaster or auto situation. Set only the new blueprint's `visible=False`. Register with the same unique resource key. `bc.add_buff(T, update_mood=False, apply_buff_loot=False, remove_on_zone_unload=True)` returned handle 14. The existing active Sim had 14 buffs before, 15 afterward; all pre-existing active Buff entries and all 8595 previously registered tuning entries retained object identity. Another IPC request independently found registry count 8596, active count 15, `has_buff(T)=True`, `get_buff_by_type(T)` returned the new Buff with handle 14. New test Buff has no visible UI icon and no purposefully configured effect.

- Tuning name: `z_merumeru_ipc_probe_buff_20261225`
- Tuning resource ID: `15419253428443349923` (0xD5FC314C681703A3)
- Test Sim ID: `353840093550149646`
- Added handle: `14`
- Following user's explicit request to add the Buff to ActiveSim, this runtime registration and Buff were intentionally left active. Do not save the game with it; no persistence or UI effects have been verified.
- External IPC quit, game IPC stop displayed confirmation, game stayed paused. No additional game action is required now.

## Removal procedure (only if requested)

After a fresh authenticated IPC session, verify the current test Sim is still the exact original target and the resource manager key resolves to the expected runtime blueprint. Remove only this new Buff, verify `has_buff` is false, then remove only its new key. If the user has changed Sims, do not remove from the wrong Sim; locate the recorded test Sim by ID and verify identity before any mutation. The original 8595 tuning entries must remain unchanged. This cleanup procedure is based on the observed APIs, and has not yet been executed for the active attached Buff.

## Display metadata and client rendering experiment (2026-12-25 JST)

The user requested a name, icon and other presentation details. In the same paused test game, read-only checks verified the original dynamic ID and active Sim. The runtime disassembly of `BuffComponent.send_buff_update_msg` showed both `visible=True` and nonempty `motive_panel_overlays` jump to the send path (the static decompilation inverted the condition). The dynamic blueprint alone was removed/reapplied with `visible=True`, `buff_name` callable supplying `LocalizationHelperTuning.get_raw_text` (`めるめるのテストバフ`), `buff_description` and `default_buff_reason` providing raw localized text (`IPCから動的に作成されたバフ`), `icon` read from existing `buff_SimPreference_Likes_Activities_Programming` (264780, key `83a3738c13bf28fb`, type `2f7d0004`), mood type Happy with `mood_weight=0`, and `show_timeout=False`. Reapplied successfully with handle 15; active count stayed 15 and all other Buff instances unchanged. Actual Sim mood remained Fine.

Independent game probe: actual `BuffUpdate` descriptor contains buff_id, sim_id, reason, timeout, is_mood_buff, buff_progress, commodity_guid, rate_multiplier, mood_type_override, transition_into_buff_id, motive_overlays, update_type, display_type, pack_specific_description. No name or icon field. The new Buff name, description and icon were retrievable internally. The standard moodlet HUD did not visibly show the new item in the paused test at that point. This suggests the client needs separate tuning/resource metadata; not proven beyond the observed message and HUD. Do not claim native moodlet rendering success.

As a display proof, a `UiDialogNotification` using the dynamic Buff's actual configured `buff_name()`, `buff_description` and icon resource rendered Japanese title and description plus programming icon in the upper-right of the real game (visually observed). This is a notification, not a native moodlet.

The configured Buff is intentionally still attached, handle 15, ID unchanged. Both IPC ends were stopped, host port 47632 no listener. No save. The game is paused. Remove using the original ID and Sim identity if requested; do not save runtime-only tuning.
