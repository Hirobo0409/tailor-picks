"""楽天市場 商品検索API（新API: openapi.rakuten.co.jp）から商品を取る。

必要な環境変数（GitHubの Secrets に本人が入れる）:
  RAKUTEN_APPLICATION_ID  アプリID（UUID形式）
  RAKUTEN_ACCESS_KEY      アクセスキー（pk_ で始まる）
  RAKUTEN_AFFILIATE_ID    アフィリエイトID
  SITE_ORIGIN             アプリ登録の「許可するWebサイト」に入れたURL（例: https://hirobo0409.github.io）
"""
from __future__ import annotations

import os
import time

import requests

ENDPOINT = "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260701"


class RakutenError(RuntimeError):
    pass


def _normalize(raw: dict) -> dict:
    """formatVersion=2 の商品1件を、記事で使う形にそろえる。"""
    images = raw.get("mediumImageUrls") or []
    image = images[0] if images else None
    if isinstance(image, dict):  # formatVersion=1 の形が返ってきた場合
        image = image.get("imageUrl")
    price = raw.get("itemPrice") or raw.get("itemPriceMin3")
    return {
        "code": raw.get("itemCode"),
        "name": raw.get("itemName", "").strip(),
        "price": int(price) if price else None,
        "url": raw.get("affiliateUrl") or raw.get("itemUrl"),
        "is_affiliate": bool(raw.get("affiliateUrl")),
        "image": image,
        "shop": raw.get("shopName"),
        "review_count": int(raw.get("reviewCount") or 0),
        "review_average": float(raw.get("reviewAverage") or 0),
        "caption": (raw.get("itemCaption") or "")[:400],
        "available": int(raw.get("availability", 1)) == 1,
    }


def search(keyword: str, hits: int = 30, min_reviews: int = 10) -> list[dict]:
    app_id = os.environ.get("RAKUTEN_APPLICATION_ID")
    access_key = os.environ.get("RAKUTEN_ACCESS_KEY")
    affiliate_id = os.environ.get("RAKUTEN_AFFILIATE_ID")
    origin = os.environ.get("SITE_ORIGIN", "")
    if not (app_id and access_key and affiliate_id):
        raise RakutenError("楽天のキー（RAKUTEN_APPLICATION_ID / RAKUTEN_ACCESS_KEY / RAKUTEN_AFFILIATE_ID）が設定されていません")

    params = {
        "applicationId": app_id,
        "affiliateId": affiliate_id,
        "keyword": keyword,
        "hits": hits,
        "sort": "-reviewCount",
        "availability": 1,
        "imageFlag": 1,
        "format": "json",
        "formatVersion": 2,
    }
    # accessKey はURLに残さないようヘッダで送る。Referer/Origin は登録したサイトと合わせる。
    headers = {"accessKey": access_key, "Referer": origin + "/", "Origin": origin}

    for attempt in range(3):
        resp = requests.get(ENDPOINT, params=params, headers=headers, timeout=20)
        if resp.status_code == 429:
            time.sleep(2 * (attempt + 1))
            continue
        break
    if resp.status_code != 200:
        raise RakutenError(f"楽天API {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    raw_items = data.get("items") or data.get("Items") or []
    items = [_normalize(it.get("item", it) if isinstance(it, dict) else it) for it in raw_items]
    return [it for it in items if it["available"] and it["url"] and it["review_count"] >= min_reviews]


def is_alive(url: str) -> bool:
    """リンク切れ点検用。"""
    try:
        r = requests.head(url, allow_redirects=True, timeout=15)
        return r.status_code < 400
    except requests.RequestException:
        return False
