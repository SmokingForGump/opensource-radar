import copy
import tempfile
import unittest
from pathlib import Path

from build import build, render_report
from radar_contract import canonical, digest, validate_issue


def report():
    return {
        "schema_version": 2, "id": "weekly-2026-11-19", "edition": "weekly",
        "scheduled_for": "2026-11-19", "observed_at": "2026-11-18T06:57:00Z",
        "title": "本期精选", "summary": "编辑导语",
        "baseline_note": "滚动七天，同一份快照。",
        "sections": [{"title": "热度与项目", "blocks": [
            {"type": "paragraph", "spans": ["证据见", {"label": "仓库", "url": "https://github.com/org/example"}]},
            {"type": "chart", "title": "七日新增 Star", "unit": "Star",
             "source": {"label": "周榜快照", "url": "https://githubtrending.today/weekly/"},
             "points": [{"label": "Example", "value": 7015}, {"label": "Runner", "value": 0}]},
            {"type": "table", "headers": ["项目", "观察"], "rows": [
                [[{"label": "Example", "url": "https://github.com/org/example"}], ["值得持续追踪"]]]},
        ]}],
    }


class ReportIssueTest(unittest.TestCase):
    def test_same_report_renders_sections_figures_links_and_hash(self):
        doc = report()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = "content/issues/" + doc["id"] + ".json"
            issue = root / relative
            manifest = root / "content/manifests" / issue.name
            issue.parent.mkdir(parents=True)
            manifest.parent.mkdir(parents=True)
            issue.write_bytes(canonical(doc))
            sha = digest(issue.read_bytes())
            manifest.write_bytes(canonical({"schema_version": 1, "issue_id": doc["id"], "files": {relative: sha}}))
            build(root)
            page = (root / "dist/issues" / doc["id"] / "index.html").read_text()
            home = (root / "dist/index.html").read_text()
            self.assertIn('class="wordmark" href="/opensource-radar/"', page)
            self.assertIn('class="issue-row"', home)
            self.assertIn(f'href="/opensource-radar/issues/{doc["id"]}/">{doc["title"]}</a>', home)
            self.assertIn('href="/opensource-radar/archive/"', home)
            self.assertNotIn('class="reader"', home)
            self.assertNotIn('radar-content-sha256', home)
            self.assertNotIn('assets/reader.js', home)
            self.assertIn('class="reader"', page)
            for text in ("编辑导语", "7,015", "值得持续追踪", "<meter", "https://githubtrending.today/weekly/", sha):
                self.assertIn(text, page)

    def test_monthly_reader_uses_the_same_blocks_and_keeps_links(self):
        doc = report()
        doc.update(edition="monthly", id="monthly-2026-12-06", scheduled_for="2026-12-06")
        doc["sections"] = [
            {"title": "编者导读", "blocks": [
                {"type": "paragraph", "spans": ["月榜样本 16 · 精选项目 6 · 优先体验 2"]},
                {"type": "paragraph", "spans": ["**本期重点** 与使用限制。"]},
            ]},
            {"title": "方案对比", "blocks": [
                {"type": "table", "headers": ["原有流程", "新流程"],
                 "rows": [[["人工录入"], ["批量导入"]], [["校对"], ["抽查"]]]},
                {"type": "table", "headers": ["项目", "分类", "建议"],
                 "rows": [[[{"label": "Example", "url": "https://github.com/org/example"}],
                           ["知识"], ["试用"]]]},
            ]},
            {"title": "探索实验", "blocks": [
                {"type": "list", "items": [["录入。观察耗时。"]]},
            ]},
        ]
        validate_issue(doc)
        page = render_report(doc)
        for value in ("MONTHLY", "<dt>月榜样本</dt><dd>16</dd>", "<strong>本期重点</strong>",
                      'class="panel flow"', 'data-group="知识"', "https://github.com/org/example",
                      'type="checkbox"', "观察耗时。"):
            self.assertIn(value, page)

    def test_partial_widgets_fall_back_to_the_approved_text(self):
        doc = report()
        doc["sections"][0]["blocks"] = [
            {"type": "paragraph", "spans": ["采集时间 尚未核实"]},
            {"type": "paragraph", "spans": ["保留说明"]},
            {"type": "heading", "spans": ["未完成的分组"]},
        ]
        page = render_report(doc)
        for value in ("尚未核实", "保留说明", "未完成的分组"):
            self.assertIn(value, page)

    def test_malformed_or_unsafe_blocks_are_rejected(self):
        doc = report()
        for key, value in (("url", "https://github.com@evil.example/"), ("label", "<script>")):
            bad = copy.deepcopy(doc)
            bad["sections"][0]["blocks"][0]["spans"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_issue(bad)
        bad = copy.deepcopy(doc)
        bad["sections"][0]["blocks"][2]["rows"][0].pop()
        with self.assertRaises(ValueError):
            validate_issue(bad)

    def test_historical_snapshot_links_are_limited_to_dated_archives(self):
        doc = report()
        source = doc["sections"][0]["blocks"][1]["source"]
        for url in (
            "https://ageshio.dev/archive/2026-11-18/#weekly",
            "https://ageshio.dev/archive/2026-12-09/#daily",
            "https://gitnova.dev/en/r/hindsightai/hindsight",
        ):
            source["url"] = url
            validate_issue(doc)
        for url in (
            "https://ageshio.dev/",
            "https://ageshio.dev/archive/2026-11-18/?redirect=example",
            "https://gitnova.dev/en/r/other/project",
            "https://gitnova.dev/en/r/hindsightai/hindsight?redirect=example",
        ):
            source["url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_issue(doc)


if __name__ == "__main__":
    unittest.main()
