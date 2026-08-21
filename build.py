# -*- coding: utf-8 -*-
"""
尊福祭祀商行 — SEO 內容站建置腳本
讀 content/*.md（依真實商品目錄撰寫）→ 暖色紅金設計系統 HTML，
輸出文章頁 + 首頁 + 4 分類索引。重跑即重建。
"""
import re
import html
from datetime import date

# 本機建置環境未安裝第三方 Markdown 套件時，使用這個保守 fallback，
# 讓內容站仍可在離線環境重建；有 markdown 套件時則沿用原本完整解析器。
try:
    import markdown
except ModuleNotFoundError:
    def _inline_md(value):
        value = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', value)
        value = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', value)
        value = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", value)
        value = re.sub(chr(96) + r"([^" + chr(96) + r"]+)" + chr(96), r"<code>\1</code>", value)
        return value

    def _fallback_markdown(text, extensions=None):
        lines = text.splitlines()
        out = []
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue
            if line.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].replace("|", "").replace("-", "").replace(":", "").strip()) == set():
                cells = [c.strip() for c in line.strip("|").split("|")]
                out.append("<table><thead><tr>" + "".join("<th>" + _inline_md(c) + "</th>" for c in cells) + "</tr></thead><tbody>")
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    out.append("<tr>" + "".join("<td>" + _inline_md(c) + "</td>" for c in row) + "</tr>")
                    i += 1
                out.append("</tbody></table>")
                continue
            if line.startswith("## "):
                out.append("<h2>" + _inline_md(line[3:]) + "</h2>")
                i += 1
                continue
            if line.startswith("### "):
                out.append("<h3>" + _inline_md(line[4:]) + "</h3>")
                i += 1
                continue
            if line.startswith("> "):
                out.append("<blockquote><p>" + _inline_md(line[2:]) + "</p></blockquote>")
                i += 1
                continue
            if line.startswith("!["):
                out.append("<p>" + _inline_md(line) + "</p>")
                i += 1
                continue
            if line.startswith("<"):
                out.append(line)
                i += 1
                continue
            if re.match(r"^[-*] ", line):
                items = []
                while i < len(lines) and re.match(r"^[-*] ", lines[i].strip()):
                    items.append("<li>" + _inline_md(lines[i].strip()[2:]) + "</li>")
                    i += 1
                out.append("<ul>" + "".join(items) + "</ul>")
                continue
            if re.match(r"^\d+\. ", line):
                items = []
                while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                    items.append("<li>" + _inline_md(re.sub(r"^\d+\. ", "", lines[i].strip())) + "</li>")
                    i += 1
                out.append("<ol>" + "".join(items) + "</ol>")
                continue
            paragraph = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(##|###|>|!\[|[-*] |\d+\. |<|\|)", lines[i].strip()):
                paragraph.append(lines[i].strip())
                i += 1
            out.append("<p>" + _inline_md(" ".join(paragraph)) + "</p>")
        return "\n".join(out)

    class _MarkdownFallback:
        @staticmethod
        def markdown(text, extensions=None):
            return _fallback_markdown(text, extensions)

    markdown = _MarkdownFallback()

from pathlib import Path
import json
import os
import sys

ROOT = Path(__file__).resolve().parent  # 機器無關：新舊電腦皆可直接執行
SRC = ROOT / "content"
sys.path.insert(0, str(ROOT / "tools"))
from site_data import load_catalog, load_service  # noqa: E402

SERVICE = load_service()
CATALOG = load_catalog()
BRAND = SERVICE["brand"]
TAGLINE = SERVICE["tagline"]
SITE_DESC = "尊福祭祀商行——嘉義在地大型儀式供品專業供應商。壽桃壽麵、祝壽香塔、精品紙紮、罐頭塔禮籃、花卉擺設，大小香塔皆自行製作，服務雲嘉南為主，配送範圍由專人確認。"
BASE = os.getenv("SITE_BASE_URL", SERVICE["website"]).rstrip("/")
GA_MEASUREMENT_ID = os.getenv("GA_MEASUREMENT_ID", "").strip()

TEL1, TEL2 = SERVICE["phones"]
LINE_URL = SERVICE["official_line_url"]
LINE_ID = SERVICE["official_line_id"]
WEB = SERVICE["website"]
ADDR = SERVICE["address"]
SERVICE_HOURS_NOTICE = SERVICE["service_notice"]

CATS = {
    "rili":      ("民俗日曆",     "rili",      "重要祭祀日期、拜法與供品準備時程——照著日曆拜不慌"),
    "zhushou":   ("神明祝壽供品", "zhushou",   "祝壽塔、米塔、香塔——為神明壽誕準備莊重的供品"),
    "zhongyuan": ("中元普渡",     "zhongyuan", "農曆七月普渡供品與精品紙紮的準備指南"),
    "miaohui":   ("禮籃與合作",   "miaohui",   "罐頭塔禮籃與祭祀供品——依場合與數量由專人協助"),
    "liyi":      ("禮儀紙紮",     "liyi",      "蓮花塔、孝獅塔、金磚塔——莊重圓滿的禮儀紙紮"),
}
CATEGORY_BY_NAME = {value[0]: key for key, value in CATS.items()}
CAT_ORDER = ["rili", "zhushou", "zhongyuan", "miaohui", "liyi"]
FILE_CAT = {
    "baibai-calendar-2026h2": "rili", "chongyang-jizu-gongpin": "rili",
    "guiyue-baibai-zhunbei": "zhongyuan", "shenming-shengdan-zhunbei": "zhushou",
    "xie-pingan-guide": "zhushou", "shenming-zhushou-gongpin": "zhushou",
    "xiangta-size-guide": "zhushou", "zhongyuan-pudu-guide": "zhongyuan",
    "guantouta-yinliaota": "miaohui", "jingpin-zhizha-liyi": "liyi",
    "jiayi-guantouta-dinggou": "miaohui", "yunjianan-xiangta-dingzhi": "zhushou",
    "yunjianan-shenming-shengdan": "zhushou",
}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@400;500;700;900&display=swap" rel="stylesheet">')


def analytics_head():
    if not GA_MEASUREMENT_ID:
        return '<script>window.zunfuTrack=window.zunfuTrack||function(){};</script>'
    gid = html.escape(GA_MEASUREMENT_ID, quote=True)
    return f'''<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}
gtag('js',new Date());gtag('config','{gid}',{{anonymize_ip:true}});
window.zunfuTrack=function(name,params){{gtag('event',name,params||{{}});}};</script>'''


def topbar(prefix):
    nav = "".join(f'<a href="{prefix}{CATS[c][1]}.html">{CATS[c][0]}</a>' for c in CAT_ORDER)
    return (f'<div class="topbar"><div class="wrap">'
            f'<a href="{prefix}index.html" class="logo" style="display:flex;align-items:center;gap:10px">'
            f'<img src="{prefix}assets/logo.jpg" alt="尊福祭祀商行" style="height:42px;width:auto;vertical-align:middle">'
            f'<span>尊福祭祀商行</span></a>'
            f'<div class="topnav"><a class="nav-inquiry" href="{prefix}inquiry.html">詢價</a>{nav}</div></div></div>')


def cta_block(audience="family", prefix=""):
    inquiry = f"{prefix}b2b.html" if audience == "b2b" else f"{prefix}inquiry.html?audience=family"
    secondary = f"{prefix}inquiry.html?audience=family" if audience == "b2b" else f"{prefix}b2b.html"
    primary_label = "整理同業合作資料" if audience == "b2b" else "整理家庭詢問資料"
    secondary_label = "家庭／個人詢問" if audience == "b2b" else "宮廟／同業合作"
    return (f'<div class="cta"><h3>需要大型供品或祝壽香塔？歡迎洽詢</h3>'
            f'<p>壽桃壽麵 · 祝壽香塔 · 精品紙紮 · 罐頭塔禮籃 · 花卉擺設，大小香塔皆自行製作；內容與規格由專人確認。</p>'
            f'<p><a class="cta-button" href="{inquiry}" data-track="start_inquiry">{primary_label}</a>'
            f' <a class="secondary-button" href="{secondary}">{secondary_label}</a></p>'
            f'<div class="phones">'
            f'<a class="ph" href="tel:{TEL1.replace("-","")}" data-track="click_phone">📞 {TEL1}<span class="who">徐小姐</span></a>'
            f'<a class="ph" href="tel:{TEL2.replace("-","")}" data-track="click_phone">📞 {TEL2}<span class="who">徐先生</span></a>'
            f'</div>'
            f'<p>LINE：<a href="{LINE_URL}" target="_blank" rel="noopener" data-track="click_line">點此加入好友</a>'
            f'　|　官網：<a href="{WEB}" target="_blank" rel="noopener">zun-fu.com</a></p>'
            f'<p>{ADDR}<br>服務範圍：以嘉義為據點，主要服務雲嘉南（另彰化、高雄、屏東），實際配送方式由專人確認</p></div>')


def footer(prefix=""):
    links = " · ".join(f'<a href="{prefix}{CATS[c][1]}.html">{CATS[c][0]}</a>' for c in CAT_ORDER)
    return (f'<footer><div class="wrap">'
            f'<div><strong>{BRAND}</strong>　|　{TAGLINE}</div>'
            f'<div>電話：{TEL1}（徐小姐）／ {TEL2}（徐先生）　|　<a href="{LINE_URL}" target="_blank" rel="noopener" data-track="click_line">LINE</a>　|　<a href="{WEB}" target="_blank" rel="noopener">官網 zun-fu.com</a></div>'
            f'<div>{ADDR}　·　{SERVICE_HOURS_NOTICE}</div>'
            f'<div style="margin-top:6px"><a href="{prefix}inquiry.html">家庭詢價</a> · <a href="{prefix}b2b.html">同業合作</a> · {links}</div></div></footer>')


def parse_frontmatter(raw):
    if not raw.startswith("---\n"):
        return {}, raw
    end = raw.find("\n---", 4)
    if end < 0:
        return {}, raw
    metadata = {}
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
        metadata[key.strip()] = value.strip('"\'') if isinstance(value, str) else value
    return metadata, raw[end + 4:].lstrip("\n")


def parse_md(path: Path):
    raw = path.read_text(encoding="utf-8")
    metadata, body_source = parse_frontmatter(raw)
    lines = body_source.splitlines()
    h1 = next((l[2:].strip() for l in lines if l.startswith("# ")), metadata.get("title", path.stem))
    m_title = re.search(r"SEO\s*標題[*\s]*[：:]\s*(.+)", raw)
    m_desc = re.search(r"Meta\s*Description[*\s]*[：:]\s*(.+)", raw)
    seo_title = metadata.get("seo_title") or (m_title.group(1).strip() if m_title else h1)
    meta_desc = metadata.get("meta_description") or metadata.get("meta_desc") or (m_desc.group(1).strip() if m_desc else "")
    legacy_category = re.search(r"分類[*\s]*[：:]\s*(.+)", raw)
    category = metadata.get("category") or (legacy_category.group(1).strip() if legacy_category else "")
    body_lines = []
    for line in lines:
        if line.startswith("# "):
            continue
        if line.lstrip().startswith(">") and any(k in line for k in ("SEO 標題", "Meta Description", "分類")):
            continue
        body_lines.append(line)
    while body_lines and (body_lines[0].strip() == "" or body_lines[0].strip() == "---"):
        body_lines.pop(0)
    body_md = "\n".join(body_lines)
    body_html = markdown.markdown(body_md, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])
    body_html = body_html.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    if not meta_desc:
        txt = re.sub(r"<[^>]+>", "", body_html)
        meta_desc = txt.strip().replace("\n", "")[:70]
    audience = metadata.get("audience", ["family", "b2b"])
    if isinstance(audience, str):
        audience = [audience]
    return {"h1": h1, "seo_title": str(seo_title).replace("**", "").strip(), "meta_desc": str(meta_desc).replace("**", "").strip(),
            "body": body_html, "category": category, "audience": audience,
            "review_status": metadata.get("review_status", "approved"), "_meta": metadata}


