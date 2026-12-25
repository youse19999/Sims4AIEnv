# Phase 8 / 9 実機統合試験 2026-12-25 JST

- Phase 8 r4 hash 3F98F208904F5120DCE4419ABFC305BF82AA7ACCAFDA438F150FA84D61BEF313, 11 pyc magic 420d0d0a. Phase 5 and Phase D archives preserved. Root independently reran library 33/33 + IPC 5/5 (total 38/38). Phase8 installed in Mods alongside unchanged Overlay v11; only the project's own previous test archive replaced after game exit. OverlayTest selected explicitly by name at 18:22, game Live Mode paused, no save changes manually written.
- Host CLI validate/register/list/show/journal with workspace-local store decompile/outputs/tuning-patch-runtime-20261225/phase8-store-verification and validated actual approved patch document phase8-live-approved-patch.json. Stored document exactly matched source. Stored definition did not itself install patch.
- Native external IpcServer default lower-case hex token successfully authenticated on 127.0.0.1:47632 without workaround. No token values recorded here.
- host-1 public send_api('inspect_tuning',p) returned ValueError 'payload must be an object'. Host code flattened payload and op, game code expects request.payload dict with op inside. Corrected envelope using existing IpcServer._send_request for root test (no game code edits): {'action':'api','payload':{'op':..., ...}}.
- host-2 correctly nested inspect_tuning: value integer 1.
- host-3 install without game_version correctly rejected document compatibility (game version mismatch). host-4 independent inspect still 1. Actual observed game version 1.130.87.1020 was then passed in payload.
- host-5 install through actual game structured API with stored validated document and observed game_version: status installed + patch ID and content hash. host journal recorded installed.
- host-6 independent inspect returned integer 2. host-7 list returned exactly the installed patch and target identity.
- host-8 uninstall same document and game_version returned status uninstalled, host journal recorded uninstalled.
- host-9 independent inspect returned integer 1; host-10 list returned empty. Same approved exact target Buff 32943 Buff_Near_MyChild.ui_sort_order; no other attributes changed, no game saves written. Actual state of UI icons or other objects not tested.
- No game restart between these requests. Actual structured game-side path is proven with corrected envelope. Public host send_api still needs wire-format fix and public CLI game-version option; do not claim that interface works until verified. Add contract test that invokes actual GameClient/dispatcher from host send_api, not just a mocked sender. For failure/partial results CLI should not report success merely because transport 'ok' is true.

Latest proof supersedes older offline-only details. Final distribution should preserve exact verified r4 game binary if no game-side change is necessary. Any additional code changes must be separately verified.
