"""Render the activity bridge using local statistics and a Platane/snk SVG.

The desktop graphic is 1600 × 204 and the mobile graphic is 800 × 310.
Only Python's standard library and the companion snake.py are required.
"""

from pathlib import Path
import json
import re
import snake


_DAY = dict(
    edge="#244952", shade="#386162", steel="#5b887c", steel_lit="#82ac90",
    glint="#c6d9ab", face="#bad4b6", face_lit="#dce7c2", face_dk="#a6c5ac",
    ink="#153d42", label="#23504d", highlight="#e1efcc",
    bolt="#c3d9af", glass="#ffcf70", core="#fff4be",
    flame="#d94b35", flag="#137260", gold="#ec9848",
)
_NIGHT = dict(
    edge="#09162b", shade="#112842", steel="#204462", steel_lit="#326584",
    glint="#6399a2", face="#112d46", face_lit="#1d4058", face_dk="#0d243d",
    ink="#ffedbc", label="#b3dbd6", highlight="#07192e",
    bolt="#548195", glass="#ffa351", core="#ffedaf",
    flame="#ff845b", flag="#64dac2", gold="#ffc355",
)

# A condensed, seven-row station number display. Each integer is a five-bit row.
_DIGITS = [
    (14, 17, 19, 21, 25, 17, 14), (4, 12, 4, 4, 4, 4, 14),
    (14, 17, 1, 6, 8, 16, 31), (30, 1, 1, 14, 1, 1, 30),
    (2, 6, 10, 18, 31, 2, 2), (31, 16, 16, 30, 1, 1, 30),
    (14, 16, 16, 30, 17, 17, 14), (31, 1, 2, 4, 8, 8, 8),
    (14, 17, 17, 14, 17, 17, 14), (14, 17, 17, 15, 1, 1, 14),
]

# Hand-drawn calendar, flame, pennant, pull request and merge sprites.
_ICONS = (
    ("..a.....a..", "..a.....a..", "aaaaaaaaaaa", "a.........a",
     "aaaaaaaaaaa", "a.........a", "a.bb.aa...a", "a.........a",
     "a.aa.aa...a", "a.........a", "aaaaaaaaaaa"),
    (".....a.....", "....aaa....", "....aaaa...", "..a.aaaa...", "..aaaaaaa..",
     ".aaaaaaa.a.", ".aaaabaaaa.", ".aaabbbaaa.", "..aabbbba..", "...abbaa...", "....aaa...."),
    (".aa........", ".aaaaaa....", ".aaaaaaabb.", ".aaaaaaabb.", ".aaaaaaabb.",
     ".aa....abb.", ".aa........", ".aa........", ".aa........", ".aa........", "aaaaaa....."),
    (".aaa...a...", ".a.a..aa...", ".aaa.aaaaa.", "..a...aa.a.", "..a....a.a.",
     "..a......a.", "..a......a.", "..a......a.", ".aaa....aaa", ".a.a....a.a", ".aaa....aaa"),
    (".aaa.......", ".a.a.......", ".aaa.......", "..a........", "..aa.......",
     "..aaaaa.aaa", "..a...aaa.a", "..a.....aaa", ".aaa.......", ".a.a.......", ".aaa......."),
)


def _pixels(rows, x, y, unit, colours):
    """Combine adjacent pixels before serializing them as a few SVG paths."""
    paths = []
    for mark, colour in colours.items():
        steps = [f"M{x + m.start()*unit} {y + j*unit}h{len(m[0])*unit}v{unit}h-{len(m[0])*unit}z"
                 for j, row in enumerate(rows) for m in re.finditer(mark + "+", row)]
        if steps:
            paths.append(f'<path fill="{colour}" d="{"".join(steps)}"/>')
    return "".join(paths)


