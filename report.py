"""Render the approved v2 blocks as a long-form, progressively enhanced report."""
import re
from html import escape as e


def plain(block):
    values = block.get("spans", [])
    return values[0] if len(values) == 1 and isinstance(values[0], str) else ""


def rich_text(text, names=()):
    # Only insert markup around escaped, literal strings. No raw Markdown or HTML.
    tokens = [re.escape(name) for name in names if name]
    tokens.extend([r"`[^`\n]+`", r"\*\*[^*\n]+\*\*"])
    parts = re.split("(" + "|".join(tokens) + ")", text)
    result = []
    for i, part in enumerate(parts):
        if i % 2 == 0:
            result.append(e(part))
        elif part.startswith("`"):
            result.append(f"<code>{e(part[1:-1])}</code>")
        else:
            result.append(f"<strong>{e(part.strip('*'))}</strong>")
    return "".join(result)


def spans(values, names=()):
    return "".join(rich_text(v, names) if isinstance(v, str) else
                   f'<a href="{e(v["url"])}" rel="noopener noreferrer">{e(v["label"])}</a>'
                   for v in values)


def link_row(block):
    values = block.get("spans", [])
    return (block["type"] == "paragraph" and any(isinstance(x, dict) for x in values)
            and all(isinstance(x, dict) or not x.strip(" ·、|/") for x in values))


def metrics(text):
    pairs = [re.fullmatch(r"(.{1,16}?)\s+([+＃#]?[\d,]+(?:\.\d+)?%?)", s.strip())
             for s in text.split("·")]
    if 2 <= len(pairs) <= 4 and all(pairs):
        return stat_row([(m[1], m[2]) for m in pairs])
    return ""


def stat_row(pairs):
    items = "".join(f'<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>' for label, value in pairs)
    return f'<dl class="stats">{items}</dl>'


def distribution(points):
    """Generate only geometric primitives. The adjacent legend carries all values."""
    total = sum(p["value"] for p in points)
    palette = ("#5899f5", "#6bc683", "#ee905c", "#f5d463", "#b597ed", "#f08cbb")
    offset = 0
    arcs, labels = [], []
    for point, color in zip(points, palette):
        name, value = e(point["label"]), point["value"]
        size = 100 * value / total
        arcs.append(f'<circle cx="60" cy="60" r="44" pathLength="100" fill="none" '
                    f'stroke="{color}" stroke-width="28" stroke-dasharray="{size:.6f} 100" '
                    f'stroke-dashoffset="{-offset:.6f}" transform="rotate(-90 60 60)">'
                    f'<title>{name} · {value}</title></circle>')
        offset += size
        labels.append(f'<div><dt><svg width="10" height="10" aria-hidden="true">'
                      f'<circle cx="5" cy="5" r="5" fill="{color}"/></svg>{name}</dt><dd>{value}</dd></div>')
    return ('<div class="distribution"><svg aria-hidden="true" viewBox="0 0 120 120">'
            + "".join(arcs) + f'<text x="60" y="67" text-anchor="middle">{total}</text></svg>'
            + '<dl>' + "".join(labels) + '</dl></div>')


def period_bars(block):
    """Use a common scale only for a complete pair of dated count columns."""
    headers, rows = block["headers"], block["rows"]
    if (len(headers) != 3 or headers[0] != "项目"
            or not all(re.fullmatch(r"[0-9]{1,2} 月 [0-9]{1,2} 日", h) for h in headers[1:])
            or not all(len(cell) == 1 and isinstance(cell[0], str) and re.fullmatch(r"[0-9]{1,13}", cell[0])
                       for row in rows for cell in row[1:])):
        return ""
    top = max(1, *(int(cell[0]) for row in rows for cell in row[1:]))
    bars = []
    for row in rows:
        pair = []
        for label, cell in zip(headers[1:], row[1:]):
            value = int(cell[0])
            pair.append(f'<div><small>{e(label)}</small><meter aria-hidden="true" '
                        f'max="{top}" value="{value}"></meter><b>{value:,}</b></div>')
        bars.append(f'<li><strong>{spans(row[0])}</strong>{"".join(pair)}</li>')
    return f'<figure class="panel periods" aria-label="{e("、".join(headers))}"><ol>{"".join(bars)}</ol></figure>'


