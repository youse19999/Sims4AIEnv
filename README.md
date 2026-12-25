# Sims4AIEnv

Windows 用の Sims 4 Python 3.7 スクリプト mod 開発・静的デコンパイル環境です。ゲーム本体を起動せずに `.ts4script` を組み立て、ローカルの `.pyc` または zip アーカイブをテキスト化します。

## 環境

- `.venv37` は既存ワークスペースの CPython 3.7.5 から作成した専用 venv です。依存パッケージの追加はありません。
- Sims 4 の `base.zip`、`core.zip`、`simulation.zip` から `.pyc` magic `420d0d0a` を読み取り確認し、CPython 3.7 と一致しました。
- `tools/unpyc3_all_phase.py` は figment/unpyc3 ([上流リポジトリ](https://github.com/figment/unpyc3/)) に由来する GPL-3.0 のコードです。ユーザーの説明では Andrew の改変版を基点にしていますが、その版との直接照合は未実施です。今回の変更では Sims4AIEnv 用のラッパーと処理調整を加えています。元ファイル内の著作者表示は保持しています。ライセンス本文は [`tools/LICENSE.unpyc3`](tools/LICENSE.unpyc3) に同梱。変更日: 2026-12-25。SHA256 は `15fac2c15f1195b5a843e9b994cc58080816d7a0050b6c1577c4b7066550cc3b` です。
- 実験03の既知の結果は 3066 成功、232 正常空、26 失敗、成功退行0、構造差41です。構造差は意味やゲーム内動作の誤りを直接意味しません。意味論とゲーム内動作は未検証です。

## 開発

ソースは `src/` に置きます。ビルドは CPython 3.7 を使って `.py` をコンパイルし、zip形式の `.ts4script` にまとめます。既定では `.pyc` のパスをソース相対で保ち、ルートエントリとサブパッケージを含めます。既存のローカル `.ts4script` 15個の読み取り比較では14個がルート `.pyc`、1個がルートエントリ＋サブパッケージでした。この比較だけでは全ゲーム版のロード規則は確定しません。

```powershell
Set-Location '<project-folder>'
.\.venv37\Scripts\Activate.ps1
python --version
python .\tools\s4env.py build
```

既定出力は `dist\SampleMod.ts4script` です。既存出力を上書きしません。別名にする場合は `python .\tools\s4env.py build --output .\dist\MyMod.ts4script` を使います。`src\sample_mod.py` はビルド確認用のサンプルで、ゲーム API の実装例ではありません。

ビルド後のZIP配置とPython bytecode magicを確認できます:

```powershell
python .\tools\s4env.py verify .\dist\SampleMod.ts4script
```

`--layout scripts` を指定すると従来の `Scripts/` 配置を選べます。`--exclude` で特定の自作ソースを除外できます。Phase 1のv5は親の実ゲーム試験でロード、コマンド登録、Live Modeでの実行まで確認済みです。Phase 2のv6実ゲーム通信も親が確認済みです。v7のビルドと手動確認手順は [`docs/PHASE3_6_V7_HANDOFF.md`](docs/PHASE3_6_V7_HANDOFF.md)、記録は `docs/TEST_RESULTS.md` にあります。

## 外部オーバーレイ開発

外部アプリは既存Python 3.14.6とpywebview 6.2.1を使います。v10の履歴は [`docs/PHASE3_6_V10_HANDOFF.md`](docs/PHASE3_6_V10_HANDOFF.md)、v11 Phase 7–8 candidateのビルド/テスト/手動手順/rollbackは [`docs/PHASE7_8_V11_HANDOFF.md`](docs/PHASE7_8_V11_HANDOFF.md) にあります。WebView DOM反映診断は `S4_OVERLAY_RENDER_DIAGNOSTICS=1` のときだけ `%USERPROFILE%\sims4_overlay_render.log` に記録します。v9〜v11のWebView software renderログはSim表示を記録しました。最新実機記録は [`docs/V11_RUNTIME_VALIDATION_20261225.md`](docs/V11_RUNTIME_VALIDATION_20261225.md) にあります。外部パネル/HUDの目視確認は別途必要です。

```powershell
$env:S4_OVERLAY_TOKEN = '<same-local-session-token>'
python -m external_app.main
```

`external_app/` は loopback TCP/NDJSONサーバーと枠なしWebViewパネルを用意します。`--hud` で透明・ゲーム追従HUDを選べます。v9で実ゲームの2秒周期更新と6種の欲求値変化を確認しました。v10では clock_speed pause検出、zone teardown時の空イベント、ロード後alarm再登録、2秒heartbeat、6秒stale表示を追加しました。v10/v11の実ゲーム遷移・世帯/Sim変更・再接続・終了は確認済みです。HUDの目視・クリック透過は未確認です。v11は明示許可制の空腹値操作のみを実装し、初期状態は読み取り専用です。実ゲームの値変更は未実施です。オフラインfixtureは次で実行します:

```powershell
.\.venv37\Scripts\python.exe -m unittest discover -s tests -p 'test_overlay*.py' -v
```

## 開発用Python IPC

独立したlocalhost IPCは [`docs/TUNING_PATCH_LIBRARY_PHASE_D_IPC.md`](docs/TUNING_PATCH_LIBRARY_PHASE_D_IPC.md) を参照してください。外部CLIは `python .\\tools\\tuning_patch_ipc.py`、ゲーム側は明示的な `tuning_patch_library.ipc_start <token>` の後だけ `127.0.0.1:47632` に接続します。Phase 5 archiveは `dist\\TuningPatchLibrary-phase5-r1.ts4script`（manifestにSHA256）。IPCはゲームプロセス権限でPython `exec` を実行し、OS sandboxではありません。Phase D IPC通信とBuff 32943 `ui_sort_order` の一度限りの変更/復元は実機確認済みです。Phase 4/5 API自体のゲーム内試験は未実施です。APIは明示呼び出しで、実ゲーム許可対象はこの特定属性の整数値だけです。詳細はPhase 4/5 docsを参照してください。

Tuning Patch Library host IPC の reconnect 修正メモは [`docs/TUNING_PATCH_LIBRARY_PHASE9-10.md`](docs/TUNING_PATCH_LIBRARY_PHASE9-10.md) にあります。ホストの各セッションは異なる request ID prefix を使い、ゲーム側の replay 防止を維持します。実機で見つかった reconnect 重複IDは修正済みで、40件の自動テストとゲーム再起動なしの対話CLI実機再接続・読み取りを確認しました。

## Package Builder

Python 3.7.5 から既存 S4Studio DLL を使う独立 .NET CLI を呼ぶ方法、実行例、R3 実機確認と制約は [`package_builder/README.md`](package_builder/README.md) を参照してください。JSON manifest で Buff XML、SimData、STBL を組み立てられます。bridge の試験記録は [`docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md`](docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md)、Phase 8 実機記録は [`docs/MERUMERU_BUFF_R3_RUNTIME.md`](docs/MERUMERU_BUFF_R3_RUNTIME.md) にあります。通常の出力先は既存 `dist/` manifest 設定で、既存ファイルを上書きせず、ゲーム Mods フォルダを出力先にしません。

## 静的デコンパイル

単一 `.pyc` もしくは `.ts4script` / `.zip` 内の `.pyc` を受け付けます。拡張子、ZIPメンバーのパス traversal、重複名、正規化後の衝突（Windowsの大文字小文字を含む）は出力先作成前に検査し、該当時は拒否します。出力先は新しいフォルダである必要があります。既存フォルダは上書きしません。失敗ログは入力順の連番ファイル名で保存します。

```powershell
python .\tools\s4env.py decompile '<local-game-archive>\simulation.zip' -o .\decompile\outputs\simulation-review
```

変換結果は `converted\`、失敗ログは `failures\` に分かれます。ログの `EMPTY` は変換処理が成功して空文字列を返した項目、`FAIL` は例外またはヘッダー不一致です。最後に入力数・変換数・空出力数・失敗数を表示します。正常空をエラー扱いしません。出力はレビュー用テキストです。元ファイルは読み取りのみで、入力コードを import / eval / exec しません。標準ライブラリの `marshal` でコードオブジェクトを読み、decompilerへ渡す静的処理です。入力は信頼できるローカルアーカイブに限定してください。

`.ts4script` のZIP形式とモジュール配置はすべてのゲーム版との互換性を証明していません。v5の基本ロード、v6通信、v9の周期読み取りは実ゲーム確認済みです。v10/v11のzone遷移やv11の別世帯・同一世帯内のSim切替も実機確認済みです。

ゲームアーカイブの場所は環境ごとに異なります。コマンドにはローカルのアーカイブパスを指定してください。ゲーム由来ソースはリポジトリへ複製せず、外部へ転送しません。

## トラブルシューティング

- `Build requires CPython 3.7.x`: `.\.venv37\Scripts\python.exe` を明示して実行してください。
- `unsupported or truncated pyc header`: Python magic が一致しないか、入力が破損しています。対応を推測して変換を続けず、入力の版を確認してください。
- `Refusing to overwrite`: 新しい出力ファイル/フォルダ名を選んでください。
- ゲーム側 API は通常の Python環境にありません。エディタ上の lint/import 検証とゲーム内確認を区別してください。

## コマンド例

既存のサンプルソースを別名でビルドし、静的変換します:

```powershell
python .\tools\s4env.py build -o .\dist\SampleMod-review.ts4script
python .\tools\s4env.py decompile .\dist\SampleMod-review.ts4script -o .\decompile\outputs\sample-review
```

新しい自作 mod は `.py` を `src\` に置いてから同じコマンドを実行し、出力名と出力フォルダを新しい名前にします:

```powershell
Set-Content .\src\MyMod.py 'def hello(): return "Hello"'
python .\tools\s4env.py build -o .\dist\MyMod.ts4script
python .\tools\s4env.py decompile .\dist\MyMod.ts4script -o .\decompile\outputs\mymod-review
```


既存の `Sims 4 Python Script Workspace`、EA ゲームファイル、他のMODは変更していません。ユーザー承認の専用セーブ検証に限り、Mods内の本プロジェクトのテストアーカイブのみ入れ替えました。decompile 結果はローカルの `decompile\outputs\` に置いてください。`build/` は一時成果物用です。

## GitHub に共有する場合

このリポジトリでは `.gitignore` により、仮想環境、ビルド出力、ゲームアーカイブ、デコンパイル結果、ログ、ローカル設定を除外します。`tools/unpyc3_all_phase.py` は figment/unpyc3 由来の GPL-3.0 コードで、ユーザーの説明では Andrew の改変版を基点に今回の Sims4AIEnv 向け調整を加えています。Andrew 版との直接照合は未実施です。GPL-3.0 本文は [`tools/LICENSE.unpyc3`](tools/LICENSE.unpyc3) を参照してください。SHA256 を次の値と照合してください:

```powershell
Get-FileHash .\tools\unpyc3_all_phase.py -Algorithm SHA256
# 15fac2c15f1195b5a843e9b994cc58080816d7a0050b6c1577c4b7066550cc3b
```

ゲーム由来コードは絶対に追加しないでください。

既存の自分の GitHub リポジトリへ初回送信する例:

```powershell
git remote add origin <自分のGitHubリポジトリURL>
git add .
git commit -m "Prepare Sims 4 development workspace"
git push -u origin main
```



## 独立 Package Builder

.NET CLI と Python bridge の使い方は [`package_builder/README.md`](package_builder/README.md)、CLI の検証範囲は [`docs/PACKAGE_BUILDER_STATUS.md`](docs/PACKAGE_BUILDER_STATUS.md)、Phase 9 bridge 試験は [`docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md`](docs/PACKAGE_BUILDER_PYTHON_BRIDGE.md) を参照してください。R3 Buff の実機結果と限定事項は [`docs/MERUMERU_BUFF_R3_RUNTIME.md`](docs/MERUMERU_BUFF_R3_RUNTIME.md) に記録しています。S4Studio DLLは配布物へ複製しません。
