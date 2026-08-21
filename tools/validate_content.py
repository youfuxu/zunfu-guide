"""Validate published content and authoritative data before a site build."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from site_data import load_calendar, load_catalog, load_service  # noqa: E402

ALLOWED_CATEGORIES = {"民俗日曆", "神明祝壽供品", "神明祝壽", "中元普渡", "禮籃與合作", "禮儀紙紮"}
FORBIDDEN = (
    "全台皆可配送", "全省配合", "現貨都有", "現貨齊全", "量大優惠", "量大可享",
    "答應你的交期", "調不到貨", "配送到府", "價格請來電", "保證靈驗", "治病",
)


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    if not raw.startswith("---\n"):
        return {}, raw
    end = raw.find("\n---", 4)
    if end < 0:
        return {}, raw
    metadata: dict[str, Any] = {}
    for line in raw[4:end].splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if value.startswith("[") or value.startswith("{"):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                pass
        elif value.lower() in {"true", "false"}:
            value = value.lower() == "true"
        metadata[key.strip()] = value.strip('"\'') if isinstance(value, str) else value
    return metadata, raw[end + 4 :].lstrip("\n")


def legacy_meta(raw: str, stem: str) -> dict[str, Any]:
    def get(pattern: str, default: str = "") -> str:
        match = re.search(pattern, raw)
        return match.group(1).strip().replace("**", "") if match else default

    return {
        "slug": stem,
        "title": next((line[2:].strip() for line in raw.splitlines() if line.startswith("# ")), stem),
        "seo_title": get(r"SEO\s*標題[*\s]*[：:]\s*(.+)"),
        "meta_description": get(r"Meta\s*Description[*\s]*[：:]\s*(.+)"),
        "category": get(r"分類[*\s]*[：:]\s*(.+)"),
        "review_status": "approved",
    }


def validate() -> list[str]:
    failures: list[str] = []
    catalog = load_catalog()
    calendar = load_calendar()
    service = load_service()

    if not service.get("official_line_url", "").startswith("https://line.me/"):
        failures.append("data/service.yml: official_line_url 必須是官方 LINE HTTPS 網址")
    product_ids = {item.get("id") for item in catalog.get("products", [])}
    event_ids = {item.get("id") for item in calendar.get("events", [])}
    for event in calendar.get("events", []):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(event.get("date", ""))):
            failures.append(f"data/calendar.yml: 日期格式錯誤 {event.get('id')}")
        if not event.get("verified"):
            failures.append(f"data/calendar.yml: 事件尚未人工確認 {event.get('id')}")

    seen: set[str] = set()
    for path in sorted((ROOT / "content").glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        metadata, body = parse_frontmatter(raw)
        if not metadata:
            metadata = legacy_meta(raw, path.stem)
        slug = str(metadata.get("slug") or path.stem)
        if slug in seen:
            failures.append(f"{path}: slug 重複 {slug}")
        seen.add(slug)
        if not metadata.get("title"):
            failures.append(f"{path}: 缺少 title")
        if not metadata.get("seo_title"):
            failures.append(f"{path}: 缺少 seo_title／SEO 標題")
        if not metadata.get("meta_description") and not metadata.get("meta_desc"):
            failures.append(f"{path}: 缺少 meta_description／Meta Description")
        if metadata.get("category") not in ALLOWED_CATEGORIES:
            failures.append(f"{path}: 未知分類 {metadata.get('category')}")
        if metadata.get("event_id") and metadata["event_id"] not in event_ids:
            failures.append(f"{path}: event_id 不在年度資料表 {metadata['event_id']}")
        for product_id in metadata.get("products", []) if isinstance(metadata.get("products"), list) else []:
            if product_id not in product_ids:
                failures.append(f"{path}: 未知品項 {product_id}")
        for term in FORBIDDEN:
            if term in raw:
                failures.append(f"{path}: 含有禁用承諾「{term}」")
        for image in re.findall(r"!\[[^]]*\]\(([^)]+)\)", body):
            if image.startswith("../assets/") and not (ROOT / "assets" / image.removeprefix("../assets/")).exists():
                failures.append(f"{path}: 找不到圖片 {image}")
        if not body.strip():
            failures.append(f"{path}: 文章內容不可為空")

    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 尊福 content and authoritative data")
    parser.parse_args()
    failures = validate()
    if failures:
        print("CONTENT_VALIDATION=FAIL")
        print("\n".join(sorted(set(failures))))
        return 1
    print("CONTENT_VALIDATION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
