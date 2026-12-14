"""Strict, dependency-free public content boundary. No model-produced code is executed."""
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

ISSUE_KEYS = {"schema_version", "id", "edition", "scheduled_for", "observed_at", "title", "summary", "baseline_note", "projects"}
PROJECT_KEYS = {"repository_id", "full_name", "url", "category", "summary", "why", "audience", "limitations", "try_it", "license_spdx", "stats", "sources", "claims"}
SECRET = re.compile(r"(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]+|-----BEGIN .*PRIVATE KEY-----|PRIVATE_CANARY|personal_notes|api_key\s*[:=])", re.I)
UNSAFE = re.compile(r"[<>]|(?:javascript|data|file|vbscript):|\x00", re.I)
ISSUE_ID = r"(?:weekly|monthly)-\d{4}-\d{2}-\d{2}"


def exact(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError("Public object has missing or unexpected fields")


def text(value, max_length=12000):
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise ValueError("Invalid public text")
    if SECRET.search(value) or UNSAFE.search(value):
        raise ValueError("Sensitive or executable content rejected")


def safe_url(value):
    text(value, 2048)
    p = urlsplit(value)
    if p.scheme != "https" or p.hostname != "github.com" or p.username or p.password or p.port not in (None, 443):
        raise ValueError("Public sources must use canonical GitHub HTTPS URLs")
    return value


def timestamp(value):
    text(value, 64)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None: raise ValueError("Timestamp needs timezone")


def text_list(items):
    if type(items) is not list or not 1 <= len(items) <= 12: raise ValueError("Invalid public list")
    for value in items: text(value)


def validate_project(p):
    exact(p, PROJECT_KEYS)
    if type(p["repository_id"]) is not int or p["repository_id"] <= 0: raise ValueError("Invalid repository ID")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", p["full_name"]): raise ValueError("Invalid repository name")
    if p["url"] != "https://github.com/" + p["full_name"]: raise ValueError("Repository URL mismatch")
    if p["category"] not in {"product", "engineering", "life", "knowledge"}: raise ValueError("Invalid category")
    for k in ["summary", "why", "audience"]: text(p[k])
    for k in ["limitations", "try_it"]: text_list(p[k])
    if p["license_spdx"] is not None: text(p["license_spdx"], 128)
    exact(p["stats"], {"stars_total", "observed_at"})
    if type(p["stats"]["stars_total"]) is not int or p["stats"]["stars_total"] < 0: raise ValueError("Invalid stars")
    timestamp(p["stats"]["observed_at"])
    if type(p["sources"]) is not list or not 2 <= len(p["sources"]) <= 8: raise ValueError("At least two evidence records required")
    ids = set()
    for s in p["sources"]:
        exact(s, {"id", "url", "excerpt"}); text(s["id"], 64); safe_url(s["url"]); text(s["excerpt"], 3000)
        if s["id"] in ids: raise ValueError("Duplicate evidence ID")
        ids.add(s["id"])
    if type(p["claims"]) is not list or not 1 <= len(p["claims"]) <= 12: raise ValueError("Missing claims")
    for c in p["claims"]:
        exact(c, {"text", "evidence_ids"}); text(c["text"]); text_list(c["evidence_ids"])
        if not set(c["evidence_ids"]) <= ids: raise ValueError("Unresolved evidence")


def report_link(link):
    exact(link, {"label", "url"})
    text(link["label"], 300)
    text(link["url"], 2048)
    parsed = urlsplit(link["url"])
    archived_snapshot = (
        parsed.hostname == "ageshio.dev"
        and re.fullmatch(r"/archive/\d{4}-\d{2}-\d{2}/", parsed.path)
        and not parsed.query
        and parsed.fragment in {"", "daily", "weekly"}
    )
    hindsight_snapshot = link["url"] == "https://gitnova.dev/en/r/hindsightai/hindsight"
    if (parsed.scheme != "https"
            or not (parsed.hostname in {"github.com", "githubtrending.today"}
                    or archived_snapshot or hindsight_snapshot)
            or parsed.username or parsed.password or parsed.port not in (None, 443)
            or any(c.isspace() or c == chr(92) for c in link["url"])):
        raise ValueError("Invalid report source URL")


def spans(values):
    if type(values) is not list or not 1 <= len(values) <= 50:
        raise ValueError("Invalid inline report content")
    for value in values:
        if isinstance(value, str):
            text(value)
        else:
            report_link(value)


# Layout is a closed vocabulary. Every figure remains a readable table or list
# for consumers such as the Markdown delivery and the independent reviewer.
TABLE_LAYOUTS = {
    # name: (minimum columns, maximum columns, maximum rows)
    "metrics": (2, 4, 1),
    "facts": (2, 2, 12),
    "picks": (3, 3, 8),
    "flow": (1, 3, 10),
    "architecture": (2, 2, 8),
    "timeline": (2, 3, 16),
    "compare": (2, 3, 10),
    "decision": (3, 8, 50),
}


def layout_fields(block, fields, allowed):
    if "layout" in block:
        if not isinstance(block["layout"], str) or block["layout"] not in allowed:
            raise ValueError("Unsupported report layout")
        fields = fields | {"layout"}
    exact(block, fields)


def report_block(block):
    if not isinstance(block, dict):
        raise ValueError("Invalid report block")
    kind = block.get("type")
    if kind in ("paragraph", "heading"):
        layout_fields(block, {"type", "spans"}, {"caption", "callout"} if kind == "paragraph" else set())
        spans(block["spans"])
    elif kind == "list":
        layout_fields(block, {"type", "items"}, {"checklist", "steps"})
        if type(block["items"]) is not list or not 1 <= len(block["items"]) <= 30:
            raise ValueError("Invalid report list")
        for item in block["items"]:
            spans(item)
    elif kind == "chart":
        exact(block, {"type", "title", "unit", "source", "points"})
        text(block["title"], 300)
        text(block["unit"], 80)
        report_link(block["source"])
        points = block["points"]
        if type(points) is not list or not 1 <= len(points) <= 30:
            raise ValueError("Invalid chart length")
        labels = set()
        for point in points:
            exact(point, {"label", "value"})
            text(point["label"], 160)
            if point["label"] in labels or type(point["value"]) is not int or not 0 <= point["value"] <= 10**12:
                raise ValueError("Invalid chart point")
            labels.add(point["label"])
    elif kind == "table":
        layout_fields(block, {"type", "headers", "rows"}, TABLE_LAYOUTS)
        headers = block["headers"]
        if type(headers) is not list or not 1 <= len(headers) <= 8:
            raise ValueError("Invalid report table headers")
        for header in headers:
            text(header, 150)
        if type(block["rows"]) is not list or not 1 <= len(block["rows"]) <= 50:
            raise ValueError("Invalid report table length")
        layout = block.get("layout")
        if layout:
            minimum, maximum, limit = TABLE_LAYOUTS[layout]
            if not minimum <= len(headers) <= maximum or len(block["rows"]) > limit:
                raise ValueError("Table dimensions do not match the selected layout")
        for row in block["rows"]:
            if type(row) is not list or len(row) != len(headers):
                raise ValueError("Report table row does not match headers")
            for cell in row:
                spans(cell)
            if layout == "decision" and (len(row[1]) != 1 or not isinstance(row[1][0], str)
                                         or len(row[1][0]) > 24):
                raise ValueError("Expected a short, plain category in column two")
            if layout == "picks" and (len(row[0]) != 1 or not isinstance(row[0][0], dict)):
                raise ValueError("Expected a linked project name in column one")
    else:
        raise ValueError("Unsupported report block")


def validate_report_sections(sections):
    if type(sections) is not list or not 1 <= len(sections) <= 25:
        raise ValueError("Invalid report sections")
    for section in sections:
        exact(section, {"title", "blocks"})
        text(section["title"], 250)
        if type(section["blocks"]) is not list or not 1 <= len(section["blocks"]) <= 80:
            raise ValueError("Invalid report section length")
        for block in section["blocks"]:
            report_block(block)


def validate_issue(d):
    if type(d) is not dict or type(d.get("schema_version")) is not int or d["schema_version"] not in (1, 2):
        raise ValueError("Unsupported schema")
    editorial = d["schema_version"] == 2
    exact(d, (ISSUE_KEYS - {"projects"}) | {"sections"} if editorial else ISSUE_KEYS)
    if d["edition"] not in {"weekly", "monthly"}: raise ValueError("Invalid edition")
    date.fromisoformat(d["scheduled_for"])
    if d["id"] != d["edition"] + "-" + d["scheduled_for"]: raise ValueError("Issue identity mismatch")
    timestamp(d["observed_at"])
    for k in ["title", "summary", "baseline_note"]: text(d[k])
    if editorial:
        if len(canonical(d)) > 500000: raise ValueError("Issue too large")
        validate_report_sections(d["sections"])
        return d
    if type(d["projects"]) is not list or not 1 <= len(d["projects"]) <= 10: raise ValueError("Invalid project count")
    ids = set()
    for p in d["projects"]:
        validate_project(p)
        if p["repository_id"] in ids: raise ValueError("Duplicate project")
        ids.add(p["repository_id"])
    if len(json.dumps(d).encode()) > 500000: raise ValueError("Issue too large")
    return d


def validate_path(path):
    if not isinstance(path, str) or not re.fullmatch(r"content/(?:issues|manifests)/" + ISSUE_ID + r"\.json", path):
        raise ValueError("Export path outside public allowlist")
    return path


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def digest(data): return hashlib.sha256(data).hexdigest()


def validate_tree(root):
    root = Path(root)
    issues = []
    for path in sorted((root / "content").rglob("*")):
        if path.is_symlink(): raise ValueError("Public symlink rejected")
        if not path.is_file(): continue
        rel = path.relative_to(root).as_posix(); validate_path(rel)
        if path.stat().st_size > 500000: raise ValueError("Oversized file")
        d = json.loads(path.read_text())
        if "/issues/" in rel:
            validate_issue(d)
            if path.stem != d["id"]: raise ValueError("Filename mismatch")
            m = root / "content/manifests" / path.name
            if not m.exists(): raise ValueError("Missing manifest")
            manifest = json.loads(m.read_text())
            exact(manifest, {"schema_version", "issue_id", "files"})
            if manifest["schema_version"] != 1 or manifest["issue_id"] != d["id"] or manifest["files"] != {rel: digest(path.read_bytes())}:
                raise ValueError("Manifest digest mismatch")
            issues.append(d)
        else:
            if not (root / "content/issues" / path.name).exists(): raise ValueError("Orphan manifest")
    return sorted(issues, key=lambda x: x["scheduled_for"], reverse=True)
