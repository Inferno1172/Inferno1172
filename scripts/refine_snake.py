"""Refine Platane/snk output: no progress strip and an entirely in-grid route."""
from collections import deque
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"
STEP = 16
BODY = 4

def route(cells, food):
    # Start with four adjacent cells. Prefer an empty strip near the left.
    options = []
    for x, y in sorted(cells):
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            body = tuple((x + dx * i, y + dy * i) for i in range(BODY))
            if set(body) <= cells:
                options.append(body)
    assert options, "Contribution grid is too small"
    body = min(options, key=lambda b: (sum(p in food for p in b), b[0][0], b[0][1]))
    states = [body]
    remaining = food - set(body)
    eaten = {p: 0 for p in food & set(body)}

    # Search complete body states, not just the head. A move may enter only
    # an actual calendar cell and may not hit a non-moving body segment.
    while remaining:
        queue = deque([body])
        parents = {body: None}
        target = None
        while queue:
            state = queue.popleft()
            if state[0] in remaining:
                target = state
                break
            x, y = state[0]
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                head = (x + dx, y + dy)
                if head not in cells or head in state[:-1]:
                    continue
                nxt = (head,) + state[:-1]
                if nxt not in parents:
                    parents[nxt] = state
                    queue.append(nxt)
        assert target is not None, "No in-bounds route to remaining contributions"
        path = []
        while parents[target] is not None:
            path.append(target)
            target = parents[target]
        for state in reversed(path):
            states.append(state)
            if state[0] in remaining:
                remaining.remove(state[0])
                eaten[state[0]] = len(states) - 1
        body = states[-1]

    assert set(eaten) == food
    for a, b in zip(states, states[1:]):
        assert abs(a[0][0] - b[0][0]) + abs(a[0][1] - b[0][1]) == 1
        assert b[1:] == a[:-1]
    assert all(len(set(s)) == BODY and set(s) <= cells for s in states)
    return states, eaten

def render(path):
    root = ET.parse(path).getroot()
    style = root.find(NS + "style").text
    colors = dict(re.findall(r"--(c[0-4]|cs):([^;}]+)", style))
    levels = dict(re.findall(r"\.c\.(c[0-9a-z]+)\{fill:var\(--(c[1-4])\)", style))
    grid = {}
    for rect in root.findall(NS + "rect"):
        classes = rect.attrib.get("class", "").split()
        if not classes or classes[0] != "c":
            continue
        x, y = int(rect.attrib["x"]), int(rect.attrib["y"])
        grid[((x - 2) // STEP, (y - 2) // STEP)] = levels.get(classes[1], "c0") if len(classes) > 1 else "c0"

    assert grid and len(grid) >= 350
    assert all(level in colors for level in grid.values())
    food = {p for p, level in grid.items() if level != "c0"}
    states, eaten = route(set(grid), food)
    frames = max(len(states) + 12, 40)
    duration = max(12, frames * .12)
    width, height = (max(p[0] for p in grid) + 1) * STEP, (max(p[1] for p in grid) + 1) * STEP

    def pct(frame):
        return f"{100 * frame / frames:.5f}%"

    css = [f".snake{{animation-duration:{duration:.3f}s;animation-iteration-count:infinite;animation-timing-function:linear;fill:{colors['cs']}}}",
           f".food{{animation-duration:{duration:.3f}s;animation-iteration-count:infinite;animation-timing-function:steps(1,end)}}"]
    rects = []
    for index, (pos, level) in enumerate(sorted(grid.items())):
        x, y = pos
        color = colors[level]
        extra = ""
        if pos in eaten:
            f = eaten[pos]
            # Eat exactly when the head arrives; restore when next loop starts.
            name = f"eat{index}"
            css.append(f"@keyframes {name}{{0%{{fill:{color}}}{pct(max(f,1))},100%{{fill:{colors['c0']}}}}}")
            extra = f' class="food" style="animation-name:{name}"'
        rects.append(f'<rect x="{x * STEP + 2}" y="{y * STEP + 2}" width="12" height="12" rx="2" fill="{color}"{extra}/>')
    for i in reversed(range(BODY)):
        # Each segment stays on actual calendar cells. During the final hold
        # the snake fades, then reappears at its initial valid position.
        keyframes = []
        for j, state in enumerate(states):
            x, y = state[i]
            keyframes.append(f"{pct(j)}{{transform:translate({x * STEP}px,{y * STEP}px)}}")
        x, y = states[-1][i]
        keyframes.append(f"{pct(frames-8)},100%{{transform:translate({x * STEP}px,{y * STEP}px)}}")
        css.append(f"@keyframes move{i}{{{''.join(keyframes)}}}")
        size = (14.4, 12.3, 10.8, 9.9)[i]
        off = (STEP - size) / 2
        x0, y0 = states[0][i]
        rects.append(f'<rect class="snake" x="{off:.2f}" y="{off:.2f}" width="{size}" height="{size}" rx="{size/3:.2f}" transform="translate({x0 * STEP} {y0 * STEP})" style="animation-name:move{i}"/>')
    css.append(f".player{{animation:reset {duration:.3f}s linear infinite}}@keyframes reset{{0%{{opacity:0}}{pct(2)}{{opacity:1}}{pct(frames-8)}{{opacity:1}}100%{{opacity:0}}}}")
    css.append("@media (prefers-reduced-motion:reduce){.snake,.food,.player{animation:none!important}.player{opacity:1}}")

    content = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title">'
        '<title id="title">Contribution snake</title><desc>GitHub public contribution grid from Platane/snk; snake remains inside the calendar.</desc>'
        f'<style>{"".join(css)}</style>{"".join(rects[:-BODY])}<g class="player">{"".join(rects[-BODY:])}</g></svg>'
    )
    ET.fromstring(content)
    path.write_text(content, encoding="utf-8")
    print(f"{path}: {len(grid)} cells, {len(food)} contribution cells, {len(states)} in-bounds frames")

if __name__ == "__main__":
    for filename in sys.argv[1:]:
        render(Path(filename))
