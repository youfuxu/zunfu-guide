from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

from tools.check_public_site import check_site


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_BASE = "https://zun-fu.com"


class SiteBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "build.py"], cwd=ROOT, check=True, capture_output=True, text=True)

    def test_core_entrypoints_exist(self):
        for name in ("index.html", "inquiry.html", "b2b.html", "rili.html", "zhushou.html", "zhongyuan.html", "miaohui.html", "liyi.html"):
            self.assertTrue((ROOT / name).exists(), name)

    def test_existing_article_count_and_canonical(self):
        posts = sorted((ROOT / "posts").glob("*.html"))
        self.assertEqual(len(posts), 13)
        for path in posts:
            html = path.read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r'<link rel="canonical" href="[^"]+">', html)), 1, path.name)
            self.assertIn(EXPECTED_BASE + "/posts/", html)
            self.assertIn('data-track="start_inquiry"', html)

    def test_inquiry_is_client_only_and_has_required_fields(self):
        html = (ROOT / "inquiry.html").read_text(encoding="utf-8")
        for field in ("audience", "occasion", "date", "location", "product", "quantity", "contact", "phone", "notes", "consent"):
            self.assertIn(f'name="{field}"', html)
        self.assertIn("本站不會保存", html)
        self.assertIn('data-line-id="@269ogrwo"', html)
        self.assertIn('aria-live="polite"', html)
        self.assertIn('track("generate_line_message")', (ROOT / "assets" / "inquiry.js").read_text(encoding="utf-8"))
        self.assertNotIn("fetch(", html)

    def test_sitemap_uses_production_base(self):
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        self.assertNotIn("youfuxu.github.io", sitemap)
        self.assertIn(EXPECTED_BASE + "/inquiry.html", sitemap)
        self.assertIn(EXPECTED_BASE + "/b2b.html", sitemap)

    def test_analytics_script_has_no_form_payload(self):
        script = (ROOT / "assets" / "inquiry.js").read_text(encoding="utf-8")
        self.assertIn('track("generate_line_message")', script)
        self.assertIn('track("view_product")', script)
        self.assertIn('track("submit_b2b_inquiry")', script)
        self.assertIn("https://line.me/R/oaMessage/", script)
        self.assertIn("encodeURIComponent(message)", script)
        self.assertIn('window.open(officialAccountMessageUrl(messageBox.value)', script)
        self.assertNotIn("openLine.href = officialAccountMessageUrl", script)
        self.assertIn('family: "家庭／個人"', script)
        self.assertNotIn('track("' + '" + value(', script)
        self.assertNotIn("fetch(", script)

    def test_public_export_excludes_sources_and_private_form_data(self):
        subprocess.run([sys.executable, "tools/export_site.py"], cwd=ROOT, check=True, capture_output=True, text=True)
        public = ROOT / "_site"
        for name in ("index.html", "inquiry.html", "b2b.html", "sitemap.xml", "robots.txt", ".nojekyll"):
            self.assertTrue((public / name).exists(), name)
        for name in ("content", "data", "tests", "tools", ".github"):
            self.assertFalse((public / name).exists(), name)
        self.assertEqual(check_site(public), [])


if __name__ == "__main__":
    unittest.main()
