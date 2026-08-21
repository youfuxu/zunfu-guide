from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools.generate_draft import find_event, skeleton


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
            self.assertTrue(path.is_file())


if __name__ == "__main__":
    unittest.main()
