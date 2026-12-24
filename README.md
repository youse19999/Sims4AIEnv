# Sims4AIEnv

Windows 用の Sims 4 Python 3.7 スクリプト mod 開発・静的デコンパイル環境です。ゲーム本体を起動せずに `.ts4script` を組み立て、ローカルの `.pyc` または zip アーカイブをテキスト化します。

## 環境

- `.venv37` は既存ワークスペースの CPython 3.7.5 から作成した専用 venv です。依存パッケージの追加はありません。
- Sims 4 の `base.zip`、`core.zip`、`simulation.zip` から `.pyc` magic `420d0d0a` を読み取り確認し、CPython 3.7 と一致しました。
- `tools/unpyc3_all_phase.py` は figment/unpyc3 ([上流リポジトリ](https://github.com/figment/unpyc3/)) に由来する GPL-3.0 のコードです。ユーザーの説明では Andrew の改変版を基点にしていますが、その版との直接照合は未実施です。今回の変更では Sims4AIEnv 用のラッパーと処理調整を加えています。元ファイル内の著作者表示は保持しています。ライセンス本文は [`tools/LICENSE.unpyc3`](tools/LICENSE.unpyc3) に同梱。変更日: 2026-12-25。SHA256 は `15fac2c15f1195b5a843e9b994cc58080816d7a0050b6c1577c4b7066550cc3b` です。
- 実験03の既知の結果は 3066 成功、232 正常空、26 失敗、成功退行0、構造差41です。構造差は意味やゲーム内動作の誤りを直接意味しません。意味論とゲーム内動作は未検証です。

## 開発

ソースは `src/` に置きます。ビルドは CPython 3.7 を使って `.py` をコンパイルし、`Scripts/` 以下に `.pyc` として zip 形式の `.ts4script` にまとめます。

```powershell
Set-Location '<project-folder>'
.\.venv37\Scripts\Activate.ps1
python --version
python .\tools\s4env.py build
```

既定出力は `dist\SampleMod.ts4script` です。既存出力を上書きしません。別名にする場合は `python .\tools\s4env.py build --output .\dist\MyMod.ts4script` を使います。`src\sample_mod.py` はビルド確認用のサンプルで、ゲーム API の実装例ではありません。

出力を確認できます:

```powershell
python -c "import zipfile; z=zipfile.ZipFile('dist/SampleMod.ts4script'); print(z.namelist()); print(z.read('Scripts/sample_mod.pyc')[:4].hex())"
```

自分で作った mod をゲームで使う場合だけ、完成した `.ts4script` をユーザーの Mods フォルダへ手動コピーしてください。パッケージ内の `Scripts/...pyc` を保ちます。ここでは配置やゲーム起動は行いません。`.ts4script` を実ゲームで使えるかは、対象ゲーム版・mod APIとの互換性をゲーム内で別途確認してください。

## 静的デコンパイル

単一 `.pyc` もしくは `.ts4script` / `.zip` 内の `.pyc` を受け付けます。拡張子、ZIPメンバーのパス traversal、重複名、正規化後の衝突（Windowsの大文字小文字を含む）は出力先作成前に検査し、該当時は拒否します。出力先は新しいフォルダである必要があります。既存フォルダは上書きしません。失敗ログは入力順の連番ファイル名で保存します。

```powershell
python .\tools\s4env.py decompile '<local-game-archive>\simulation.zip' -o .\decompile\outputs\simulation-review
```

変換結果は `converted\`、失敗ログは `failures\` に分かれます。ログの `EMPTY` は変換処理が成功して空文字列を返した項目、`FAIL` は例外またはヘッダー不一致です。最後に入力数・変換数・空出力数・失敗数を表示します。正常空をエラー扱いしません。出力はレビュー用テキストです。元ファイルは読み取りのみで、入力コードを import / eval / exec しません。標準ライブラリの `marshal` でコードオブジェクトを読み、decompilerへ渡す静的処理です。入力は信頼できるローカルアーカイブに限定してください。

`.ts4script` のZIP形式と `Scripts/` 内の配置はローカル実ゲームでの互換性を証明していません。ゲーム内配置・起動・実動作は未検証です。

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


既存の `Sims 4 Python Script Workspace`、EA ゲームファイル、Mods フォルダ、実験ソースは変更していません。decompile 結果はローカルの `decompile\outputs\` に置いてください。`build/` は一時成果物用です。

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


