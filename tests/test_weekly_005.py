"""Keep the article's two ranking conventions and its interactive content intact."""
import json
import unittest
from pathlib import Path

from radar_contract import validate_issue
from report import render_report, render_block


class Weekly005Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "content/issues/weekly-2026-11-26.json"
        cls.doc = validate_issue(json.loads(path.read_text()))
        cls.page = render_report(cls.doc)

    def test_rank_and_growth_are_distinct(self):
        charts = [b for s in self.doc["sections"] for b in s["blocks"] if b["type"] == "chart"]
        self.assertEqual(sum(item["value"] for item in charts[0]["points"]), 13)
        self.assertEqual(len(charts[1]["points"]), 13)
        self.assertEqual(charts[1]["points"][0], {"label": "Last30Days", "value": 5369})
        self.assertIn("Weekly #5 · 七日新增 5,369 Star", self.page)
        self.assertIn('class="distribution"', self.page)
        self.assertIn('class="panel periods"', self.page)
        self.assertEqual(self.page.count("<meter "), 13 + 2 * 5)

    def test_comparison_and_lab(self):
        for group, count in [("教育知识", 2), ("AI 工程", 4), ("生活", 2)]:
            self.assertEqual(self.page.count(f'data-group="{group}"'), count)
        for text in ["测量理解边界", "Persistent Knowledge Graph", "AG-UI Protocol",
                     "Apache-2.0 核心¹", "60 分钟", "45 分钟", "30 分钟"]:
            self.assertIn(text, self.page)
        self.assertEqual(self.page.count('type="checkbox"'), 3)
        self.assertIn('class="panel filmstrip"', self.page)

    def test_non_numeric_periods_preserve_the_table(self):
        block = {"type": "table", "headers": ["项目", "11 月 18 日", "11 月 25 日"],
                 "rows": [[["项目甲"], ["未知"], ["20"]]]}
        html = render_block(block, {})
        self.assertIn("<table>", html)
        self.assertIn("未知", html)
        self.assertNotIn("<meter", html)
