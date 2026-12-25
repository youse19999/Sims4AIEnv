# Sims4 Overlay v10-r1 / v11 実機検証報告 (2026-12-25 JST)

## 結果

- Phase 0–3、5の主要動作、および8のローカル配布・起動手順を確認した。全10フェーズ中6段階の確認が完了 (60%)。Phase 4/6/7/9は実機検証が一部未完了。
- v11実装は GPT-6 Luna (medium、ホスト側の厳密指定で確認) のCodex作業で作成。ルート上の独立再試験は30/30通過。CPython 3.7.5の9個のpycとmagic 420d0d0aを照合。
- v11 SHA256: 72C5C5948BDF18DC540719F02BD9ED8956A1CE91584607EFEF5468330BA066F7
- v10-r1旧版 SHA256: 005587E23638BCF09EAB930BF9EADC039B2AF465F483DEA56BBAF2BB892835AF
- v11を既存のテストMODだけ置換した。v10-r1はdistとローカルのバックアップに保持。他のMODやEAゲームファイルに変更なし。ユーザー許可のOverlayTestのみロード。名前付きセーブへの上書きはしていない。ゲーム自身のオートセーブはワールド遷移時に更新され得る。

## v10-r1 実機ログ

| JST | 証拠・結果 |
|---|---|
| 19:51:13–15 | 認証接続、zoneフック、2秒周期の初回スナップショット、6欲求値、DOM反映。 |
| 19:51:37–49 | 一時停止解除 → 衛生 80.43から99.95、mood ID 14637から14646、再停止。 |
| 19:54:05–06 | ワールド管理遷移、no_active_sim / zone_teardown、DOM connected_empty。 |
| 19:54:41 | 同一世帯復帰、alarm再登録、generation=8、DOM再描画。 |
| 19:54:56–19:55:10 | 外部アプリ再起動、接続断、再認証、generation=10、DOM再描画。 |
| 19:56:28–30 | 保存せずゲーム終了、zone teardown、tracking_stopped、disconnect_requested、DOM disconnected。 |

## v11 実機ログ

| JST | 証拠・結果 |
|---|---|
| 20:05:52–54 | 自作fixtureの独立再実行30/30、9個のpyc検証。これらは実機ログと区別。 |
| 20:06:58 | インストール済みアーカイブハッシュ照合後、ゲームでモジュールロードとコマンド登録。診断文字列は旧版のv10のままなので、v11固有コマンド実行で版を確認した。 |
| 20:08:34–36 | 接続・認証・alarm登録・generation=3。初回のヨシキ アイバの6欲求値取得・DOM反映。以降2秒周期の受信。 |
| 20:08:40 | v11固有の disarm_test_control がゲーム内で実行され、Opt-in test control disarmed. を表示。実操作は有効化していない。 |
| 20:09:08–09 | ワールド管理のみ選択し、no_active_sim / zone_teardown、DOM connected_empty。 |
| 20:09:54 | 同じOverlayTest内でBFF世帯へ変更。別zone/household、generation=6、トラヴィス スコットの6欲求値とDOM反映、alarm再登録。 |
| 20:10:02 | 一時停止、generation=7。 |
| 20:10:16–17 | 同一世帯内でリバティ リーへ選択変更、generation=8、別Sim ID・6欲求値・DOM反映。 |
| 20:10:42–45 | 保存せずゲーム終了、no_active_sim、tracking_stopped、disconnect_requested、DOM disconnected。ゲームプロセス終了を確認し、テスト外部パネルだけを停止。 |

ログ（ローカルのみ）：ユーザープロファイルの sims4_overlay_phase2_4.log と sims4_overlay_render.log、decompile/outputs/overlay-validation-20261225/v10-normal-panel.stdout.log、v10-reconnect-panel.stdout.log、v11-readonly-panel.stdout.log。ログにはテストfixture出力も追記されるため、実際の上記時間帯と区別する。トークン値は記録していない。

## 残作業・制限

- Phase 4: 通信→WebView→DOMの実データ反映は確認済み。独立した外部パネル画面の目視と操作はComputer Useの承認待ち。
- Phase 5: pause/resume、zone/no-Sim、別世帯、同一世帯内のシム切り替え、再接続、終了を実機確認。6秒stale expiryは自作fixtureでのみ検証済み。
- Phase 6: HUDの透過・クリック透過・位置追従・フォーカス/minimize/resizeを実機目視検証する必要がある。
- Phase 7: opt-in set_hunger とACK相関、拒否・安全性は実装・fixture確認済み。v11固有の無効化コマンドは実機確認。実ゲームの値変更は別途承認待ちで、未実施。
- Phase 8: v11のアーカイブ、設定、起動・停止、診断、rollback手順と実機での読み取り専用動作を確認。別途インストーラの配布は行っていない。
- Phase 9: 上記の未確認箇所が解消したら統合E2Eを行う。現時点では完成品の全機能実機テスト合格とは言えない。
