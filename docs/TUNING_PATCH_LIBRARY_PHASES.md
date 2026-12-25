# Sims 4 AI Tuning Patch Library roadmap

This is an independent library and script archive. It does not use or modify the v11 overlay and has no UI, tuning browser, or WebView. Phases distinguish implementation, owned-fixture evidence, and in-game evidence.

| Phase | Scope | Exit evidence |
|---|---|---|
| 0 | Independent package boundaries, API principles, and staged roadmap | This plan and separate Phase 0 record |
| 1 | Read-only Tuning discovery; type/Blueprint identification; validate what can be safely reflected; bounded Live Mode probe | Static evidence, owned fixture, independent archive, and a manual read-only game probe; no mutation |
| 2 | Patch JSON schema, IDs, type declarations, version and provenance fields | Schema examples and malformed-input fixtures |
| 3 | Type conversion, validation, diffs, and dry-run plans | Conversion and diff fixtures, explicit unknown/unsupported outcomes |
| 4 | Game-thread apply and restore for explicitly supported field types | Apply/restore fixtures and separately authorized in-game tests |
| 5 | Conflict, dependency, duplicate-ID, and load-order detection | Deterministic conflict fixtures and bounded reports |
| 6 | Persistent journal, explicit reapply, and old-version compatibility | Journal migration and replay fixtures; no implicit replay |
| 7 | AI-facing library API and CLI | Documented commands, machine-readable output, exit codes |
| 8 | Optional localhost or command-based integration independent of the existing game connection | Protocol and lifecycle fixtures; no UI |
| 9 | Integrated and failure-path verification | End-to-end owned fixtures plus separately recorded game checks |
| 10 | README/AGENTS updates and distribution | Independent archive manifest, hashes, and operation/rollback instructions |

Current status: Phases 0–8 are implemented and fixture-tested. Phase 6–8 records: `TUNING_PATCH_LIBRARY_PHASE6.md`, `TUNING_PATCH_LIBRARY_PHASE7.md`, and `TUNING_PATCH_LIBRARY_PHASE8.md`. The latest separate package is Phase 8 r4 with manifest; prior Phase 5 files remain intact. Phase 8 and Phase 4/5 API paths have not been exercised in-game; the only live write evidence remains the earlier approved Buff 32943 `ui_sort_order` 1→2→1 experiment in Phase D runtime notes. Phase 9–10 checklist is `TUNING_PATCH_LIBRARY_PHASE9-10.md`.

## Boundaries

- The game is authoritative for loaded Tuning. Static decompile evidence is a lead, not proof of runtime availability or writable semantics.
- Phase 1 is read-only. Later writes must be type-limited, game-thread-only, reversible where evidence supports restoration, and explicitly authorized for in-game trials.
- Never import or execute EA/decompiled code outside the game. Never dump every tuning record or inspect arbitrary properties. Keep sample counts and command output bounded.
- Report `confirmed`, `not found`, and `unknown` separately. Do not turn absent evidence into an unsafe assumption.
- The existing overlay remains independent and untouched.
