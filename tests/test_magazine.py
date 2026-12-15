import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from build import BASE, adjacent_issues, build, opening
from artwork import cover_name, covers


def issue(edition, day):
    return {"id": f"{edition}-{day}", "scheduled_for": day,
            "title": "产品 & 工程", "edition": edition}


class MagazineTests(unittest.TestCase):
    def test_latest_link_and_adjacent_issues_follow_the_same_order(self):
        issues = [issue("weekly", "2026-12-10"), issue("monthly", "2026-12-06"),
                  issue("weekly", "2026-12-03")]
        self.assertNotIn("阅读最新一期", opening([]))
        self.assertIn(f'{BASE}/issues/weekly-2026-12-10/', opening(issues))
        self.assertEqual(adjacent_issues(issues[:1], 0), "")
        for index in range(len(issues)):
            links = adjacent_issues(issues, index)
            self.assertEqual(links.count("<a "), 2)
            self.assertIn("产品 &amp; 工程", links)
            self.assertEqual(f"{BASE}/archive/" in links, index in (0, 2))
            for other, doc in enumerate(issues):
                self.assertEqual(doc["id"] in links, abs(index - other) == 1)

    def test_artwork_is_local_and_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build(root)
            assets = root / "dist/assets"
            for name in ["radar", "landscape", "landscape-small", *covers()]:
                svg = ElementTree.parse(assets / f"{name}.svg")
                for node in svg.iter():
                    self.assertNotIn(node.tag.split("}")[-1], {"script", "image", "foreignObject"})
            for edition in ["weekly", "monthly"]:
                for day in range(1, 31):
                    key = cover_name(issue(edition, f"2026-11-{day:02d}"))
                    self.assertTrue((assets / f"{key}.svg").is_file())
