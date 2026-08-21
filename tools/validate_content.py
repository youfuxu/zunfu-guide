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
FORBIDDEN_PATTERNS = {
    "公開價格": r"(?:NT\$|新臺幣|台幣|售價|價格)[^\n]{0,8}\d[\d,]*\s*元?|\d[\d,]*\s*元",
    "庫存承諾": r"(?:現貨|庫存)[^\n]{0,8}(?:充足|齊全|都有|可出貨)",
    "配送保證": r"(?:保證|一定|皆可|全台|全省)[^\n]{0,10}(?:配送|送達)|(?:配送|送達)[^\n]{0,10}(?:保證|一定)",
    "宗教功效承諾": r"(?:保證|一定)[^\n]{0,8}(?:靈驗|消災|治病|改運)",
}
DRAFT_REQUIRED = {
    "slug", "title", "seo_title", "meta_description", "category", "audience", "intent",
    "event_id", "event_year", "cta", "products", "service_areas", "review_status", "fact_checked_at",
}
TAIWAN_AREAS = {
    "基隆", "台北", "臺北", "新北", "桃園", "新竹", "苗栗", "台中", "臺中", "彰化", "南投",
    "雲林", "嘉義", "台南", "臺南", "高雄", "屏東", "宜蘭", "花蓮", "台東", "臺東", "澎湖", "金門", "連江",
}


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


def forbidden_claims(raw: str, label: str) -> list[str]:
    failures = [f"{label}: 含有禁用承諾「{term}」" for term in FORBIDDEN if term in raw]
    for name, pattern in FORBIDDEN_PATTERNS.items():
        if re.search(pattern, raw):
            failures.append(f"{label}: 含有{name}")
    return failures


def validate_draft(path: Path) -> list[str]:
    failures: list[str] = []
    raw = path.read_text(encoding="utf-8")
    metadata, body = parse_frontmatter(raw)
    label = str(path)
    missing = sorted(key for key in DRAFT_REQUIRED if key not in metadata)
    if missing:
        failures.append(f"{label}: 草稿缺少欄位 {', '.join(missing)}")
    if metadata.get("review_status") != "draft":
        failures.append(f"{label}: AI 草稿 review_status 必須是 draft")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(metadata.get("slug", ""))):
        failures.append(f"{label}: slug 格式不合法")
    audiences = metadata.get("audience")
    if not isinstance(audiences, list) or not audiences or set(audiences) - {"family", "b2b"}:
        failures.append(f"{label}: audience 只能使用 family／b2b 陣列")

    calendar = load_calendar()
    event = next(
        (item for item in calendar.get("events", []) if item.get("id") == metadata.get("event_id") and item.get("verified") is True),
        None,
    )
    if not event:
        failures.append(f"{label}: event_id 不在已確認日曆")
    else:
        dates = set(re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", raw))
        unexpected = sorted(dates - {event["date"]})
        if unexpected:
            failures.append(f"{label}: 含有未授權日期 {', '.join(unexpected)}")
        if event["date"] not in dates:
            failures.append(f"{label}: 未引用權威日期 {event['date']}")
        if str(metadata.get("event_year")) != event["date"][:4]:
            failures.append(f"{label}: event_year 與權威日期不一致")

    catalog = load_catalog()
    product_ids = {item.get("id") for item in catalog.get("products", []) if item.get("status") == "confirmed"}
    products = metadata.get("products")
    if not isinstance(products, list) or not products:
        failures.append(f"{label}: products 必須列出至少一個已確認品項 ID")
    else:
        unknown_products = sorted(set(products) - product_ids)
        if unknown_products:
            failures.append(f"{label}: 含有未授權品項 {', '.join(unknown_products)}")

    service = load_service()
    allowed_areas = set(service.get("primary_service_areas", [])) | set(service.get("additional_inquiry_areas", []))
    areas = metadata.get("service_areas")
    if not isinstance(areas, list) or not areas:
        failures.append(f"{label}: service_areas 必須列出權威資料中的服務區域")
    else:
        unknown_areas = sorted(set(areas) - allowed_areas)
        if unknown_areas:
            failures.append(f"{label}: 含有未知服務區域 {', '.join(unknown_areas)}")
    normalized_allowed = allowed_areas | {area.replace("台", "臺") for area in allowed_areas} | {area.replace("臺", "台") for area in allowed_areas}
    unknown_mentions = sorted(area for area in TAIWAN_AREAS - normalized_allowed if area in body)
    if unknown_mentions:
        failures.append(f"{label}: 內文提及未知服務區域 {', '.join(unknown_mentions)}")

    if metadata.get("category") not in ALLOWED_CATEGORIES:
        failures.append(f"{label}: 未知分類 {metadata.get('category')}")
    if not body.strip():
        failures.append(f"{label}: 草稿內容不可為空")
    failures.extend(forbidden_claims(raw, label))
    return failures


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
        failures.extend(forbidden_claims(raw, str(path)))
        for image in re.findall(r"!\[[^]]*\]\(([^)]+)\)", body):
            if image.startswith("../assets/") and not (ROOT / "assets" / image.removeprefix("../assets/")).exists():
                failures.append(f"{path}: 找不到圖片 {image}")
        if not body.strip():
            failures.append(f"{path}: 文章內容不可為空")

    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 尊福 content and authoritative data")
    parser.add_argument("--draft", type=Path)
    args = parser.parse_args()
    failures = validate_draft(args.draft) if args.draft else validate()
    if failures:
        print("CONTENT_VALIDATION=FAIL")
        print("\n".join(sorted(set(failures))))
        return 1
    print("CONTENT_VALIDATION=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