def article_page(art, cat_key, slug):
    cat_name, cat_slug, _ = CATS[cat_key]
    desc = html.escape(art["meta_desc"], quote=True)
    title = html.escape(art["seo_title"], quote=True)
    url = f"{BASE}/posts/{slug}.html"
    audience = "b2b" if "b2b" in art.get("audience", []) and "family" not in art.get("audience", []) else "family"
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜{BRAND}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:image" content="{BASE}/assets/logo.jpg">
<link rel="icon" href="../assets/logo.jpg">
{FONTS}
{analytics_head()}
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
{topbar("../")}
<article><div class="wrap">
  <div class="crumb"><a href="../index.html">首頁</a> › <a href="../{cat_slug}.html">{cat_name}</a></div>
  <span class="pill">{cat_name}</span>
  <h1>{html.escape(art['h1'])}</h1>
  <div class="byline">{BRAND} · 嘉義在地大型儀式供品供應商</div>
  {art['body']}
  {cta_block(audience, "../")}
  <p class="note">本文內容為祭祀供品與民俗禮儀的參考介紹，實際品項、尺寸、庫存、配送與價格由專人確認。供品準備重在誠敬之心，各地習俗或有不同，建議依在地禮俗與宮廟指示辦理。</p>
</div></article>
{footer("../")}
<script src="../assets/inquiry.js"></script>
</body>
</html>
"""


def card(art, slug, prefix="posts/"):
    desc = html.escape(art["meta_desc"][:60])
    return (f'<a class="card" href="{prefix}{slug}.html">'
            f'<div class="ct">{html.escape(art.get("_cat_name", ""))}</div>'
            f'<div class="ch">{html.escape(art["h1"])}</div>'
            f'<div class="cd">{desc}…</div></a>')


def page_shell(title, desc, body, prefix="", canonical_url=None, include_inquiry_js=False):
    canonical_tag = (f'<link rel="canonical" href="{canonical_url}">' if canonical_url else "")
    script = f'<script src="{prefix}assets/inquiry.js"></script>' if include_inquiry_js else ""
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
{canonical_tag}
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:image" content="{BASE}/assets/logo.jpg">
<link rel="icon" href="{prefix}assets/logo.jpg">
{FONTS}
{analytics_head()}
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
{topbar(prefix)}
{body}
{footer(prefix)}
{script}
</body>
</html>
"""