def clip_figure(caption):
    frames = "".join(f'<rect x="{14+46*i}" y="20" width="40" height="54" rx="4" '
                     f'fill="{("#d1d6de", "#bfc6d0", "#aeb7c4")[i%3]}"/>' for i in range(12))
    clips = "".join(f'<g transform="translate({x} 130)"><rect width="94" height="110" rx="9" '
                    'fill="#e7eaee" stroke="#a9b3bf" stroke-width="1.5"/>'
                    '<circle cx="47" cy="39" r="19" fill="#b2bbc6"/>'
                    '<path d="M16 76h62" stroke="#40a29c" stroke-width="7" stroke-linecap="round"/>'
                    '<path d="M24 88h46" stroke="#abb4c0" stroke-width="5" stroke-linecap="round"/></g>'
                    for x in (127, 358))
    return ('<figure class="panel filmstrip"><svg viewBox="0 0 574 260" aria-hidden="true">'
            '<rect x="5" y="10" width="564" height="74" rx="9" fill="#e7eaee"/>'
            + frames + '<g fill="none" stroke="#129387" stroke-width="4">'
            '<rect x="103" y="10" width="92" height="74" rx="6"/>'
            '<rect x="379" y="10" width="138" height="74" rx="6"/>'
            '<path d="M149 86L174 130M448 86L405 130" stroke-width="2" stroke-dasharray="5 5"/></g>'
            + clips + f'</svg><figcaption>{e(caption)}</figcaption></figure>')


def chart(block):
    maximum = max(1, *(p["value"] for p in block["points"]))
    rows = []
    for point in block["points"]:
        value = point["value"]
        label = re.sub(r"^(#\d+) ", r'<small>\1</small> ', e(point["label"]))
        prefix = "+" if block["unit"] == "Star" and point["label"].startswith("#") else ""
        rows.append(f'<li><span>{label}</span><b>{prefix}{value:,}</b>'
                    f'<meter aria-hidden="true" value="{value}" max="{maximum}"></meter></li>')
    if (block["unit"] == "仓库数量" and "主题分布" in block["title"]
            and 2 <= len(rows) <= 6 and all(p["value"] for p in block["points"])):
        graphic = distribution(block["points"])
    else:
        style = ' class="rank-bars"' if block["unit"] == "七日新增 Star" else ""
        graphic = f'<ol{style}>{"".join(rows)}</ol>'
    return (f'<figure class="panel chart"><figcaption>{e(block["title"])}'
            f'<small>{e(block["unit"])}</small></figcaption>{graphic}'
            f'<p class="caption">数据来源 · {spans([block["source"]])}</p></figure>')


def visual_table(block):
    """Keep column labels and every cell available in the enhanced rendering."""
    layout = block["layout"]
    headers = [e(h) for h in block["headers"]]
    rows = [[spans(cell) for cell in row] for row in block["rows"]]
    if layout == "metrics":
        items = "".join(f"<div><dt>{key}</dt><dd>{value}</dd></div>"
                        for key, value in zip(headers, rows[0]))
        return f'<dl class="stats">{items}</dl>'
    if layout in {"flow", "compare"}:
        columns = []
        for n, header in enumerate(headers):
            items = "".join(f"<li>{row[n]}</li>" for row in rows)
            columns.append(f"<div><b>{header}</b><ol>{items}</ol></div>")
        width = "" if len(headers) == 2 else f" cols-{len(headers)}"
        return f'<div class="panel {layout}{width}">{"".join(columns)}</div>'

    legend = '<div class="legend">' + " · ".join(headers) + '</div>'
    if layout == "architecture" and (headers == ["学习阶段", "学习机制"] or
                                     (headers == ["交互层", "双向通信"] and len(rows) == 3
                                      and rows[1][1] == "↕")):
        mode = "exchange" if headers[1] == "双向通信" else "pathway"
        steps = "".join(f'<li><b>{name}</b><span>{note}</span></li>' for name, note in rows)
        return f'<figure class="panel {mode}">{legend}<ol>{steps}</ol></figure>'
    if layout == "picks":
        picks = []
        for name, note, description in rows:
            picks.append(f'<div class="pick">{icon(pick_symbol(note))}<div><h3>{name}</h3>'
                         f'<p class="caption">{note}</p><p>{description}</p></div></div>')
        return f'<div class="picks">{legend}{"".join(picks)}</div>'
    if layout == "facts":
        items = "".join(f"<div><dt>{key}</dt><dd>{value}</dd></div>" for key, value in rows)
        return f'<div class="panel snapshot">{legend}<dl>{items}</dl></div>'

    items = []
    for label, value, *details in rows:
        extra = f'<small>{details[0]}</small>' if details else ""
        items.append(f'<li><b>{label}</b><div>{value}{extra}</div></li>')
    return f'<figure class="panel {layout}">{legend}<ol>{"".join(items)}</ol></figure>'


