"""Build the complete public magazine with Python's standard library."""
import base64
import hashlib
import html
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape
from artwork import landscape, cover_name, covers, favicon
from report import render_report
from radar_contract import canonical, digest, validate_tree, SECRET

BASE = "/opensource-radar"
ORIGIN = "https://smokingforgump.github.io"
CATEGORY = {"product": "产品启发", "engineering": "工程实践", "life": "生活发现", "knowledge": "知识管理"}
e = html.escape


ASSETS = Path(__file__).parent / "assets"
READER_HASH = base64.b64encode(hashlib.sha256((ASSETS / "reader.js").read_bytes()).digest()).decode()


def layout(title, body, issue_id="", active="", issue_sha=""):
    sections = [("", "首页"), ("weekly", "每周精选"), ("monthly", "Monthly 深研"),
                ("archive", "全部期刊"), ("method", "研究方法")]
    nav = ""
    for slug, label in sections:
        current = ' aria-current="page"' if active == slug else ""
        url = f"{BASE}/{slug}/" if slug else f"{BASE}/"
        nav += f'<a href="{url}"{current}>{label}</a>'
    version = f'<meta name="radar-content-sha256" content="{e(issue_sha)}">' if issue_sha else ""
    script = ""
    policy = ""
    if 'class="reader"' in body:
        policy = f"; script-src 'sha256-{READER_HASH}'"
        script = f'<script defer src="{BASE}/assets/reader.js" integrity="sha256-{READER_HASH}"></script>'
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · OpenSource Radar</title><meta name="description" content="有证据、有观点、有尝试路径的开源科技杂志。"><meta name="radar-issue" content="{e(issue_id)}">{version}<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'{policy}">{script}<link rel="icon" href="{BASE}/assets/radar.svg" type="image/svg+xml"><link rel="stylesheet" href="{BASE}/assets/style.css"><link rel="alternate" type="application/rss+xml" title="OpenSource Radar" href="{BASE}/feed.xml"></head><body><a class="skip" href="#main">跳到正文</a><header>
    <a class="wordmark" href="{BASE}/"><span aria-hidden="true"></span>OpenSource Radar</a>
    <nav aria-label="主导航">{nav}</nav>
    <a class="rss" href="{BASE}/feed.xml" aria-label="订阅 RSS"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="3" cy="13" r="1.7" fill="currentColor"/><path d="M2 7a7 7 0 0 1 7 7M2 2a12 12 0 0 1 12 12" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>RSS</a>
    </header><main id="main">{body}</main>
    <footer><div><div class="footer-mark">OpenSource Radar</div><p>独立观察 · 公开证据 · 持续更正</p></div>
    <p>AI 辅助研究。项目描述不代表实际试用或安全背书。<br>原始项目及第三方内容的权利归原作者。</p>
    <div><a href="{BASE}/method/">研究方法</a><a href="https://github.com/SmokingForGump/opensource-radar">开源档案 ↗</a></div></footer></body></html>'''


def link_issue(d):
    edition = "每周精选" if d["edition"] == "weekly" else "Monthly 深研"
    day = d["scheduled_for"]
    return f'''<article class="issue-row">
        <img loading="lazy" alt="" width="320" height="200" src="{BASE}/assets/{cover_name(d)}.svg">
        <div><div class="issue-date"><span class="{d['edition']}">{edition}</span>
          <time datetime="{day}">{day.replace('-', '.')}</time></div>
          <h2><a href="{BASE}/issues/{e(d["id"])}/">{e(d["title"])}</a></h2>
          <p>{e(d["summary"])}</p></div>
        <span class="arrow" aria-hidden="true">↗</span></article>'''


def opening(issues):
    action = ""
    if issues:
        action = f'<a class="button" href="{BASE}/issues/{e(issues[0]["id"])}/">阅读最新一期 <span aria-hidden="true">↗</span></a>'
    return f'''<section class="opening">
      <div class="intro">
        <div class="eyebrow">一份关于开源的独立读物</div>
        <h1>发现项目<span>。</span><br>读懂价值<span>。</span></h1>
        <p>从产品灵感到工程实践，也把目光留给日常生活。</p>
        <div class="action">{action}<span>每周四精选 · 每两周一次深研</span></div>
      </div>
      <picture>
        <source media="(max-width: 940px)" srcset="{BASE}/assets/landscape-small.svg">
        <img src="{BASE}/assets/landscape.svg" width="760" height="430" alt="">
      </picture>
    </section>'''


def adjacent_issues(issues, index):
    links = ""
    for position, label in [(index + 1, "← 上一期"), (index - 1, "下一期 →")]:
        if 0 <= position < len(issues):
            item = issues[position]
            links += f'<a href="{BASE}/issues/{e(item["id"])}/"><span>{label}</span>{e(item["title"])}</a>'
        else:
            links += f'<a href="{BASE}/archive/"><span>全部期刊</span>浏览往期文章 →</a>'
    return f'<div class="adjacent">{links}</div>' if len(issues) > 1 else ""


def empty():
    return '<section class="empty"><span class="edition">创刊准备中</span><h2>首期正在准备。<br>好项目，值得多看一层。</h2><p>我们先读文档、找证据、核实限制，再把值得你花时间的项目带到这里。</p><a class="button" href="'+BASE+'/method/">看看如何筛选 →</a></section>'


def project(p, n):
    def ul(values): return "<ul>" + "".join("<li>"+e(v)+"</li>" for v in values)+"</ul>"
    sources = "".join(f'<li id="{p["repository_id"]}-{e(s["id"])}"><a href="{e(s["url"])}" rel="noopener noreferrer">{e(s["id"])} ↗</a><blockquote>{e(s["excerpt"])}</blockquote></li>' for s in p["sources"])
    claims = "".join('<li>'+e(c["text"])+" <small>依据："+", ".join(e(x) for x in c["evidence_ids"])+"</small></li>" for c in p["claims"])
    return f'''<article class="project" id="project-{p["repository_id"]}"><div class="project-heading"><span class="index">{n:02}</span><div><span class="edition">{CATEGORY[p["category"]]}</span><h2><a href="{e(p["url"])}" rel="noopener noreferrer">{e(p["full_name"])} ↗</a></h2><p class="lead">{e(p["summary"])}</p></div></div><div class="project-body"><section><h3>为什么值得看</h3><p>{e(p["why"])}</p><h3>适合谁</h3><p>{e(p["audience"])}</p><h3>可以怎样开始</h3>{ul(p["try_it"])}<h3>限制与注意</h3>{ul(p["limitations"])}</section><aside><dl><dt>Stars · 采集时</dt><dd>{p["stats"]["stars_total"]:,}</dd><dt>许可证</dt><dd>{e(p["license_spdx"] or "尚未确认")}</dd><dt>证据时间</dt><dd>{e(p["stats"]["observed_at"][:10])}</dd></dl><p class="note">未实际运行验证。请先检查上游文档、许可证及环境要求。</p></aside></div><details><summary>展开事实与原始证据（{len(p["sources"])} 条）</summary><ul>{claims}</ul><ol class="evidence">{sources}</ol></details></article>'''


def build(root=Path(__file__).parent, out=None):
    root = Path(root); out = Path(out or root/"dist")
    issues = validate_tree(root)
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    (out/"assets").mkdir(); (out/".nojekyll").write_text("")
    for asset in ("style.css", "reader.js"):
        shutil.copyfile(ASSETS / asset, out / "assets" / asset)
    art = {"landscape": landscape(), "landscape-small": landscape(compact=True),
           "radar": favicon(), **covers()}
    for name, image in art.items():
        (out / "assets" / (name + ".svg")).write_text(image)
    def write(path, title, body, issue_id="", active="", issue_sha=""):
        p = out/path; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(layout(title, body, issue_id, active, issue_sha))
    # The site root always lists editions. Only issue URLs render the full reader.
    recent = "".join(link_issue(d) for d in issues[:4]) or empty()
    heading = (f'<div class="section-title"><h2>最新期刊<small lang="en">Latest issues</small></h2>'
               f'<a href="{BASE}/archive/">浏览全部期刊 →</a></div>')
    write(Path("index.html"), "发现项目，读懂价值", opening(issues) + heading + recent)
    for edition, title in [("weekly", "每周精选"), ("monthly", "Monthly 深度精选"), ("archive", "全部期刊")]:
        selected=[d for d in issues if edition=="archive" or d["edition"]==edition]
        intro = {"weekly": "每周四，发现值得尝试的开源项目。",
                 "monthly": "每两周回看月榜，追踪项目变化，比较不同方案。",
                 "archive": "按出版时间浏览每周精选与 Monthly 深研。"}[edition]
        label = {"weekly": "Weekly", "monthly": "Monthly", "archive": "Archive"}[edition]
        heading = f'''<section class="page-heading collection">
            <div class="eyebrow">{label} · {len(selected)} 期</div>
            <h1>{title}</h1><p>{intro}</p></section>'''
        write(Path(edition)/"index.html", title, heading + (''.join(link_issue(d) for d in selected) or empty()), active=edition)
    for index, d in enumerate(issues):
        body=f'<section class="page-heading"><span class="edition">{e(d["edition"])} · {e(d["scheduled_for"])}</span><h1>{e(d["title"])}</h1><p class="lead">{e(d["summary"])}</p><p class="note">采集于 {e(d["observed_at"])} · {e(d["baseline_note"])}</p></section>'
        if d["schema_version"] == 2:
            body = render_report(d)
        else:
            body += "".join(project(p,n+1) for n,p in enumerate(d["projects"]))
        body += adjacent_issues(issues, index)
        issue_file = root / "content/issues" / (d["id"] + ".json")
        write(Path("issues")/d["id"]/"index.html", d["title"], body, d["id"], d["edition"],
              issue_sha=digest(issue_file.read_bytes()))
    method='''<section class="page-heading collection"><div class="eyebrow">研究方法</div><h1>我们如何筛选项目</h1><p>从发现、核实到发布与更正。</p></section><article class="prose"><h2>从榜单出发，回到项目本身</h2><p>GitHub Trending 是发现入口。我们进一步阅读项目官方文档、README、许可证和公开活动，保留原始来源与采集时间。</p>
    <h2>把价值和限制放在同一页</h2><p>每个项目说明适用场景、尝试方向和限制。没有实际执行项目时，不把文档描述写成试用体验；没有历史基线时，不展示虚构增长趋势。</p>
    <h2>周刊与 Monthly</h2><p>周刊侧重发现与快速尝试。Monthly 每两周观察一次月度榜单，侧重持续性、变化及替代方案。首次研究会明确标注缺少历史基线。</p>
    <h2>AI 辅助，证据优先</h2><p>新版期刊由 ChatGPT Work 研究和撰稿，DeepSeek 独立复核。引用、数据格式、内容安全与构建须通过检查才会发布。自动校验不能保证内容完全正确。</p>
    <h2>更正与反馈</h2><p>发现事实错误时，请附上原始来源，在公开仓库提交 Issue。不要提交任何私人信息或凭证。我们保留修改历史。</p><p><a href="https://github.com/SmokingForGump/opensource-radar/issues" rel="noopener noreferrer">提交更正 →</a></p></article>'''
    write(Path("method/index.html"), "研究方法", method, active="method")
    write(Path("404.html"), "页面未找到", '<section class="page-heading"><h1>这页还没有信号。</h1><p>页面可能已移动。</p><a href="'+BASE+'/">返回首页 →</a></section>', active=None)
    rss=''.join(f'<item><title>{escape(d["title"])}</title><link>{ORIGIN}{BASE}/issues/{d["id"]}/</link><guid>{ORIGIN}{BASE}/issues/{d["id"]}/</guid><description>{escape(d["summary"])}</description></item>' for d in issues)
    (out/"feed.xml").write_text('<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>OpenSource Radar</title><link>'+ORIGIN+BASE+'/</link><description>有证据的开源精选</description>'+rss+'</channel></rss>')
    urls=["", "weekly/", "monthly/", "archive/", "method/"]+["issues/"+d["id"]+"/" for d in issues]
    (out/"sitemap.xml").write_text('<?xml version="1.0" encoding="utf-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+ORIGIN+BASE+'/'+u+'</loc></url>' for u in urls)+'</urlset>')
    total=0
    for p in out.rglob('*'):
        if not p.is_file(): continue
        total+=p.stat().st_size
        if SECRET.search(p.read_text()): raise ValueError("Sensitive content in final site")
    if total>100_000_000: raise ValueError("Site exceeds size budget")
    print(f"Built {len(issues)} issues; {total} bytes")

if __name__ == "__main__": build()