def _number(value, cx, top, room, unit, p):
    digits = str(value)
    unit_width = {"": 0, "day": 36, "days": 47, "天": 22}[unit]
    suffix = unit_width + 8 if unit else 0
    scale = min(6, max(1, (room - suffix) // (len(digits)*6 - 1)))
    rows = ["0".join(f"{_DIGITS[int(n)][r]:05b}" for n in digits) for r in range(7)]
    width = len(rows[0])*scale
    x = cx - (width + suffix) // 2
    y = top + (42 - scale*7)//2
    text = _pixels(rows, x + 1, y + 2, scale, {"1": p["highlight"]})
    text += _pixels(rows, x, y, scale, {"1": p["ink"]})
    if unit:
        text += _label(unit, x + width + 8 + unit_width / 2, top + 39,
                       22 if unit == "天" else 20, p["label"], unit_width)
    return text


def _label(label, cx, baseline, size, colour, width):
    return (f'<text x="{cx}" y="{baseline}" text-anchor="middle" font-size="{size}" '
            f'textLength="{width}" lengthAdjust="spacingAndGlyphs" '
            f'font-weight="650" fill="{colour}" shape-rendering="geometricPrecision">{label}</text>')


def render(stats, snake_svg, mode, mobile=False, lang="en"):
    """Return a self-contained SVG. stats uses the fields from stats.json."""
    if mode not in ("day", "night"):
        raise ValueError("mode must be day or night")
    if lang not in ("en", "zh-CN"):
        raise ValueError("lang must be en or zh-CN")
    p = _DAY if mode == "day" else _NIGHT
    w, h = (800, 310) if mobile else (1600, 204)
    foot = h - 32
    values = [int(stats[k]) for k in ("contributions", "current_streak", "longest_streak", "prs", "merged_prs")]
    if not all(0 <= n <= 99999999 for n in values):
        raise ValueError("Expected non-negative counters of at most eight digits")
    # Keep the text and icon widths predictable across fallback fonts.
    if lang == "zh-CN":
        font = "Microsoft YaHei,PingFang SC,Noto Sans CJK SC,sans-serif"
        labels = ("近一年贡献", "当前连续", "最长连续", "PR", "已合并")
        label_widths = (115, 92, 92, 33, 69)
        edges = (20, 196, 356, 516, 636, 780) if mobile else (20, 198, 360, 522, 642, 788)
        units = ("", "天", "天", "", "")
        summary = (f'近一年 {values[0]} 次贡献，当前连续 {values[1]} 天，最长连续 {values[2]} 天，'
                   f'共提交 {values[3]} 个 PR，其中 {values[4]} 个已合并。')
    else:
        font = "Arial,Helvetica,sans-serif"
        labels = ("Contributions (1y)", "Current streak", "Longest streak", "PRs", "Merged")
        label_widths = (165, 131, 136, 37, 69)
        edges = (20, 226, 400, 578, 672, 780) if mobile else (20, 228, 404, 584, 680, 788)
        units = ("", "day" if values[1] == 1 else "days", "day" if values[2] == 1 else "days", "", "")
        summary = (f'{values[0]} contributions in the past year, current streak {values[1]} '
                   f'{units[1]}, longest streak {values[2]} {units[2]}, {values[3]} PRs, {values[4]} merged.')
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" xml:lang="{lang}" font-family="{font}">',
        f'<title>{summary}</title>',
        '<g shape-rendering="crispEdges">',
    ]

    def box(x, y, width, height, c):
        out.append(f'<path fill="{p.get(c,c)}" d="M{x} {y}h{width}v{height}h-{width}z"/>')

    def rivet(x, y):
        box(x, y, 6, 6, "shade")
        box(x, y, 4, 4, "bolt")

    def lamp(x):
        # Flanged cast-iron base, lit glass and a stepped cap.
        box(x-5, 14, 10, 19, "edge")
        box(x-2, 16, 3, 16, "steel_lit")
        box(x-11, 23, 22, 6, "edge")
        box(x-9, 23, 18, 2, "glint")
        box(x-11, 6, 22, 14, "edge")
        box(x-8, 8, 16, 10, "glass")
        box(x-6, 8, 12, 7, "core")
        box(x-13, 5, 26, 3, "edge")
        box(x-9, 2, 18, 3, "steel")
        box(x-6, 0, 12, 2, "steel_lit")
        if mode == "night":
            out.append(f'<ellipse cx="{x}" cy="12" rx="26" ry="18" fill="url(#lamp)"/>')

    if mode == "night":
        out.append('<defs><radialGradient id="lamp"><stop stop-color="#fff6c8" stop-opacity=".68"/>'
                   '<stop offset="1" stop-color="#ffd37d" stop-opacity="0"/></radialGradient></defs>')
    # Rail with open sky between the two handrails.
    for y in (7, 19):
        box(8, y, w-16, 5, "shade")
        box(8, y, w-16, 2, "steel_lit")
    for x in range(22, w-12, 76):
        box(x, 6, 6, 24, "edge")
        box(x, 6, 3, 24, "steel_lit")
        box(x-2, 24, 10, 6, "steel")
    for x in ((20, 400, w-20) if mobile else (20, 800, w-20)):
        lamp(x)

    # A continuous painted girder. The ends turn down onto the lower flange.
    box(0, 28, w, foot-22, "edge")
    box(3, 28, w-6, 6, "steel_lit")
    box(3, 28, w-6, 2, "glint")
    box(3, 34, w-6, 4, "shade")
    box(8, 38, w-16, foot-38, "face")
    box(8, 38, w-16, 4, "face_dk")
    box(8, foot-4, w-16, 4, "face_lit")
    # The deck is held by two end cleats and a centre splice on wide signs.
    for x in ([0, w-16] if mobile else [0, 792, w-16]):
        box(x, 34, 16, foot-32, "shade")
        box(x+2, 34, 11, foot-34, "steel")
        box(x+2, 34, 2, foot-34, "steel_lit")
        for y in (45, foot-15):
            rivet(x+5, y)
    if mobile:
        box(16, 146, w-32, 2, "face_dk")
        box(16, 148, w-32, 2, "face_lit")
    # Lower flange, open web and foot shadow. The braces use a stepped contour.
    box(0, foot, w, 8, "shade")
    box(0, foot, w, 3, "steel_lit")
    box(4, foot+8, w-8, 18, "edge")
    bays = 10 if mobile else 21
    for bay in range(bays):
        x = 8 + round((w-16) * bay / bays)
        span = 8 + round((w-16) * (bay+1) / bays) - x
        box(x, foot+9, span-4, 12, "shade")
        for i in range(4):
            box(x+i*7, foot+8+i*3, 12, 3, "steel")
            box(x+span-16-i*7, foot+8+i*3, 12, 3, "steel")
        box(x, foot+7, 7, 16, "steel_lit")
        rivet(x, foot+12)
    box(0, foot+22, w, 6, "steel")
    box(0, foot+22, w, 2, "steel_lit")
    box(0, foot+28, w, 4, "edge")

    # Five readings share a single metal surface, without separate panels.
    icon_colours = ("label", "flame", "flag", "label", "flag")
    label_top = 56 if mobile else 65
    for i, (label, value) in enumerate(zip(labels, values)):
        cx = (edges[i]+edges[i+1])//2
        size = 23 if lang == "zh-CN" else 20
        label_width = label_widths[i]
        icon_x = cx - (label_width + 30)//2
        out.append(_pixels(_ICONS[i], icon_x, label_top, 2, {"a": p[icon_colours[i]], "b": p["gold"]}))
        out.append(_label(label, cx + 15, label_top + (20 if lang == "zh-CN" else 18),
                          size, p["label"], label_width))
        # Use the narrower PR column for both counts so their digits match.
        room = edges[i+1] - edges[i] - 10 if i < 3 else 86
        out.append(_number(value, cx, label_top + 37, room, units[i], p))
    out.append("</g>")
    if mobile:
        out.append(snake.render(snake_svg, mode, 28, 151, 744, lang))
    else:
        out.append(snake.render(snake_svg, mode, 824, 42, 746, lang))
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    stats = json.loads((here / "stats.json").read_text(encoding="utf8"))
    assets = here.parent / "assets"
    raw = (assets / "snake.svg").read_text(encoding="utf8")
    for theme in ("day", "night"):
        for small in (False, True):
            suffix = "-mobile" if small else ""
            for lang, ending in (("en", ""), ("zh-CN", "-zh-CN")):
                path = assets / f"metrics-{theme}{suffix}{ending}.svg"
                path.write_text(render(stats, raw, theme, small, lang), encoding="utf8", newline="\n")
