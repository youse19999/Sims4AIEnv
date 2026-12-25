# Overlay development roadmap

Status separates implementation, owned fixture checks, and in-game confirmation.

| Phase | Offline implementation | Fixture / external evidence | In-game confirmation |
|---|---|---|---|
| 0 | Prior socket/WebView/Win32 observations recorded | `decompile/outputs/overlay-validation-20261225/OVERLAY_VALIDATION.md` | Not a full overlay E2E |
| 1 | Root package, `sims4_overlay.status`, build/verify CLI | v5 archive and bytecode magic verified | **Confirmed:** module loaded, command registered, status command ran in a disposable new game |
| 2 | Loopback TCP, NDJSON, token handshake, bounded queues and reconnect client | Local client/server fixtures | **Confirmed on 2026-12-25:** authenticated connection, ping/pong, forced server stop, automatic reconnect, second ping/pong, explicit disconnect; see TEST_RESULTS |
| 3 | Read-only active Sim ID/name/mood, six exact need values; 2-second game-thread sampler; explicit no-active-Sim event; bounded local field diagnostics | Synthetic API and lifecycle fixtures | **Confirmed on 2026-12-25:** actual Sim ID/name/mood and all six need values; five changing samples during live gameplay |
| 4 | Frameless external panel, state refresh, disconnected/no-active/stale display | DOM diagnostic and mock-DOM fixture | **Software path confirmed:** external WebView diagnostic records `sim_rendered` with six needs. Human visual inspection remains unverified |
| 5 | Main-thread alarm polling, clock-speed pause detection, reconnect/zone/household/active-Sim generation invalidation; teardown empty event; post-load alarm rearm; heartbeat and 6-second stale expiry | Owned transition, exact API-shape, reconnect, TTL and DOM fixtures | **Confirmed:** v10 pause/resume, world/zone teardown and reload, reconnect and shutdown; v11 separate household, active-Sim switch, pause and shutdown. Stale TTL fixture-only. |
| 6 | Optional transparent game-following HUD; native click-through/input switching; topmost, minimize/restore, move/resize and follow controls | Win32 style fixture; pywebview 6.2.1 APIs inspected | **Not visually verified in game.** Parent-run Computer Use permission expired before panel inspection |
| 7 | v11 candidate adds opt-in `set_hunger` only, loopback-authenticated; game-side explicit arm binds immutable active Sim/zone/generation; bounded 16-request queue, five-second expiry, persistent 1024-ID dedupe, live statistic range check, game-thread-only setter, ACK/error correlation; blank value UI checkbox disabled by default | 30 fixture tests cover valid fake setter, localhost request/ACK, stale/wrong target, expiry, duplicate IDs, invalid/unknown data, range and missing stat; no actual game mutation | **Partially confirmed:** v11 installed and loaded in the dedicated test save; new disarm command executed. Actual mutation and live ACK remain pending separate express approval. |
| 8 | Existing separate external process retained; v11 setup, config, safe operation, rollback and diagnostics instructions added | CLI/fixture evidence plus `PHASE7_8_V11_HANDOFF.md` | **Confirmed for read-only:** v11 install, authentication, diagnostic output and pair shutdown. Live mutation ACK remains Phase 7 pending. |
| 9 | Offline verification and handoff notes updated | v11: 30/30 fixture tests pass on independent rerun; separate v11 archive inspected | Full release E2E remains open for Phase 4 visual, Phase 6 HUD, and live Phase 7 operation/ACK. |

The v5, v6, v7, v8, v9, v10 and v10-r1 artifacts remain unchanged. The new separate artifact is `dist/Sims4Overlay-phase7-8-v11.ts4script`; details are in [`PHASE7_8_V11_HANDOFF.md`](PHASE7_8_V11_HANDOFF.md).

Historical test results are in [`TEST_RESULTS.md`](TEST_RESULTS.md). Latest root-observed runtime evidence and limitations are in [`V11_RUNTIME_VALIDATION_20261225.md`](V11_RUNTIME_VALIDATION_20261225.md).
