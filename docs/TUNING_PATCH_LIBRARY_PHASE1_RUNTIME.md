# Phase 1 実機確認（2026-12-25 JST）

- User explicitly authorized game startup at 21:55 ("いや、起動して").
- Independent archive TuningPatchLibrary-phase1-r2.ts4script SHA256 A0658688AD604CC1BBCDFF55665F4C1351B7109EE325DA87EBAC86C4B4DC3F93 installed alongside existing unchanged Overlay v11. No other mod altered.
- Sims 4 version 1.130.87.1020 DX11. OverlayTest selected by name (18:22 timestamp), entered paused Live Mode.
- After Ctrl+Shift+C, tuning_patch_library.probe executed and displayed actual game output (22:00–01 JST). No mutation available in this archive. No user save was manually overwritten.
- Interaction: visible samples ID 136573, 215189, 193752; type HashedTunedInstanceMetaclass, shape=class, lookup=same for each. Count not visible.
- Statistic: count=1894, samples ID 76275, 186462, 33411; shape=class, lookup=same for each.
- Buff: count=8595; TuningBlueprint ID 32943, name Buff_Near_MyChild, shape=blueprint, lookup=same. Additional sample partially visible.
- Console output is clipped; Trait/Snippet and total sample count not visible. Do not claim all five managers fully verified. Requested compact counts and one-type read-only probe in Phase 2–3 candidate.
- In-game module import, console registration, direct runtime manager lookup, class vs Blueprint distinction confirmed for visible samples. Field-value reads, any mutation, and other categories remain unverified.
- Game left paused with read-only console output visible to user. No external App/overlay launch, no browser UI, no state writes.
