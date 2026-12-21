"""公開前の自動チェック。1つでも引っかかったら公開しない。"""
from __future__ import annotations

import re

BANNED = ["最安", "絶対", "必ず", "No.1", "ナンバーワン", "日本一", "業界一", "効果がある", "治る", "100%満足"]
ITEM_TAG = re.compile(r"\{\{item:(\d+)\}\}")


def check(body: str, items: list[dict]) -> list[str]:
    problems: list[str] = []

    text_only = ITEM_TAG.sub("", body)
    length = len(re.sub(r"\s", "", text_only))
    if not 1500 <= length <= 4500:
        problems.append(f"文字数が範囲外です（{length}字）")

    for word in BANNED:
        if word in body:
            problems.append(f"使わない表現が入っています：「{word}」")

    if re.search(r"https?://", body):
        problems.append("本文にURLが直接書かれています（リンクは差し込みだけにする）")
    if re.search(r"[0-9０-９,，]+\s*円", body):
        problems.append("本文に金額が書かれています（価格は変わるので書かない）")
    if "#" in re.sub(r"^#{2,3} .*$", "", body, flags=re.M):
        problems.append("ハッシュタグらしき記号があります")

    refs = [int(n) for n in ITEM_TAG.findall(body)]
    if not 3 <= len(set(refs)) <= 5:
        problems.append(f"紹介商品の数が3〜5点ではありません（{len(set(refs))}点）")
    for n in refs:
        if not 1 <= n <= len(items):
            problems.append(f"存在しない商品番号があります（{n}）")
        elif not items[n - 1]["is_affiliate"]:
            problems.append(f"商品{n}にアフィリエイトリンクがありません")

    if "## まとめ" not in body:
        problems.append("「まとめ」の見出しがありません")
    return problems