def inquiry_page(audience="family"):
    is_b2b = audience == "b2b"
    title = "宮廟／同業合作詢問" if is_b2b else "家庭祭祀供品詢問"
    intro = ("提供宮廟、禮儀社、花坊與企業／社區整理批量需求；實際品項、規格與配送方式由專人確認。"
             if is_b2b else "先整理使用場合、日期、地區、品項與數量，再把完整訊息交給尊福祭祀商行確認。")
    default = "b2b" if is_b2b else "family"
    return f"""<div class="hero"><div class="wrap"><h1>{title}</h1><p>{intro}</p></div></div>
<main class="form-page"><div class="wrap">
  <div class="form-note"><strong>資料只會在你的瀏覽器整理成 LINE 訊息。</strong><br>本站不會保存姓名、電話、地址或詢問內容。</div>
  <form id="inquiry-form" class="inquiry-form" data-inquiry-form data-default-audience="{default}" data-line-url="{html.escape(LINE_URL, quote=True)}" data-line-id="{html.escape(LINE_ID, quote=True)}">
    <div class="form-grid">
      <label>詢問類型<select name="audience" required>
        <option value="family"{' selected' if default == 'family' else ''}>家庭／個人</option>
        <option value="temple"{' selected' if default == 'b2b' else ''}>宮廟</option>
        <option value="funeral">禮儀社</option><option value="florist">花坊</option><option value="business">企業／社區</option>
      </select></label>
      <label>使用場合<select name="occasion" required>
        <option value="">請選擇</option><option>神明祝壽</option><option>中元普渡</option><option>祭祖</option><option>禮儀場合</option><option>其他祭祀活動</option>
      </select></label>
      <label>預計使用日期<input type="date" name="date" required></label>
      <label>服務地區<input name="location" required placeholder="例如：嘉義市、雲林斗六"></label>
      <label>主要品項<select name="product" required>
        <option value="">請選擇</option><option>祝壽香塔／香塔</option><option>祝壽米塔／平安米塔</option><option>罐頭塔／飲料禮籃</option><option>精品紙紮</option><option>花卉擺設</option><option>尚未確定，請協助建議</option>
      </select></label>
      <label>數量或規模<input name="quantity" required placeholder="例如：1 座、10 份、宮廟法會"></label>
      <label>稱呼<input name="contact" required placeholder="方便怎麼稱呼您？"></label>
      <label>電話（選填）<input name="phone" inputmode="tel" placeholder="將放入 LINE 訊息"></label>
    </div>
    <label>其他需求或補充<textarea name="notes" rows="4" placeholder="場地、供桌、取貨或配送等補充"></textarea></label>
    <label class="consent"><input type="checkbox" name="consent" required> 我了解資料只會在本頁組成訊息，不會送到本站資料庫。</label>
    <div class="form-actions"><button type="submit">產生 LINE 詢問訊息</button><a class="secondary-button" href="{html.escape(LINE_URL, quote=True)}" target="_blank" rel="noopener" data-track="click_line">直接開啟官方 LINE</a></div>
  </form>
  <section id="message-result" class="message-result" aria-live="polite" hidden>
    <h2>你的詢問訊息</h2><p>請複製後開啟官方 LINE 傳送；送出前可再補充照片或尺寸。</p>
    <textarea id="generated-message" readonly rows="10"></textarea>
    <div class="form-actions"><button type="button" id="copy-message">複製訊息</button><a id="open-line" class="secondary-button" href="{html.escape(LINE_URL, quote=True)}" target="_blank" rel="noopener" data-track="click_line">開啟官方 LINE</a></div>
  </section>
</div></main>"""


