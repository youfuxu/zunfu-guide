"""Create a safe, review-only article draft from fixed business facts.

With OPENAI_API_KEY set, the script uses the Responses API to draft copy. Without
the key it writes a deterministic scaffold, so the scheduled workflow remains safe
and testable without exposing credentials or publishing unreviewed content.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from site_data import load_calendar, load_catalog, load_service  # noqa: E402


def find_event(event_id: str, as_of: date | None = None) -> dict | None:
    events = load_calendar().get("events", [])
    if event_id != "next":
        for event in events:
            if event.get("id") == event_id and event.get("verified") is True:
                return event
        raise SystemExit(f"找不到已確認的 event_id：{event_id}")

    reference = as_of or date.today()
    earliest = reference + timedelta(weeks=4)
    latest = reference + timedelta(weeks=8)
    verified = sorted(
        (event for event in events if event.get("verified") is True and date.fromisoformat(event["date"]) >= earliest),
        key=lambda event: event["date"],
    )
    in_window = [event for event in verified if date.fromisoformat(event["date"]) <= latest]
    return (in_window or verified or [None])[0]


def facts(event: dict, audience: str) -> dict:
    catalog = load_catalog()
    service = load_service()
    products = [
        {key: item.get(key) for key in ("id", "name", "category", "occasions", "notes")}
        for item in catalog.get("products", [])
        if audience in item.get("audiences", [])
    ]
    return {
        "brand": service["brand"],
        "event": event,
        "audience": audience,
        "products": products,
        "primary_service_areas": service["primary_service_areas"],
        "additional_inquiry_areas": service["additional_inquiry_areas"],
        "guardrails": catalog["guardrails"],
    }


def skeleton(slug: str, title: str, category: str, event: dict, audience: str) -> str:
    context = facts(event, audience)
    product_ids = [item["id"] for item in context["products"]]
    service_areas = context["primary_service_areas"] + context["additional_inquiry_areas"]
    return f"""---
slug: {slug}
title: {title}
seo_title: {title}｜尊福祭祀商行
meta_description: 請人工補充 70 字內的搜尋摘要，確認日期、品項與服務區域後再發布。
category: {category}
audience: [\"{audience}\"]
intent: seasonal-guide
event_id: {event['id']}
event_year: {event['date'][:4]}
cta: {audience}_inquiry
products: {json.dumps(product_ids, ensure_ascii=False)}
service_areas: {json.dumps(service_areas, ensure_ascii=False)}
review_status: draft
fact_checked_at:
generated_by: deterministic-skeleton
---

# {title}

> 本文為待審核草稿。請先確認 {event['name']} 日期（{event['date']}）、品項、製作時間與配送方式，再移至正式內容目錄。

## 讀者需要先確認的事項

- 使用場合與預計日期。
- 場地、供桌空間、數量與預算方向。
- 嘉義、雲林、台南等主要服務區域，或其他地區是否需要專人確認。

## 尊福祭祀商行可協助的方向

請依 `data/catalog.yml` 的已確認品項補充文章內容；價格、庫存、配送與宗教相關說法均須由人工確認，不可自行承諾。

## 詢問方式

完成文章審核後，請引導讀者使用網站詢問表，整理日期、場合、品項、數量與地區，再透過官方 LINE 洽詢。
"""


def prompt_payload(context: dict, title: str, category: str, slug: str) -> str:
    return f"""你是尊福祭祀商行的內容編輯。請用繁體中文產生一篇待人工審核的 Markdown SEO 文章。

固定資料（只能使用這些資料，不可推測）：
{json.dumps(context, ensure_ascii=False, indent=2)}

文章欄位：slug={slug}、title={title}、category={category}。
要求：
1. 文章包含 YAML front matter：slug、title、seo_title、meta_description、category、audience、intent、event_id、event_year、cta、products、service_areas、review_status: draft、fact_checked_at:；products 與 service_areas 只能填固定資料中的 ID／名稱。
2. 只能描述固定資料中的品項與區域；不可編造價格、庫存、交期、配送保證或宗教功效。
3. 日期只能引用固定資料，並提醒以宮廟或商行確認為準。
4. 結尾加入詢問表導流，讓讀者準備日期、場合、地區、品項與數量。
5. 只輸出 Markdown，不要包在 code fence。
"""


def call_responses_api(prompt: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return ""
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "store": False,
        "input": prompt,
    }
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))
    if result.get("output_text"):
        return result["output_text"].strip()
    chunks = []
    for item in result.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                chunks.append(content["text"])
    return "\n".join(chunks).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a review-only content draft")
    parser.add_argument("--event-id", default="next")
    parser.add_argument("--audience", choices=("family", "b2b"), default="family")
    parser.add_argument("--category", default="")
    parser.add_argument("--slug", default="")
    parser.add_argument("--title", default="")
    parser.add_argument("--output")
    args = parser.parse_args()

    event = find_event(args.event_id)
    if event is None:
        print("DRAFT_SKIPPED=no-upcoming-verified-event")
        return 0
    category = args.category.strip() or event["category"]
    slug = args.slug.strip() or f"{event['id']}-{args.audience}-guide"
    title = args.title.strip() or f"{event['date'][:4]} {event['name']}供品準備指南"
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise SystemExit("slug 只能使用小寫英數字與單一連字號分隔")
    context = facts(event, args.audience)
    content = call_responses_api(prompt_payload(context, title, category, slug))
    if not content:
        content = skeleton(slug, title, category, event, args.audience)
        generated_by = "deterministic-skeleton"
    else:
        generated_by = "openai-responses-draft"
        content = re.sub(r"^```(?:markdown)?\s*|\s*```$", "", content.strip(), flags=re.IGNORECASE)
    output = Path(args.output) if args.output else ROOT / "content" / "drafts" / f"{slug}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    if "generated_by:" not in content:
        content = content.replace("review_status: draft", f"review_status: draft\ngenerated_by: {generated_by}", 1)
    output.write_text(content.rstrip() + "\n", encoding="utf-8")
    print(f"DRAFT_WRITTEN={output.relative_to(ROOT)}")
    print(f"DRAFT_MODE={generated_by}")
    print(f"DRAFT_DATE={date.today().isoformat()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
