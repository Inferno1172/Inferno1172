"""Draw the profile artwork: header, buttons, tech grid, snake and stats.

Text is converted to outlines, so it looks the same on every device.
Fonts (both OFL-1.1): Geist Pixel and Departure Mono, read from ./fonts.
"""
import math
import os
import random
import re
from datetime import datetime, timezone
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = Path("dist")
FONTS = {k: TTFont(f"fonts/{k}.woff2") for k in ("dot", "square", "mono")}
THEMES = {
    "light": dict(fg="#1f2328", mut="#6a717a", line="#d5d9de", cell="#eceef1", acc="#e8470a",
                  levels=["#c9ced4", "#9aa1a9", "#6a717a", "#3a4048"]),
    "dark": dict(fg="#e8ebef", mut="#8d96a0", line="#2c323a", cell="#1b2027", acc="#ff6a2b",
                 levels=["#3a424c", "#5c6672", "#8d96a0", "#c5ccd4"]),
}
SNK = ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39", "#8b5cf6"]

def width(font, s, size):
    f = FONTS[font]
    glyphs, cmap = f.getGlyphSet(), f.getBestCmap()
    return sum(glyphs[cmap[ord(c)]].width for c in s) * size / f["head"].unitsPerEm

def text(font, s, x, y, size, fill, anchor=0):
    f = FONTS[font]
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    x -= width(font, s, size) * anchor
    pen = SVGPathPen(glyphs, lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = glyphs[cmap[ord(c)]]
        g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += g.width * k
    return path(fill, pen.getCommands())

def path(fill, d, extra=""):
    return f'<path fill="{fill}" d="{d}"{extra}/>'

def sq(points, s):
    return "".join(f"M{x:.0f} {y:.0f}h{s}v{s}h-{s}z" for x, y in points)

def svg(w, h, title, body, css=""):
    css = css and f"<style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img"><title>{title}</title>{css}{body}</svg>')

# header: a small network reading the letters m, o, i, z (2 hex digits per row)
LETTERS = {"m": "0000d26d49494949", "o": "003846828182463c", "i": "080800301010120c", "z": "007e04083c2042fe"}

def network(p, ox, oy):
    total, rnd, css = 9.6, random.Random(5), ".g,.p,.n,.r{opacity:0}.o{opacity:1}"
    column = lambda x, n: [(ox + x, oy + 107 + (k - (n - 1) / 2) * 48) for k in range(n)]
    layers = [[(ox + 86, oy + 107 + k * 26) for k in (-1, 0, 1)], column(162, 5), column(246, 4), column(326, 4)]
    at = lambda t: f'style="animation-delay:{t - total:.2f}s"'

    def edge(a, b):
        n = int(math.dist(a, b) // 8)
        pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, k / n) for k in range(1, n)]
        return [q for q in pts if all(math.dist(q[:2], c) > 14 for l in layers[1:] for c in l)]

    node = lambda c: f"M{c[0] - 4:.0f} {c[1] - 8:.0f}h8v4h4v8h-4v4h-8v-4h-4v-8h4z"
    grid = [(ox + c * 10, oy + 67 + r * 10) for r in range(8) for c in range(8)]
    faint = [(x - 1, y - 1) for a, b in zip(layers, layers[1:]) for s in a for e in b for x, y, _ in edge(s, e)]
    body = path(p["cell"], sq(grid, 8)) + path(p["line"], sq(faint, 2))
    body += path(p["mut"], "".join(node(c) for l in layers[1:] for c in l))
    for ch, (x, y) in zip("moiz", layers[3]):
        body += text("mono", ch, x + 17, y + 6, 22, p["mut"])
    for k, ch in enumerate("moiz"):
        t0, first = k * total / 4, " o" if k == 0 else ""
        rows = [int(LETTERS[ch][i:i + 2], 16) for i in range(0, 16, 2)]
        lit = [c for i, c in enumerate(grid) if rows[i // 8] >> (7 - i % 8) & 1]
        body += path(p["fg"], sq(lit, 8), f' class="g{first}" {at(t0)}')
        on = [[0, 1, 2], rnd.sample(range(5), 3), rnd.sample(range(4), 2), [k]]
        for q in range(3):
            start, steps = t0 + .35 + q * .45, {}
            for s in on[q]:
                for e in on[q + 1]:
                    for x, y, f in edge(layers[q][s], layers[q + 1][e]):
                        steps.setdefault(int(f * 9), []).append((x - 2, y - 2))
            for f, pts in sorted(steps.items()):
                body += path(p["acc"], sq(pts, 4), f' class="p" {at(start + f * .05)}')
            nodes = path(p["acc"], "".join(node(layers[q + 1][e]) for e in on[q + 1]))
            if q == 2:
                nodes += text("mono", ch, layers[3][k][0] + 17, layers[3][k][1] + 6, 22, p["acc"])
            body += f'<g class="{"r" + first if q == 2 else "n"}" {at(start + .45)}>{nodes}</g>'
    frames = {"g": "0%{opacity:1}25%,100%{opacity:0}", "n": "0%{opacity:1}6%{opacity:.5}9%,100%{opacity:0}",
              "p": "0%{opacity:1}1.5%{opacity:.7}3%{opacity:.4}5%{opacity:.2}7%,100%{opacity:0}",
              "r": "0%{opacity:1}10%,100%{opacity:0}"}
    for name, rule in frames.items():
        css += f".{name}{{animation:{name} {total}s steps(1,end) infinite}}@keyframes {name}{{{rule}}}"
    return body, css

def header(p, narrow):
    w, h, fit = (400, 340, 398) if narrow else (860, 262, 400)
    size = 100 * fit / width("dot", "hey, im moiz!", 100)
    body, css = network(p, 16, 106) if narrow else network(p, 496, 24)
    return svg(w, h, "hey, im moiz!", body + text("dot", "hey, im moiz!", 0, 54 if narrow else 147, size, p["fg"]), css)

# tech grid: 16x16 icons, 4 hex digits per row, as (ink, grey)
ICONS = {
    "python": ("00001ff83fe83ff8380038003ff83ffc1ffc001c001c1ffc7ffc1ff800000000",
        "0000000000030000000000000000000000000000000000000000000000000000"),
    "tensorflow": ("f00ff00ff00ff00f0000000003c003c003c003c000000000f00ff00ff00ff00f",
        "0000000000000000081004200000000000000000042008100000000000000000"),
    "scikit-learn": ("0000400040604c604c00418641864c004c184018400040c640c640007fff0000",
        "0000000200040008001000200040008001000200040008001000000000000000"),
    "transformers": ("00000000018001803ffc20042004a665a665a005a005200420043ffc00000000",
        "0180018000000000000000000000000000000000000007e0000000000c300c30"),
    "pandas": ("700efbdff81f6006400280019c39bc3db81d9189818140024002300c0ff00000",
        "0000000000000000000000000000000000000000000002400180000000000000"),
    "postgresql": ("00000ff0300c700e4ff2400240024002400240024002400240024002300c0ff0",
        "0000000000000000000000000000300c0ff000000000300c0ff0000000000000"),
    "javascript": ("1ffc28022802280218020802080208020802080208020802080f0811081107fe",
        "00000000000003f0000003c0000000f8000003e0000000000000000000000000"),
    "typescript": ("000000000000ffff8001b6ddb6dd80018001800180018ff18001ffff00000000",
        "000000000000000000000000000000001b6c1b6c000000000000000000000000"),
    "react": ("0ff00420042004200420042008100810100820043ffc7ffe7efeffffffff7ffe",
        "0000000000000000010000000100004000000400000000000000000000000000"),
    "next.js": ("000000004106618671c679e67df67ffe7ffe7df679e671c66186410600000000",
        "0000000000000000000000000000000000000000000000000000000000000000"),
    "docker": ("0ff00810081008100810081008100ff0ffff818181818181818181818181ffff",
        "0000000002400240024002400000000000000000242424242424242400000000"),
    "esp32": ("0000000000001ff81008100813c813c813c813c8100810081ff8000000000000",
        "0990099009900000e00704000000e007e00700000000e0070000099009900990"),
}

def stack(p, narrow):
    w, cols = (400, 3) if narrow else (860, 6)
    gap, th, top, n = 12, 136, 92, len(ICONS)
    tw = (w - gap * (cols - 1)) // cols
    css = (f".c{{opacity:0;animation:c {n}s steps(1,end) infinite}}.o{{opacity:1}}"
           f"@keyframes c{{0%{{opacity:1}}{100 / n:.3f}%,100%{{opacity:0}}}}")
    body = text("square", "tech stack", 0, 60, 30, p["fg"])
    for i, (name, (ink, grey)) in enumerate(ICONS.items()):
        x, y = i % cols * (tw + gap), top + i // cols * (th + gap)
        bits = lambda s: sq([(x + (tw - 64) // 2 + c * 4, y + 20 + r * 4) for r in range(16) for c in range(16)
                             if int(s[r * 4:r * 4 + 4], 16) >> (15 - c) & 1], 4)
        r, b = x + tw, y + th
        frame = (f"M{x + 4} {y}H{r - 4}v2H{x + 4}zM{x + 4} {b - 2}H{r - 4}v2H{x + 4}z"
                 f"M{x} {y + 4}h2V{b - 4}h-2zM{r - 2} {y + 4}h2V{b - 4}h-2z"
                 + sq([(x + 2, y + 2), (r - 4, y + 2), (x + 2, b - 4), (r - 4, b - 4)], 2))
        label = lambda c: text("mono", name, x + tw / 2, y + 114, 14 if narrow else 15, c, .5)
        body += path(p["line"], frame) + path(p["mut"], bits(grey)) + path(p["fg"], bits(ink)) + label(p["fg"])
        body += (f'<g class="c{"" if i else " o"}" style="animation-delay:{i - n}s">'
                 f'{path(p["acc"], frame + bits(ink))}{label(p["acc"])}</g>')
    return svg(w, top + n // cols * (th + gap) - gap, "tech stack: " + ", ".join(ICONS), body, css)

def stats(p, narrow, s):
    w, h = (400, 480) if narrow else (860, 212)
    body, totals = "", [(s["total"], "contributions"), (s["active"], "active days"), (s["longest"], "longest streak")]
    for i, (n, label) in enumerate(totals):
        x, y = ((0, 150, 270)[i], 66) if narrow else (0, 62 + i * 62)
        body += text("dot", str(n), x, y, 50 if narrow else 44, p["fg"])
        body += text("mono", label, x if narrow else 112, y + 22 if narrow else y - 2, 13, p["mut"])

    def bars(title, x0, base, values, labels, step, per, accent):
        out = text("mono", title, x0, base - 122, 13, p["mut"])
        for i, (v, label) in enumerate(zip(values, labels)):
            x, n = x0 + i * step, math.ceil(v / per)
            cells = [(x + c * 9, base - 9 - r * 9) for r in range(12) for c in (0, 1)]
            out += path(p["cell"], sq(cells[n * 2:], 7)) + path(p["acc"] if i == accent else p["fg"], sq(cells[:n * 2], 7))
            out += text("mono", label, x + 8, base + 18, 11, p["mut"], .5)
        return out

    names = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    days = "mon tue wed thu fri sat sun".split() if narrow else "mtwtfss"
    body += bars("by month", 0 if narrow else 262, 260 if narrow else 182, s["months"],
                 [names[m - 1] for _, m in s["keys"]], 33.4 if narrow else 31, max(s["months"] + [1]) / 12, 11)
    body += bars("active days by weekday", 0 if narrow else 676, 440 if narrow else 182, s["weekdays"],
                 days, 57 if narrow else 27.5, max(1, max(s["weekdays"]) / 12), -1)
    title = f'{s["total"]} contributions, {s["active"]} active days, longest streak {s["longest"]} days'
    return svg(w, h, title, body)

def button(p, label):
    w = round(width("mono", label, 16.5)) + 52
    edge = (f"M4 1H{w - 4}M{w - 1} 4V32M{w - 4} 35H4M1 32V4M3 2v2M3 32v2M{w - 3} 2v2M{w - 3} 32v2")
    arrow = [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3), (2, 1), (1, 2), (0, 3)]
    return svg(w, 36, label, f'<path d="{edge}" stroke="{p["fg"]}" stroke-width="2"/>'
               + text("mono", label, 14, 24, 16.5, p["fg"])
               + path(p["acc"], sq([(w - 25 + 3 * x, 12 + 3 * y) for x, y in arrow], 3)))

def main(summary):
    snake = re.sub(r' rx="[^"]*"', "", (OUT / "github-snake.svg").read_text())
    for theme, p in THEMES.items():
        art = {f"link-{n}": button(p, n) for n in ("linkedin", "instagram")}
        art["heading-activity"] = svg(400, 72, "activity", text("square", "activity", 0, 60, 30, p["fg"]))
        colours = dict(zip(SNK, [p["cell"], *p["levels"], p["acc"]]))
        art["snake"] = re.sub("|".join(SNK), lambda m: colours[m[0].lower()], snake, flags=re.I)
        for size, narrow in (("", False), ("-narrow", True)):
            art["header" + size] = header(p, narrow)
            art["stack" + size] = stack(p, narrow)
            art["stats" + size] = stats(p, narrow, summary)
        for name, content in art.items():
            (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")

if __name__ == "__main__":
    from render_activity import fetch_calendar, summarize
    today = datetime.now(timezone.utc).date()
    main(summarize(fetch_calendar(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GH_TOKEN"], today), today))