def table(block, categories):
    headers = block["headers"]
    layout = block.get("layout")
    if not layout:
        graph = period_bars(block)
        if graph:
            return graph
    if layout and layout != "decision":
        return visual_table(block)
    if not layout and len(headers) == 2 and (headers == ["传统文档 RAG", "Agent 长期记忆"]
                                            or all(h.endswith("流程") for h in headers)):
        return visual_table({**block, "layout": "flow"})
    if layout == "decision" and headers == ["项目", "分类", "用途", "榜单", "门槛", "许可证"]:
        # Fold license text under each repository to leave room on narrow screens.
        entries = []
        for name, group, role, rank, level, license_text in block["rows"]:
            entries.append(f'<tr data-group="{e(group[0])}"><td>{spans(name)}'
                           f'<small>{spans(license_text)}</small></td><td>{spans(role)}</td>'
                           f'<td>{spans(rank)}</td><td>{spans(level)}</td></tr>')
        return ('<div class="comparison"><div class="report-table shortlist" role="region" '
                'aria-label="项目及许可证、用途、榜单、门槛" tabindex="0"><table><thead><tr>'
                '<th scope="col">项目</th><th scope="col">用途</th><th scope="col">榜单</th>'
                '<th scope="col">门槛</th></tr></thead><tbody>' + "".join(entries) + '</tbody></table></div></div>')
    rows = []
    decision = "项目" in headers and "建议" in headers
    for row in block["rows"]:
        group = ""
        if layout == "decision":
            group = row[1][0]
        elif decision:
            if "分类" in headers:
                group = "".join(v for v in row[headers.index("分类")] if isinstance(v, str))
            else:
                group = next((categories.get(v["url"], "") for v in row[headers.index("项目")]
                              if isinstance(v, dict)), "")
        cells = "".join(f'<td>{spans(cell)}</td>' for cell in row)
        rows.append(f'<tr data-group="{e(group)}">{cells}</tr>')
    titles = "".join(f'<th scope="col">{e(h)}</th>' for h in headers)
    return (f'<div class="comparison"><div class="report-table" role="region" '
            f'aria-label="{e("、".join(headers))}" tabindex="0"><table>'
            f'<thead><tr>{titles}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></div>')


def lab(block):
    tasks = []
    for item in block["items"]:
        body = spans(item)
        if len(item) == 1 and isinstance(item[0], str):
            title, split, detail = item[0].partition("。")
            if split and detail:
                body = f"<strong>{rich_text(title)}。</strong>{rich_text(detail)}"
        tasks.append(f'<li><label><input type="checkbox"><span>{body}</span></label></li>')
    return (f'<div class="panel lab"><ul>{"".join(tasks)}</ul><div class="tools" hidden>'
            f'<output></output><button type="button">复制计划</button></div></div>')


