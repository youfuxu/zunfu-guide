"""Check local links and assets in the assembled public site."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"


class ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.references: list[str] = []
        self.missing_image_alt = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "img" and not str(attributes.get("alt") or "").strip():
            self.missing_image_alt += 1
        attribute = "src" if tag in {"img", "script", "source"} else "href" if tag in {"a", "link"} else ""
        if attribute:
            value = attributes.get(attribute)
            if value:
                self.references.append(value)


def check_site(site: Path = SITE) -> list[str]:
    failures: list[str] = []
    site_root = site.resolve()
    for html_path in sorted(site.rglob("*.html")):
        parser = ReferenceParser()
        parser.feed(html_path.read_text(encoding="utf-8"))
        if parser.missing_image_alt:
            failures.append(f"{html_path.relative_to(site)}: {parser.missing_image_alt} 張圖片缺少 alt")
        for reference in parser.references:
            parts = urlsplit(reference)
            if parts.scheme or parts.netloc or reference.startswith(("#", "data:", "mailto:", "tel:")):
                continue
            relative = unquote(parts.path)
            if not relative:
                continue
            target = (site / relative.lstrip("/")) if relative.startswith("/") else (html_path.parent / relative)
            target = target.resolve()
            if target.is_dir():
                target = target / "index.html"
            if site_root not in target.parents and target != site_root:
                failures.append(f"{html_path.relative_to(site)}: 路徑離開公開網站 {reference}")
            elif not target.is_file():
                failures.append(f"{html_path.relative_to(site)}: 找不到連結或資產 {reference}")
    return failures


def main() -> int:
    failures = check_site()
    if failures:
        print("PUBLIC_LINK_CHECK=FAIL")
        print("\n".join(failures))
        return 1
    print("PUBLIC_LINK_CHECK=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
