"""content/*.md から静的サイト（docs/）を作る。GitHub Pages は docs/ を公開する。"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
SITE = yaml.safe_load((ROOT / "config/site.yaml").read_text(encoding="utf-8"))

PR_NOTE = "【PR】この記事には楽天アフィリエイトの広告リンクが含まれます。リンクから購入されると、運営者に紹介料が入ることがあります。"

CSS = """
body{font-family:"Hiragino Mincho ProN","Yu Mincho",serif;max-width:720px;margin:0 auto;padding:24px 18px;line-height:1.9;color:#222;background:#fbfaf7}
a{color:#2b4a6f}header a{color:inherit;text-decoration:none}
.pr{font-size:.85em;background:#f1ede4;border-left:4px solid #b9a57a;padding:8px 12px;margin:16px 0}
.card{display:flex;gap:14px;border:1px solid #ddd5c4;background:#fff;padding:12px;margin:18px 0;border-radius:6px}
.card img{width:120px;height:120px;object-fit:contain;flex-shrink:0}
.card .name{font-weight:bold;font-size:.95em}.card .meta{font-size:.85em;color:#666}
.card .btn{display:inline-block;margin-top:6px;background:#bf0000;color:#fff;padding:4px 12px;border-radius:4px;text-decoration:none;font-size:.9em}
footer{margin-top:48px;font-size:.8em;color:#777}
"""


def card(item: dict, checked: str) -> str:
    img = f'<img src="{html.escape(item["image"])}" alt="" loading="lazy">' if item.get("image") else ""
    price = f'{item["price"]:,}円（{checked}時点）' if item.get("price") else "価格は商品ページで確認してください"
    return (
        f'<div class="card">{img}<div>'
        f'<div class="name">{html.escape(item["name"][:80])}</div>'
        f'<div class="meta">{html.escape(item.get("shop") or "")}／{price}／レビュー{item["review_count"]}件</div>'
        f'<a class="btn" href="{html.escape(item["url"])}" rel="sponsored noopener" target="_blank">楽天市場で見る</a>'
        f"</div></div>"
    )


def page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(SITE['description'])}">
<style>{CSS}</style></head><body>
<header><a href="{SITE['base_url']}/"><strong>{html.escape(SITE['title'])}</strong></a></header>
<div class="pr">{PR_NOTE}</div>
{body}
<footer>運営：{html.escape(SITE['author'])}　|　掲載している価格や在庫は確認日時点のもので、変わることがあります。</footer>
</body></html>"""


def load(path: Path) -> tuple[dict, str]:
    _, fm, body = path.read_text(encoding="utf-8").split("---\n", 2)
    return yaml.safe_load(fm), body


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / ".nojekyll").write_text("")
    posts = []
    for path in sorted(CONTENT.glob("*.md")):
        meta, body = load(path)
        items = json.loads(meta["items"]) if isinstance(meta["items"], str) else meta["items"]
        rendered = markdown.markdown(body)
        rendered = re.sub(
            r"<p>\{\{item:(\d+)\}\}</p>|\{\{item:(\d+)\}\}",
            lambda m: card(items[int(m.group(1) or m.group(2)) - 1], meta["checked"]),
            rendered,
        )
        article = f"<h1>{html.escape(meta['title'])}</h1><p class=meta>公開 {meta['date']}／商品情報の確認 {meta['checked']}</p>{rendered}"
        (OUT / f"{path.stem}.html").write_text(page(meta["title"], article), encoding="utf-8")
        posts.append(meta | {"slug": path.stem})

    posts.sort(key=lambda p: str(p["date"]), reverse=True)
    lis = "".join(f'<li><a href="{p["slug"]}.html">{html.escape(p["title"])}</a>（{p["date"]}）</li>' for p in posts)
    index = f"<h1>{html.escape(SITE['title'])}</h1><p>{html.escape(SITE['description'])}</p><ul>{lis}</ul>"
    (OUT / "index.html").write_text(page(SITE["title"], index), encoding="utf-8")
    print(f"built {len(posts)} posts -> {OUT}")


if __name__ == "__main__":
    build()