def render_block(block, categories, names=(), is_lab=False):
    kind = block["type"]
    if kind == "chart":
        return chart(block)
    if kind == "table":
        return table(block, categories)
    layout = block.get("layout")
    if layout == "caption" and plain(block) == "长视频片段提取与短视频生成的功能示意。":
        return clip_figure(plain(block))
    if layout in {"caption", "callout"}:
        return f'<p class="{layout}">{spans(block["spans"])}</p>'
    if kind == "list":
        if layout == "steps":
            items = "".join(f"<li>{spans(item)}</li>" for item in block["items"])
            return f'<ol class="numbered">{items}</ol>'
        if is_lab or layout == "checklist":
            return lab(block)
        return "<ul>" + "".join(f"<li>{spans(item)}</li>" for item in block["items"]) + "</ul>"
    if kind == "heading":
        return f'<h3>{spans(block["spans"])}</h3>'
    if link_row(block):
        return '<p class="links">' + spans([x for x in block["spans"] if isinstance(x, dict)]) + '</p>'
    text = plain(block)
    if text.startswith(("推荐理由：", "教育启发", "上手门槛", "局限", "本期核验与交付说明", "WEEKLY LAB", "MONTHLY LAB")):
        label, sep, detail = text.partition("：")
        if sep and len(label) <= 22:
            return f'<p><strong>{e(label)}：</strong>{rich_text(detail)}</p>'
        if len(text) < 32:
            return f'<p class="subhead">{e(text)}</p>'
    if text.startswith(("自制", "两种系统的概念性对照", "按七日新增", "门槛与采用建议", "示例仅", "三者是互补")):
        return f'<p class="caption">{rich_text(text)}</p>'
    return f'<p>{spans(block["spans"], names)}</p>'


ICONS = {
    "memory": "M12 5a4 4 0 0 0-8 0v1a4 4 0 0 0-1 7 4 4 0 0 0 2 6 3.6 3.6 0 0 0 7-1V5Zm0 0a4 4 0 0 1 8 0v1a4 4 0 0 1 1 7 4 4 0 0 1-2 6 3.6 3.6 0 0 1-7-1M4 6l2 1m14-1-2 1M8 12c2 0 4-2 4-4m0 7c1-2 3-3 5-3",
    "ui": "M3 3h18v18H3zM3 9h18M9 9v12M6 6h.1M9 6h.1",
    "workflow": "M3 3h7v7H3zM14 14h7v7h-7zM6.5 10v4a3.5 3.5 0 0 0 3.5 3.5h4",
    "repo": "M3 7h7l2-3h9v16H3zM3 10h18",
    "timeline": "M1 12h4m4 0h6m4 0h4M5 10h4v4H5zM15 10h4v4h-4zM7 10V5m10 9v5",
    "hierarchy": "M9 2h6v5H9zM2 17h6v5H2zM16 17h6v5h-6zM12 7v5M5 17v-5h14v5",
    "bars": "M3 21V13h4v8zM10 21V8h4v13zM17 21V3h4v18z",
    "matrix": "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    "computer": "M2 4h20v13H2zM12 17v4m-5 0h10",
    "browser": "M2 3h20v18H2zM2 9h20M5 6h.1M8 6h.1",
}


def icon(name):
    return (f'<svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{ICONS[name]}"/></svg>')


def pick_symbol(note):
    for pattern, name in [("记忆|Memory", "memory"), ("设计|可视化|图解", "workflow"), ("UI|界面", "ui")]:
        if re.search(pattern, note, re.I):
            return name
    return "repo"


def recommendation(title, note, description, links):
    return (f'<div class="pick">{icon(pick_symbol(note))}<div><h3>{e(title)}</h3>'
            f'<p class="caption">{e(note)}</p><p>{spans(description["spans"])}</p>'
            f'{render_block(links, {})}</div></div>')


def snapshot(blocks):
    rows = []
    for block in blocks:
        if block["type"] != "paragraph" or "layout" in block:
            break
        match = re.fullmatch(r"(采集时间|统计窗口|榜单仓库数|榜单合计新增 Star|数据来源|观察窗口)\s+(.+)", plain(block))
        if not match:
            break
        rows.append(f'<div><dt>{e(match[1])}</dt><dd>{e(match[2])}</dd></div>')
    if len(rows) < 2:
        return "", 0
    index = len(rows)
    notes = []
    while index < len(blocks) and blocks[index]["type"] == "paragraph":
        notes.append(render_block(blocks[index], {}))
        index += 1
        if link_row(blocks[index - 1]):
            break
    return f'<div class="panel snapshot"><dl>{"".join(rows)}</dl>{"".join(notes)}</div>', index


