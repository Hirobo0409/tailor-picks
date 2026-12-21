# tailor-picks

テーラー目線でメンズの服・靴・手入れ用品を選ぶ記事サイトを、楽天アフィリエイトで自動運用する仕組み。

## 流れ（1回分）
1. `config/topics.yaml` から、まだ書いていないテーマを1つ選ぶ
2. 楽天市場の商品検索API（新API）で商品を取る（在庫あり・レビュー10件以上）
3. Claude が記事を書く。商品の位置には `{{item:N}}` の目印だけを置き、リンク・価格・画像はAPIの値を差し込む
4. `src/checker.py` が自動チェック（文字数、誇大表現、本文中のURL・金額、紹介数、アフィリエイトリンク）。1つでも外れたら公開しない
5. `docs/` にサイトを書き出し、GitHub Pages で公開。全ページの冒頭に PR 表記

## 予定
- 火・金の朝7時（日本時間）に GitHub Actions が自動で1本公開（`.github/workflows/publish.yml`）

## 本人が入れる設定（Settings → Secrets and variables → Actions）
- Secrets: `RAKUTEN_APPLICATION_ID` / `RAKUTEN_ACCESS_KEY` / `RAKUTEN_AFFILIATE_ID` / `ANTHROPIC_API_KEY`
- Variables: `SITE_ORIGIN`（楽天アプリ登録の「許可するWebサイト」と同じ。例 `https://hirobo0409.github.io`）

## 試運転（キー不要）
```
pip install -r requirements.txt
python src/run.py --dry-run   # preview_site/ に見本ページができる
```