def write_seo_files(urls):
    unique_urls = list(dict.fromkeys(urls))
    today = date.today().isoformat()
    sitemap_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in unique_urls:
        sitemap_lines.append(f"  <url><loc>{html.escape(url, quote=False)}</loc><lastmod>{today}</lastmod></url>")
    sitemap_lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap_lines) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: " + BASE + "/sitemap.xml\n", encoding="utf-8")


def main():
    by_cat = {c: [] for c in CAT_ORDER}
    total = 0
    sitemap_urls = [f"{BASE}/", f"{BASE}/inquiry.html", f"{BASE}/b2b.html"]
    for md in sorted(SRC.glob("*.md")):
        art = parse_md(md)
        if art.get("review_status", "approved") != "approved":
            print(f"  [草稿] 尚未發布，跳過: {md.stem}")
            continue
        cat_key = FILE_CAT.get(md.stem) or CATEGORY_BY_NAME.get(art.get("category", ""))
        if not cat_key:
            print(f"  [警告] 無分類對應，跳過: {md.stem}")
            continue
        art["_cat_name"] = CATS[cat_key][0]
        art["_slug"] = md.stem
        (ROOT / "posts" / f"{md.stem}.html").write_text(article_page(art, cat_key, md.stem), encoding="utf-8")
        sitemap_urls.append(f"{BASE}/posts/{md.stem}.html")
        by_cat[cat_key].append(art)
        total += 1
    print(f"  → 已生成 {total} 篇文章頁")

    secs = []
    for cat_key in CAT_ORDER:
        name, cslug, sub = CATS[cat_key]
        if not by_cat[cat_key]:
            continue
        cards = "".join(card(a, a["_slug"]) for a in by_cat[cat_key])
        secs.append(f'<div class="section-title"><span class="bar"></span>{name}'
                    f'<a class="more-link" href="{cslug}.html">看全部 →</a></div>'
                    f'<div class="section-sub">{sub}</div><div class="cards">{cards}</div>')
    hero = (f'<div class="hero"><div class="wrap">'
            f'<img src="assets/logo.jpg" alt="尊福祭祀商行" style="height:96px;width:auto;margin-bottom:14px">'
            f'<h1>{BRAND}</h1><div class="sub">{TAGLINE}</div>'
            f'<p>{SITE_DESC}</p></div></div>')
    home_body = hero + '<div class="wrap">' + "".join(secs) + cta_block() + '</div>'
    (ROOT / "index.html").write_text(page_shell(f"{BRAND}｜{TAGLINE}", SITE_DESC, home_body, canonical_url=f"{BASE}/"), encoding="utf-8")

    n = 0
    for cat_key in CAT_ORDER:
        name, cslug, sub = CATS[cat_key]
        if not by_cat[cat_key]:
            continue
        cards = "".join(card(a, a["_slug"]) for a in by_cat[cat_key])
        hero = f'<div class="hero"><div class="wrap"><h1>{name}</h1><p>{sub}</p></div></div>'
        body = hero + f'<div class="wrap"><div class="cards" style="margin-top:36px">{cards}</div>' + cta_block() + '</div>'
        (ROOT / f"{cslug}.html").write_text(page_shell(f"{name}｜{BRAND}", f"{name} — {sub}。{BRAND}", body, canonical_url=f"{BASE}/{cslug}.html"), encoding="utf-8")
        sitemap_urls.append(f"{BASE}/{cslug}.html")
        n += 1
    (ROOT / "inquiry.html").write_text(page_shell("家庭祭祀供品詢問｜" + BRAND, "整理祭祀日期、場合、品項、數量與地區，再透過官方 LINE 詢問。", inquiry_page("family"), canonical_url=f"{BASE}/inquiry.html", include_inquiry_js=True), encoding="utf-8")
    (ROOT / "b2b.html").write_text(page_shell("宮廟與同業合作詢問｜" + BRAND, "宮廟、禮儀社、花坊與企業／社區批量供品合作詢問入口。", inquiry_page("b2b"), canonical_url=f"{BASE}/b2b.html", include_inquiry_js=True), encoding="utf-8")
    print(f"  → 已生成 首頁 + {n} 個分類索引頁 + 2 個詢問入口")
    write_seo_files(sitemap_urls)
    print("  → 已生成 robots.txt + sitemap.xml")
    print("完成。")


if __name__ == "__main__":
    main()