def illustration(blocks):
    """Recover flattened, consecutive text groups in imported editions."""
    text = [plain(b) for b in blocks[:9]]
    start = text[0]
    def pairs(count, style, symbols=()):
        cells = []
        for n in range(count):
            image = icon(symbols[n]) if symbols else ""
            cells.append(f'<div>{image}<b>{e(text[n*2])}</b><small>{e(text[n*2+1])}</small></div>')
        return f'<div class="panel {style}">{"".join(cells)}</div>', count * 2

    if start == "学习经历记忆" and text[2:5:2] == ["学习诊断", "教学决策"] and len(text) >= 6:
        return pairs(3, "steps")
    if start == "时间轴" and text[2:7:2] == ["架构关系图", "数据叙事", "决策矩阵"] and len(text) >= 8:
        return pairs(4, "tiles", ("timeline", "hierarchy", "bars", "matrix"))
    if start == "自然语言推理" and len(text) >= 6 and text[3] == "形式化证明":
        cells = [f'<div><b>{e(text[i])}</b><small>{e(text[i+1])}</small><p>{e(text[i+2])}</p></div>'
                 for i in (0, 3)]
        return f'<div class="panel twins math">{"".join(cells)}</div>', 6
    if start == "DESIGN SPECIFICATION" and len(text) >= 9 and text[3] == "GENERATIVE UI" and text[6] == "VISUAL EXPLANATION":
        rows = [f'<div><small>{e(text[i])}</small><b>{e(text[i+1])}</b><span>{e(text[i+2])}</span></div>'
                for i in (0, 3, 6)]
        return f'<div class="panel concepts">{"".join(rows)}</div>', 9
    if start == "EDITORIAL DESIGN" and len(text) >= 6 and text[3] == "PRODUCT SYSTEM":
        cells = [f'<div><div class="specimen"><small>{e(text[i])}</small><b>{e(text[i+1])}</b>'
                 f'<i></i></div><small>{e(text[i+2])}</small></div>' for i in (0, 3)]
        return f'<div class="panel twins design">{"".join(cells)}</div>', 6
    if start == "生成式 UI 能带来什么变化？" and len(text) >= 5 and text[3] == "生成式界面输出":
        points = re.findall(r"(数学|英语|逻辑)(?:完成率)?为(\d{1,3})%", text[2])
        if points:
            bars = "".join(f'<div>{e(k)} <b>{v}%</b><meter value="{v}" max="100"></meter></div>' for k, v in points)
            return (f'<div class="panel"><b>{e(start)}</b><div class="twins demo"><div><small>{e(text[1])}</small>'
                    f'<p>{e(text[2])}</p></div><div><small>{e(text[3])}</small><b>{e(text[4])}</b>{bars}</div></div></div>'), 5
    if start.startswith("依据项目定位绘制的资源利用示意"):
        return (f'<figure class="panel resources"><div><b>GPU</b><b>RAM</b><b>SSD</b></div>'
                f'<figcaption>{e(start)}</figcaption></figure>'), 1
    if start == "远程桌面与浏览器访问功能示意。":
        return (f'<figure class="panel devices"><div>{icon("computer")}<span>↔</span>{icon("browser")}</div>'
                f'<figcaption>{e(start)}</figcaption></figure>'), 1
    return "", 0


def is_pick(blocks):
    return (len(blocks) >= 4 and not any("layout" in b for b in blocks[:4])
            and blocks[0]["type"] == "heading" and plain(blocks[0])
            and blocks[1]["type"] == blocks[2]["type"] == "paragraph" and plain(blocks[1])
            and not link_row(blocks[2]) and link_row(blocks[3]))


def project_info(sections):
    names = []
    categories = {}
    for section in sections:
        blocks = section["blocks"]
        group = ""
        for keyword, label in [("知识|教育", "知识"), ("设计|可视化", "设计"),
                               ("工程|模型", "工程"), ("趣味|生活", "生活")]:
            if re.search(keyword, section["title"]):
                group = label
                break
        for i, block in enumerate(blocks):
            if block.get("layout") == "picks":
                names.extend(row[0][0]["label"] for row in block["rows"] if len(row[0][0]["label"]) < 60)
            if is_pick(blocks[i:i+4]):
                name = plain(block)
                if len(name) < 60:
                    names.append(name)
            if group and link_row(block):
                for link in block["spans"]:
                    if isinstance(link, dict) and link["label"] == "GitHub 仓库":
                        categories[link["url"]] = group
    return names, categories


