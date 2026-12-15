"""Small, self-contained vector prints for the magazine. No external assets."""
from datetime import date
from math import sin, cos, pi

INK, PAPER, SUN = "#102f31", "#faf9f5", "#fa5026"


def svg(width, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'fill="none" stroke="{INK}">{body}</svg>')


def circle(x, y, r, color):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="none"/>'


def trace(top, bottom, count, ink, weight):
    """Interpolate cubic Bézier contours between two ridgelines."""
    lines = []
    for i in range(count):
        t = i / (count - 1)
        pts = [str(round(a + (b-a)*t, 1)) for a,b in zip(top, bottom)]
        lines.append(f'<path d="M{" ".join(pts[:2])}C{" ".join(pts[2:])}"/>')
    return f'<g stroke="{ink}" stroke-width="{weight}">' + "".join(lines) + "</g>"


def landscape(compact=False):
    # Sky, range rings, and fine survey marks behind the ridge.
    sky = '''
    <defs>
      <pattern id="dots" width="13" height="13" patternUnits="userSpaceOnUse">
        <circle cx="1" cy="1" r=".75" stroke="none" fill="#819394"/>
      </pattern>
      <linearGradient id="edge">
        <stop stop-color="white" stop-opacity="0"/><stop offset=".22" stop-color="white"/>
      </linearGradient>
      <mask id="fade"><path fill="url(#edge)" stroke="none" d="M0 0H760V430H0Z"/></mask>
    </defs>
    <g mask="url(#fade)">
    <path fill="url(#dots)" opacity=".48" stroke="none" d="M30 80H730V430H30Z"/>
    <g transform="translate(452 247)" stroke="#839997" stroke-width=".8">
      <circle r="223" stroke-dasharray="3 5"/><circle r="187"/>
      <circle r="144" stroke-dasharray="2 4"/>
      <path d="M-300 0H290M0 -244V170M-214 114L254 -135" stroke-dasharray="5 4"/>
      <circle r="214" stroke-width="7" stroke-dasharray="1 10.205"/>
      <circle r="213" stroke-width="14" stroke-dasharray="1 54.76"/>
    </g>
    <path d="M176 136h12m-6 -6v12M324 49h12m-6 -6v12M670 42h12m-6 -6v12M91 243h10m-5 -5v10"/>
    '''
    sky += circle(452, 213, 104, SUN)
    sky += '<path d="M452 75v-8M452 64V44M588 139l82 -65" stroke-width=".9"/>'
    sky += circle(670, 74, 4, INK) + circle(288, 157, 4, SUN)
    sky += '<circle cx="288" cy="157" r="9" stroke="#ed633f"/>'
    # Overlapping opaque silhouettes keep the engraving clear when the print scales.
    back = [0,344, 140,326,175,178,302,230, 429,282,473,276,590,230, 668,199,721,220,760,200]
    mid = [0,398, 160,395,213,353,334,304, 455,255,466,305,587,219, 678,154,716,167,760,123]
    near = [0,373, 128,279,186,246,328,316, 470,386,514,401,615,380, 702,362,716,373,760,379]
    front = [0,434, 95,394,212,446,361,386, 510,326,537,373,659,290, 715,252,748,260,760,237]
    floor = [0,435, 145,434,236,439,365,431, 494,423,509,432,655,428, 722,426,749,431,760,428]
    def ridge(line, end, count, fill, stroke, weight):
        if compact:
            count = count // 2
            weight *= 1.55
        outline = "M" + " ".join(map(str,line[:2])) + "C" + " ".join(map(str,line[2:]))
        return (f'<path d="{outline}V435H0Z" stroke="none" fill="{fill}"/>'
                + trace(line,end,count,stroke,weight))
    sky += ridge(back, floor, 48, PAPER, "#648b88", 1.05)
    sky += ridge(mid, floor, 50, PAPER, INK, 1.65)
    sky += ridge(near, floor, 37, INK, "#c5dbce", .95)
    sky += ridge(front, floor, 34, INK, "#92b9af", .9)
    sky += '''<path stroke="#fc5525" d="M571 231V105h35"/>
    <circle cx="571" cy="231" r="9" stroke="#fc5525"/>'''
    return svg(760,430,sky + circle(571,231,4,SUN) + circle(606,105,3,SUN) + '</g>')


def covers():
    # Each edition has a stable rotation, independent of its position in the archive.
    loops = "".join(f'<ellipse rx="81" ry="33" transform="rotate({i*6})"/>' for i in range(30))
    lattice = "".join(f'<path d="M{i} 0v200 M0 {i}h320"/>' for i in range(0,321,20))
    waves = trace([-10,50, 119,-96,163,240,330,35], [-10,205, 146,7,197,344,330,152], 42, INK, 1.6)
    orbit = "".join(f'<ellipse rx="{i}" ry="{i*.52:.1f}"/>' for i in range(28,168,6))
    fan = "".join(f'<path d="M0 0L{245*cos(i*pi/80):.1f} {245*sin(i*pi/80):.1f}"/>' for i in range(160))
    stack = "".join(f'<path d="M42 {y}l119 -48 119 48 -119 48Z"/>' for y in range(142,49,-8))
    designs = {
        "memory": ("#c1dcd4", f'<g stroke-width="1.4" transform="translate(152 103)">{loops}</g>' + circle(223,48,22,SUN)),
        "wave": ("#ccdcf1", circle(203,64,36,"#fcf9ec") + waves),
        "orbit": ("#f0e2c2", f'<g transform="translate(143 105) rotate(-32)">{orbit}</g>' + circle(144,104,30,SUN)),
        "rays": ("#ffd5bf", f'<g transform="translate(198 129)" stroke-width="1.5">{fan}</g>' + circle(198,129,52,"#f86836")),
        "layers": ("#f9c5a2", f'<g stroke="#d3845d" stroke-width=".45">{lattice}</g><g fill="{SUN}" stroke-width="1.6">{stack}</g>'),
        "signal": (INK, f'<g stroke="#b8ddd0" transform="translate(159 99) rotate(30)">{orbit}</g>' + circle(196,120,20,"#ffc788")),
    }
    return {k:svg(320,200,f'<path d="M0 0H320V200H0Z" fill="{bg}" stroke="none"/>'+art)
            for k,(bg,art) in designs.items()}


def cover_name(issue):
    day = date.fromisoformat(issue["scheduled_for"])
    if issue["edition"] == "weekly":
        return ("memory", "rays", "orbit", "wave")[(day.toordinal() // 7) % 4]
    return ("layers","signal")[(day.toordinal() // 14) % 2]


def favicon():
    return svg(32, 32, """
    <circle cx="16" cy="16" r="15" fill="#faf9f5" stroke-width="2"/>
    <circle cx="16" cy="16" r="8" stroke-width="2"/>
    <path d="M15 17L30 2" stroke="#fa5026" stroke-width="3.5"/>""")
