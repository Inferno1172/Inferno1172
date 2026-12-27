"""Render a compact, theme-aware GitHub profile activity dashboard.

Source: the GitHub GraphQL contribution calendar; no coding-hours estimates,
private repository content, personal access token or third-party stats service.
"""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import calendar
import json
import math
import os
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

WIDTH, HEIGHT = 410, 188
PALETTES = {
    "light": dict(bg="#ffffff", border="#d0d7de", fg="#24292f", muted="#57606a",
                  grid="#eaeef2", green="#2da44e", purple="#8250df", faint="#eaeef2"),
    "dark": dict(bg="#0d1117", border="#30363d", fg="#e6edf3", muted="#8b949e",
                 grid="#21262d", green="#3fb950", purple="#a78bfa", faint="#21262d"),
}
FONT = "system-ui,-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif"

def month_keys(today):
    """Return the current calendar month and its previous eleven months."""
    n = today.year * 12 + today.month - 1
    return [(idx // 12, idx % 12 + 1) for idx in range(n - 11, n + 1)]

def fetch_calendar(owner, token, today=None):
    now = datetime.now(timezone.utc)
    today = today or now.date()
    keys = month_keys(today)
    first = date(*keys[0], 1)
    query = """query($login:String!,$from:DateTime!,$to:DateTime!){
      user(login:$login){contributionsCollection(from:$from,to:$to){
        contributionCalendar{weeks{contributionDays{date contributionCount}}}
      }}
    }"""
    payload = json.dumps({"query": query, "variables": {
        "login": owner, "from": first.isoformat() + "T00:00:00Z",
        "to": now.isoformat().replace("+00:00", "Z")
    }}).encode()
    req = Request("https://api.github.com/graphql", data=payload, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "User-Agent": "profile-activity-dashboard"
    })
    with urlopen(req, timeout=45) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub contribution calendar query failed")
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    values = {date.fromisoformat(d["date"]): int(d["contributionCount"])
              for week in weeks for d in week["contributionDays"]}
    expected_days = (today - first).days + 1
    # The API may include padding days; do not count days outside the period.
    missing = [first + timedelta(days=i) for i in range(expected_days - 1)
               if first + timedelta(days=i) not in values]
    if missing:
        raise RuntimeError("GitHub contribution calendar is incomplete; preserving previous graphics")
    return {d: n for d, n in values.items() if first <= d <= today}

def summarize(values, today):
    keys = month_keys(today)
    counts = Counter()
    weekday_days = [0]*7
    run = longest = 0
    previous = None
    for d, count in sorted(values.items()):
        if (d.year, d.month) not in keys or d > today:
            continue
        counts[(d.year, d.month)] += count
        if count:
            weekday_days[d.weekday()] += 1
            run = run + 1 if previous is not None and d - previous == timedelta(days=1) else 1
            longest = max(longest, run)
            previous = d
    months = [counts[k] for k in keys]
    return dict(keys=keys, months=months, total=sum(months), active=sum(weekday_days),
                longest=longest, weekdays=weekday_days)

def text(x, y, label, color, size=12, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{FONT}" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">'
            f'{escape(str(label))}</text>')

def rect(x, y, w, h, fill, rx=0, stroke=None):
    stroke = f' stroke="{stroke}"' if stroke else ""
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}"{stroke}/>'

def line(x1, y1, x2, y2, stroke):
    return f'<path d="M{x1} {y1}H{x2}" stroke="{stroke}"/>' if y1 == y2 else f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{stroke}"/>'

def card(p, title, desc):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
            rect(.5, .5, WIDTH-1, HEIGHT-1, p["bg"], 8, p["border"])]

def render_monthly(s, p):
    keys, values = s["keys"], s["months"]
    period = f"{calendar.month_abbr[keys[0][1]]} {keys[0][0]} – {calendar.month_abbr[keys[-1][1]]} {keys[-1][0]}"
    out = card(p, "Monthly visible contributions", period + "; " + ", ".join(f"{calendar.month_abbr[k[1]]}: {n}" for k,n in zip(keys,values)))
    out += [text(16, 23, "monthly activity", p["fg"], 14, 600),
            text(16, 40, f"visible contributions · {period}", p["muted"], 11)]
    left, right, top, bottom = 32, 394, 63, 154
    peak = max(values + [1])
    power = 10 ** math.floor(math.log10(peak))
    step = next((v*power for v in (1,2,5,10) if v*power >= peak), power*10)
    ceiling = max(2, step)
    for f in (0, .5, 1):
        y = bottom - (bottom-top)*f
        out.append(line(left, y, right, y, p["grid"]))
        if f in (0, 1):
            out.append(text(left-5, y+3.5, int(ceiling*f), p["muted"], 9, anchor="end"))
    dx = (right-left)/12
    for i, ((year, month), val) in enumerate(zip(keys, values)):
        x = left+dx*(i+.5)
        h = max(1.5, (bottom-top)*val/ceiling)
        color = p["purple"] if i == 11 else p["green"]
        out.append(rect(x-8, bottom-h, 16, h, color if val else p["faint"], 3))
        if val:
            out.append(text(x, bottom-h-5, val, p["muted"], 10, 500, "middle"))
        out.append(text(x, 173, calendar.month_abbr[month], p["purple"] if i == 11 else p["muted"], 9, 500, "middle"))
    return "".join(out) + "</svg>"

def render_rhythm(s, p):
    out = card(p, "Profile contribution consistency",
               f"{s['total']} visible contributions, {s['active']} active days, {s['longest']} day longest streak. Active days by weekday: " + ", ".join(f"{calendar.day_abbr[i]} {n}" for i,n in enumerate(s["weekdays"])))
    out += [text(16, 23, "consistency", p["fg"], 14, 600),
            text(16, 40, "profile activity · same period", p["muted"], 11)]
    for x, val, label in [(16, s["total"], "contributions"), (148, s["active"], "active days"), (280, s["longest"], "longest streak")]:
        out += [text(x, 76, f"{val:,}", p["purple"] if x==16 else p["fg"], 27, 650),
                text(x, 93, label, p["muted"], 11)]
    out += [line(16, 106, 394, 106, p["grid"]), text(16, 121, "active days by weekday", p["muted"], 11, 500)]
    peak = max(s["weekdays"] + [1])
    dx = 378/7
    for i, val in enumerate(s["weekdays"]):
        x = 16+dx*(i+.5)
        h = 29*val/peak
        out.append(rect(x-15, 158-29, 30, 29, p["faint"], 3))
        if val:
            out.append(rect(x-15, 158-h, 30, h, p["purple"], 3))
        out.append(text(x, 175, f"{calendar.day_abbr[i]} {val}", p["muted"], 10, 500, "middle"))
    return "".join(out) + "</svg>"

def render_dashboard(values, today, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    data = summarize(values, today)
    for theme, p in PALETTES.items():
        suffix = "-dark" if theme == "dark" else ""
        (output/f"activity-monthly{suffix}.svg").write_text(render_monthly(data,p),encoding="utf-8")
        (output/f"activity-rhythm{suffix}.svg").write_text(render_rhythm(data,p),encoding="utf-8")
    print(f"Profile activity: {data['total']} contributions, {data['active']} active days, {data['longest']} day longest streak")

if __name__ == "__main__":
    today = datetime.now(timezone.utc).date()
    values = fetch_calendar(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GH_TOKEN"], today)
    render_dashboard(values, today, "dist")