def render_blocks(blocks, title, categories, names, imported):
    content = []
    i = 0
    while i < len(blocks):
        block = blocks[i]
        text = plain(block)
        if "layout" in block:
            content.append(render_block(block, categories, names))
            i += 1
            continue
        following = blocks[i+1:i+5]
        if block["type"] == "paragraph" and text.startswith(("采集时间 ", "统计窗口 ", "观察窗口 ")):
            panel, length = snapshot(blocks[i:])
            if length:
                content.append(panel)
                i += length
                continue
        if is_pick(blocks[i:i+4]):
            content.append(recommendation(text, plain(following[0]), following[1], following[2]))
            i += 4
            continue
        if text and block["type"] == "paragraph" and imported:
            panel, length = illustration(blocks[i:i+9])
            if length and all(plain(item) for item in blocks[i:i+length]):
                content.append(panel)
                i += length
                continue
        if block["type"] == "heading":
            if following and following[0]["type"] == "chart" and following[0]["title"] == text:
                i += 1
                continue
            if (re.fullmatch(r"[+#][\d,]+", text) and len(following) >= 3
                    and re.fullmatch(r"[+#][\d,]+", plain(following[1]))
                    and plain(following[0]) and plain(following[2])):
                content.append(stat_row([(plain(following[0]), text), (plain(following[2]), plain(following[1]))]))
                i += 4
                continue
            if (len(following) >= 2 and "layout" not in following[0] and following[0]["type"] == "paragraph" and plain(following[0])
                    and (link_row(following[1]) or re.fullmatch(r"[+#][\d,]+", plain(following[1])))):
                content.append(render_block(block, categories))
                meta = re.sub(r"^\(([^)]+)\)", r'<span class="badge">\1</span>', e(plain(following[0])))
                content.append(f'<p class="caption">{meta}</p>')
                i += 2
                continue
        content.append(render_block(block, categories, names, "实验" in title or "试用计划" in title))
        i += 1
    return "".join(content)


def render_report(doc):
    sections = doc["sections"]
    names, categories = project_info(sections)
    # The first imported transcript flattened its diagrams into consecutive paragraphs.
    imported = doc["id"] == "weekly-2026-12-10"
    first = sections[0]
    lead = first["title"] in {"编者导读", "导读", "本期导读"}
    subtitle = ""
    stats = ""
    offset = 0
    if lead:
        intro = first["blocks"]
        if "layout" not in intro[0] and intro[0]["type"] == "paragraph" and re.match(r"^[A-Z]+ · ", plain(intro[0])):
            subtitle = f'<p class="subtitle">{e(plain(intro[0]))}</p>'
            offset = 1
        if offset < len(intro) and "layout" not in intro[offset] and intro[offset]["type"] == "paragraph":
            stats = metrics(plain(intro[offset]))
            if stats:
                offset += 1
    nav = []
    content = []
    for n, section in enumerate(sections, 1):
        anchor = f"report-{n}"
        title = section["title"]
        label = re.sub(r"^([0-9]{1,2})\s*/\s*", r'<span>\1</span>', e(title))
        nav.append(f'<li><a href="#{anchor}">{label}</a></li>')
        opening = n == 1 and lead
        header = "" if opening else f'<h2>{e(title)}</h2>'
        blocks = section["blocks"][offset:] if opening else section["blocks"]
        body = render_blocks(blocks, title, categories, names if opening else (), imported)
        content.append(f'<section class="report-section" id="{anchor}" aria-label="{e(title)}">{header}{body}</section>')
    date = doc["scheduled_for"].replace("-", ".")
    edition = doc["edition"].upper()
    summary = f'<p>{e(doc["summary"])}</p>'
    return f"""
    <div class="reader">
      <aside class="contents" aria-label="本期目录">
        <details open><summary>本期目录</summary><ol>{''.join(nav)}</ol></details>
        <a class="top" href="#main">↑ 回到顶部</a>
      </aside>
      <article class="report">
        <div class="title-block">
          <div class="dateline">OPEN SOURCE RADAR <span>/</span> {edition} <span>/</span> {e(date)}</div>
          <h1>{e(doc['title'])}</h1>{subtitle}{stats}{'' if lead else summary}
        </div>
        {''.join(content)}
        <details class="provenance"><summary>本期摘要与采集说明</summary>
          {summary if lead else ''}<p>{e(doc['baseline_note'])}</p>
          <p>采集于 <time>{e(doc['observed_at'])}</time></p>
        </details>
      </article>
    </div>"""
