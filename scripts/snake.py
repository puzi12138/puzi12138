"""Embed a Platane/snk calendar in a railway bridge, without a background.

render(source, mode, x, y, width) returns an SVG fragment. Its actual height
is width / 6. The 53-week sample uses viewBox="0 -16 864 144": seven rows
and one row above and below for turns. Other routes are fit without clipping.
"""

from hashlib import sha256
from math import isfinite
import re
from xml.etree import ElementTree as ET


# Empty cell, four GitHub intensities, snake from head to tail, cheek colour.
_PALETTES = {
    "day": (("#96b9a2", "#468d78", "#287360", "#115854", "#0e3f47"),
            ("#ff8662", "#ec644b", "#db483f", "#af3545"), "#dc413b"),
    "night": (("#1c405b", "#2495af", "#32c7e4", "#5de7c5", "#b6ffe1"),
              ("#ffc069", "#ff914b", "#ff6a42", "#ed474a"), "#ff713e"),
}


def _num(n):
    n = float(n)
    if not isfinite(n):
        raise ValueError("Expected finite SVG coordinates")
    return f"{n:.6f}".rstrip("0").rstrip(".")


def render(svg_text, mode, x, y, width, lang="en"):
    """Return a transparent, namespaced, width × (width / 6) SVG layer."""
    if mode not in _PALETTES or float(width) <= 0:
        raise ValueError("Use day or night and a positive width")
    levels, snake, blush = _PALETTES[mode]
    pos = (f'x="{_num(x)}" y="{_num(y)}" width="{_num(width)}" '
           f'height="{_num(float(width) / 6)}"')
    # SVG styles and keyframes share a document-wide namespace, even in a
    # nested <svg>. Keep other signs, lettering and weather animations intact.
    key = "sn" + sha256((mode + pos + svg_text).encode()).hexdigest()[:12]
    source = ET.fromstring(svg_text)
    css = source.findtext("{*}style", "")
    # snk emits one flat block per keyframe. Keep exactly the grid and snake
    # timings, including repeated stops. Discard the progress stack (u*).
    frames = dict(re.findall(r"@keyframes ([cs]\w+)\{((?:[^{}]*\{[^{}]*\})+)\}", css))
    cycle = re.search(r"\.s\{[^}]*?(\d+)ms\b", css)
    if not cycle or "s0" not in frames:
        raise ValueError("Expected an animated Platane/snk SVG")
    levels_by_name = dict(re.findall(r"\.c\.(c\w+)\{fill:var\(--c([1-4])\)", css))
    starts = {name: (int(a), int(b)) for name, a, b in re.findall(
        r"\.s\.(s\d+)\{transform:translate\((-?\d+)px,(-?\d+)px\)", css)}
    rules = [f".{key}{{animation-duration:{cycle[1]}ms;animation-timing-function:linear;"
             "animation-iteration-count:infinite}",
             f"@media(prefers-reduced-motion:reduce){{.{key}{{animation:none!important}}}}"]
    for name, body in frames.items():
        body = re.sub(r"var\(--c([e0-4])\)", lambda m: levels[int(m[1].replace("e", "0"))], body)
        rules.append(f"@keyframes {key}{name}{{{body}}}")

    # Compute the envelope from all head and tail keyframes. The route can
    # leave the grid on either side, and some calendar years span 54 columns.
    moves = re.findall(r"translate\((-?\d+)px,(-?\d+)px\)", "".join(frames.values()))
    xs, ys = zip(*[(int(a), int(b)) for a, b in moves])
    left, top = min(0, min(xs)), min(-16, min(ys))
    right, bottom = max(xs) + 16, max(128, max(ys) + 16)
    empty, active, parts = [], [], []
    for r in source.findall("{*}rect"):
        kinds = r.get("class", "").split()
        if not kinds or kinds[0] not in ("s", "c"):
            continue
        rx, ry = _num(r.get("x")), _num(r.get("y"))
        if kinds == ["c"]:
            empty.append(f'<rect x="{rx}" y="{ry}" width="12" height="12" rx="2"/>')
        else:
            name = kinds[1]
            if name not in frames:
                raise ValueError("Missing animation for " + name)
            anim = f'class="{key}" style="animation-name:{key}{name}"'
            if kinds[0] == "s":
                i = int(name[1:])
                start_x, start_y = starts[name]
                fill = f"url(#{key}face)" if i == 0 else snake[min(i, len(snake) - 1)]
                parts.append(f'<rect {anim} transform="translate({start_x} {start_y})" '
                             f'x="{rx}" y="{ry}" width="{_num(r.get("width"))}" '
                             f'height="{_num(r.get("height"))}" rx="2" fill="{fill}"/>')
                continue
            colour = levels[int(levels_by_name[name])]
            active.append(f'<rect {anim} x="{rx}" y="{ry}" width="12" height="12" '
                          f'rx="2" fill="{colour}"/>')
        right = max(right, int(float(rx)) + 14)

    if not parts or not (empty or active):
        raise ValueError("Missing calendar or snake segments")
    view = f"{left} {top} {right-left} {bottom-top}"
    # Only occupied cells get the soft LED halo, never the board or the face.
    glow = halo = ""
    if mode == "night" and active:
        glow = (f'<filter id="{key}led" color-interpolation-filters="sRGB">'
                '<feGaussianBlur stdDeviation="1.7"/>'
                '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        halo = f' filter="url(#{key}led)"'
    description = ("逐日贡献日历与贪吃蛇动画" if lang == "zh-CN"
                   else "Daily contribution calendar with an animated snake")
    return (
        f'<svg {pos} viewBox="{view}" xmlns="http://www.w3.org/2000/svg">'
        f'<desc>{description}</desc>'
        f'<style>{"".join(rules)}</style><defs>{glow}'
        f'<pattern id="{key}face" width="1" height="1" viewBox="0 0 14 14">'
        f'<path fill="{snake[0]}" d="M0 0h14v14H0z"/>'
        '<path fill="#352342" d="M3 4h2v3H3zm6 0h2v3H9z"/>'
        f'<path fill="{blush}" d="M1 8h3v2H1zm9 0h3v2h-3z"/>'
        '</pattern></defs>'
        f'<g fill="{levels[0]}">{"".join(empty)}</g>'
        f'<g{halo}>{"".join(active)}</g>{"".join(parts)}</svg>'
    )
