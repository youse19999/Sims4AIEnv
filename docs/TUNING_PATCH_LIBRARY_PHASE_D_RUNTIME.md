# Phase D 実機IPC検証 (2026-12-25 JST)

## 確認済み結果
- ユーザーは22:04に外部PythonコードをTCPで送信し、実ゲームで実行結果・例外・標準出力を取得する方式を明示希望。専用OverlayTestを選択。既存Overlayのv11と他MODは変更なし。
- TuningPatchLibrary-phase-d-ipc-r2.ts4script SHA256 c9f6e33a34d82e12304b85c3f897bd0320fb46ec1615c053fc6c2084ae2b8626。前版r2 Phase1はdistとローカルバックアップに保持。7pyc magic 420d0d0a、独立再試験20/20。
- 外部CLI TCP 127.0.0.1:47632だけにlisten。最初のURL-safe token接続はTCPまでは到達するが認証・確立できずゲームIPC停止。原因はまだ断定不可。外部CLIの既存IpcServer APIに新しい暗号学的ランダムな小文字16進トークンを渡して再試行すると、同じゲームを再起動せずconnected。トークン実値は記録しない。
- host-1: 42と文字列fixtureのtuple、stdout tpl_ipc_stdout_ok、stderr tpl_ipc_stderr_ok の全てを返却。
- host-2: ValueError（意図的なfixture例外）、messageとtracebackを同じ接続に返却。ゲームは応答継続。
- host-3: 実際のInstanceManagerレジストリ件数 Interaction 15320、Statistic 1892、Buff 8595、Trait 1123、Snippet 4792（5カテゴリ計31722件）。前回のStatistic件数1894との差は別セッションでの計測であり、理由は未確認。
- host-4: Buff 32943 Buff_Near_MyChild、TuningBlueprint、get_tunables 64項目、visible=False、mood_weight=0、ui_sort_order=1、show_timeout=False。
- host-5: Statistic 76275 statistic_AwayActions_HasSkillObjects_ChildSocial、HashedTunedInstanceMetaclass、get_tunables 12項目、min_value_tuning=0、max_value_tuning=1000。
- host-6/7: Buffのmood_typeと_operating_commodityはTunableReference。32943のmood_typeはNone。
- host-8: 先頭30件の限定照合から、実際のBuff→Mood参照を取得。例：Buff 126084 buff_ClubPerks_SetVibe_Sad_1→Mood_Sad (guid64 14643)、他2サンプルでも参照先取得成功。
- 全リクエストは短いローカル読み取りまたは合成算術・出力・例外検証。実Tuning値の変更は未実施。ゲームの一時停止中にも実行結果が返ることを実証した。名前付きセーブを上書きしていない。

## 次の実装
- CLI標準token生成を小文字hexへ安定化。認証拒否や切断の診断を明瞭化し、1セッション単一接続が終了したら新しいtokenで明示再開する設計を再確認。
- Phase 1読み取り・型識別の実機検証を完了。動的値変更/復元はユーザーが指定した専用セーブ・変更内容に限り別途実験をする。今回の実機コード実行通信成功と、Phase 4の適用・復元実証は区別。

## ユーザー承認済みの動的書き込み・復元 (22:23–24 JST)

ユーザー承認「いいよ」（2026-12-25 22:23:31 JST）を得て、専用テストセーブの一時停止を確認した上で、Buff 32943 (Buff_Near_MyChild) の ui_sort_order が int かつ値1であることを事前条件とし、同一ゲームスレッド上で 1→2→1 を試験した。try/finally で元値を復元し、各段階で InstanceManager.get から読み直した。host-9 は (Buff_Near_MyChild, 1, 2, 1, true)、続く別TCPリクエスト host-10 も値1を返した。したがってこの特定のBlueprint属性をランタイムで変更・復元できることを確認した。実際のBuffアイコン表示順の変化、他の属性・型、既存個体への効果、ゲーム保存への永続性は証明していない。保存操作は行っていない。:quitで外部IPCを停止し、47632 listenerと接続が消失し、ゲームは応答中であることを確認。ゲームを再起動せずに10リクエストを処理した。
