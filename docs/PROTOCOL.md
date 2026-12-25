# External overlay protocol (v1)

Transport is TCP bound to `127.0.0.1`, UTF-8 NDJSON, one JSON object per line. Frames are limited to 65,536 bytes. The external app accepts one session at a time and authenticates the first message with a session token.

```json
{"v":1,"type":"hello","token":"configured-session-token"}
{"v":1,"type":"welcome"}
{"v":1,"type":"request","id":"fixture-1","action":"ping"}
{"v":1,"type":"response","id":"fixture-1","ok":true,"result":"pong"}
{"v":1,"type":"event","event":"active_sim","zone_id":"zone-id","data":{"sim_id":"123456789","name":"Example Sim","mood":"Unknown"}}
```

`sim_id` and `zone_id` are strings to avoid integer precision loss in JavaScript. `active_sim` is a read-only event shape; its `needs` object contains only best-effort exposed numeric values. Missing active Sim is represented by `data: null`, not a fake example. v7 may add an integer `generation`; the panel rejects a lower generation and clears active state on an explicit empty event or disconnect. Authentication failure closes the session. Unknown requests are ignored. The game-side transport worker only moves bytes and queue entries; game API reads are initiated by a game-thread alarm callback after `sims4_overlay.connect`, or by the `sims4_overlay.snapshot` command. Reconnect uses a bounded delay and the game-thread sampler resends current state when connection returns. Queues and frames are bounded.

Phase 7's current `overlay.ping` allowlist is a validation fixture only. No message invokes a game mutation. The external process reads `S4_OVERLAY_TOKEN` or `--token`. The game mod reads a user-created `%USERPROFILE%\\Documents\\Electronic Arts\\The Sims 4\\sims4_overlay.json` with `token` and optional `port` (default `47631`). Do not save the token in source or logs. The game mod connects only to `127.0.0.1`.
