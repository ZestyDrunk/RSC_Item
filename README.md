# RSC アイテムデータビューア

RSC のアイテム／オプションデータをブラウザで検索・閲覧できる静的サイトです。
日本語／英語を切り替えできます（初期表示はブラウザ言語で判定）。

- 対象バージョン（生成時）: Version 612
- 生成件数: アイテム 6,806 件 / オプション 659 件
- 公開物はリポジトリ直下の `index.html` / `assets/` / `data/` です

## ローカルで生成する

必要なもの:

- RSC クライアント（既定のインストール先: `C:\Program Files (x86)\Community\Red Stone`）
- Python 3.10 以上
- Pillow（アイコンタイル生成用）

```powershell
python builder\build_item_site.py
```

既定と違う場所にクライアントがある場合は `--game-dir` で指定してください。
環境変数 `RSC_GAME_DIR` に設定しておく方法もあります。

```powershell
python builder\build_item_site.py --game-dir "<クライアントフォルダ>"
```

生成後、リポジトリ直下の `index.html` をブラウザで開いてください。

## 入力データ

クライアントフォルダ内の次のファイルを読み取ります。書き換えはしません。
入力ファイル自体はこのリポジトリには含めません。

- `Data\Scenario\Red Stone\item.dat`
- `Data\Misc\iconItem.smi`
- `Data\Interface\game\itemType.sad`
- `lang\jp\special_itemNames.lua`
- `lang\jp\special_itemExplain.lua`
- `lang\jp\special_prefixExplain.lua`
- `lang\jp\special_prefixNames.lua`
- `lang\en\special_itemNames.lua`（英語表示用。無ければ日本語のみ生成）
- `lang\en\special_itemExplain.lua`
- `lang\en\special_prefixExplain.lua`
- `lang\en\special_prefixNames.lua`

## リポジトリ構成

```text
index.html    生成済みサイト
assets/       生成済み CSS / アイコン / バッジ
data/         生成済みデータ（言語別に分割）
builder/      生成ツール（build_item_site.py が入口）
```

## テスト

```powershell
python builder\tests\test_rsc.py
python builder\tests\test_rsc.py "<クライアントフォルダ>"
```
