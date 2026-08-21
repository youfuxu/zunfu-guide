from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools.generate_draft import find_event, skeleton
from tools.validate_content import validate_draft


class DraftGeneratorTests(unittest.TestCase):
    def test_next_event_uses_four_to_eight_week_window(self):
        event = find_event("next", date(2026, 8, 21))
        self.assertIsNotNone(event)
        self.assertEqual(event["id"], "mid-autumn-2026")

    def test_deterministic_draft_stays_unpublished(self):
        event = find_event("zhongyuan-2026")
        draft = skeleton("test-draft", "測試草稿", event["category"], event, "family")
        self.assertIn("review_status: draft", draft)
        self.assertNotIn("review_status: approved", draft)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "draft.md"
            path.write_text(draft, encoding="utf-8")
            self.assertEqual(validate_draft(path), [])

    def test_draft_validator_blocks_unknown_facts_and_price(self):
        event = find_event("zhongyuan-2026")
        draft = skeleton("bad-draft", "測試草稿", event["category"], event, "family")
        draft = draft.replace('service_areas: ["嘉義", "雲林", "台南", "彰化", "高雄", "屏東"]', 'service_areas: ["台北"]')
        draft += "\n可服務台北，售價 8,800 元，保證送達。\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.md"
            path.write_text(draft, encoding="utf-8")
            failures = "\n".join(validate_draft(path))
        self.assertIn("未知服務區域 台北", failures)
        self.assertIn("內文提及未知服務區域 台北", failures)
        self.assertIn("公開價格", failures)
        self.assertIn("配送保證", failures)


if __name__ == "__main__":
    unittest.main()
