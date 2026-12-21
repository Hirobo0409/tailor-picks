"""1回分の処理：まだ書いていないテーマを1つ選び、商品を取り、記事を書き、チェックし、保存してサイトを作る。

  python src/run.py            本番（楽天APIとClaude APIを使う）
  python src/run.py --dry-run  キーなしの試運転（見本の商品と見本の本文を使う。公開用ファイルは作らない）
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import checker  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JST = dt.timezone(dt.timedelta(hours=9))


def next_topic() -> dict | None:
    topics = yaml.safe_load((ROOT / "config/topics.yaml").read_text(encoding="utf-8"))
    done = {p.stem for p in (ROOT / "content").glob("*.md")}
    return next((t for t in topics if t["slug"] not in done), None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    topic = next_topic()
    if topic is None:
        print("書くテーマが残っていません。config/topics.yaml に追加してください。")
        return 0
    today = dt.datetime.now(JST).date().isoformat()
    print(f"テーマ: {topic['title']}")

    if args.dry_run:
        items = json.loads((ROOT / "sample/items_sample.json").read_text(encoding="utf-8"))
        body = (ROOT / "sample/article_sample.md").read_text(encoding="utf-8")
    else:
        import rakuten
        import writer

        items = rakuten.search(topic["keyword"])[:12]
        if len(items) < 3:
            print(f"商品が足りません（{len(items)}件）。キーワードを見直してください。")
            return 1
        body = writer.write_article(topic, items)

    problems = checker.check(body, items)
    if problems:
        print("チェックで止めました：")
        for p in problems:
            print(" -", p)
        (ROOT / "rejected").mkdir(exist_ok=True)
        (ROOT / "rejected" / f"{topic['slug']}.md").write_text(body, encoding="utf-8")
        return 1

    meta = {"title": topic["title"], "date": today, "checked": today, "keyword": topic["keyword"],
            "items": json.dumps(items, ensure_ascii=False)}
    out_dir = ROOT / ("preview" if args.dry_run else "content")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"{topic['slug']}.md"
    path.write_text("---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + body + "\n", encoding="utf-8")
    print(f"保存: {path}")

    if args.dry_run:
        # 試運転は preview/ の記事1本だけで見本ページを作る
        build.CONTENT, build.OUT = out_dir, ROOT / "preview_site"
    build.build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
