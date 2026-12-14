import unittest

from radar_contract import report_block
from report import render_block


class VisualLayoutsTest(unittest.TestCase):
    def test_explicit_layouts_keep_headers_and_cells_without_named_sections(self):
        for layout, columns in [("metrics", 3), ("facts", 2), ("flow", 1), ("flow", 3),
                                ("compare", 2), ("picks", 3), ("timeline", 3),
                                ("architecture", 2), ("decision", 4)]:
            with self.subTest(layout=layout, columns=columns):
                headers = [f"字段{i}" for i in range(columns)]
                row = [[f"文字{i}"] for i in range(columns)]
                if layout == "picks":
                    row[0] = [{"label": "文字0", "url": "https://github.com/org/example"}]
                block = {"type": "table", "layout": layout, "headers": headers, "rows": [row]}
                report_block(block)
                html = render_block(block, {})
                for i in range(columns):
                    self.assertIn(headers[i], html)
                    self.assertIn(f"文字{i}", html)
                if layout == "picks":
                    self.assertIn("https://github.com/org/example", html)
                if layout == "decision":
                    self.assertIn('data-group="文字1"', html)

    def test_unsupported_layouts_cannot_inject_code_or_drop_cells(self):
        base = {"type": "table", "headers": ["左", "右"], "rows": [[["甲"], ["乙"]]]}
        for block in [{**base, "layout": "metrics", "rows": base["rows"] * 2},
                      {**base, "layout": "picks"}, {**base, "layout": "flow", "css": "color:red"},
                      {**base, "layout": "script"}, {**base, "layout": []},
                      {"type": "list", "layout": "flow", "items": [["甲"]]},
                      {"type": "paragraph", "layout": "caption", "spans": ["<img>"]}]:
            with self.subTest(block=block), self.assertRaises(ValueError):
                report_block(block)

    def test_lists_and_notes_have_independent_layouts(self):
        for name, tag in [("steps", "<ol"), ("checklist", 'type="checkbox"'),
                          ("caption", 'class="caption"'), ("callout", 'class="callout"')]:
            block = {"type": "list", "items": [["条目"]]} if name in ("steps", "checklist") else {
                "type": "paragraph", "spans": ["条目"]}
            block["layout"] = name
            report_block(block)
            rendered = render_block(block, {})
            self.assertIn(tag, rendered)
            self.assertIn("条目", rendered)
