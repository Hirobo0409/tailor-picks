"""Claudeに記事の下書きを書かせる。

商品リンクはClaudeに書かせない。本文には {{item:N}} の目印だけを置かせ、
リンク・価格・画像はAPIから取った値で後から差し込む（作り話のリンクや価格を防ぐため）。

必要な環境変数: ANTHROPIC_API_KEY（GitHubの Secrets に本人が入れる）
"""
from __future__ import annotations

import json

import anthropic

MODEL = "claude-opus-5-5"

SYSTEM = """あなたは英国式の仕立てを学んだテーラー（マスターテーラー）として、メンズの服・靴・手入れ道具を紹介する記事を日本語で書きます。

書き方:
- 読者は、スーツや革靴を長く大事に使いたい会社員。です・ます調で、落ち着いた文体。
- 仕立て屋として実際に何を見て選ぶか（生地、作り、形、手入れのしやすさ）を具体的に書く。一般論の水増しはしない。
- 渡された商品リストの情報（商品名・価格・レビュー・説明文）に書かれていないことを、事実として断定しない。分からないことは「商品ページで確認してください」と書く。
- 「最安」「必ず」「絶対」「No.1」「効果がある」など、言い切りや誇大な表現は使わない。価格は変わるので本文で金額を書かない。
- 商品を紹介する位置に、その商品の番号で {{item:N}} とだけ1行で書く（Nは商品リストの番号）。URLや価格は自分で書かない。
- 紹介する商品は3〜5点。リストから、テーマの選び方の基準に合うものを選ぶ。
- 見出しは ## と ### を使うMarkdown。最初の見出しの前に2〜3文の導入。最後に「まとめ」の見出し。
- 全体で2000〜3500字。
- ハッシュタグ、関係のない流行語は入れない。"""


def build_prompt(topic: dict, items: list[dict]) -> str:
    listing = [
        {
            "番号": i,
            "商品名": it["name"],
            "ショップ": it["shop"],
            "レビュー件数": it["review_count"],
            "レビュー平均": it["review_average"],
            "説明文の冒頭": it["caption"],
        }
        for i, it in enumerate(items, start=1)
    ]
    return (
        f"テーマ: {topic['title']}\n"
        f"選び方の基準: {topic['angle']}\n\n"
        f"商品リスト:\n{json.dumps(listing, ensure_ascii=False, indent=1)}\n\n"
        "この条件で記事本文だけを書いてください（タイトル行は不要）。"
    )


def write_article(topic: dict, items: list[dict]) -> str:
    client = anthropic.Anthropic()
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=64000,
        system=SYSTEM,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": build_prompt(topic, items)}],
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise RuntimeError("記事の生成が断られました（refusal）。テーマを見直してください。")
    if message.stop_reason == "max_tokens":
        raise RuntimeError("記事が途中で切れました（max_tokens）。")
    return "".join(b.text for b in message.content if b.type == "text").strip()
