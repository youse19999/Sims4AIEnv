# Tuning Patch Library working rules

- Keep host, schema, fixtures, tests, and documentation in this independent directory; keep user-authored game Python under `src/` only.
- Never execute game-derived/decompiled code, access or modify user saves, start/stop the game, or change Mods/profile/EA files as part of ordinary development.
- Preserve `dist/TuningPatchLibrary-phase8-r4.ts4script` byte-for-byte while it is the current live-verified candidate. Do not rebuild it as part of host-only changes.
- Synthetic fixtures must use invented values and make no assertion of live Sims behavior.
- The game API is opt-in, authenticated, loopback-only, one-session IPC. Keep the structured API narrow and preserve the nested `{action:"api", payload:{op:..., ...}}` protocol.
- Install/uninstall are explicit only. Report success only when the API result status matches the requested operation; preserve failure and partial-restore results in JSON and the host journal.
- The optional interactive Python REPL runs with game-process privileges and is not an OS sandbox.
