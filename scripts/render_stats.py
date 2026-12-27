"""Render a small, self-hosted profile card using public GitHub data."""
import json
import os
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "Inferno1172")
headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-arcade"}
if os.environ.get("GH_TOKEN"):
    headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]

def get(url):
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)

repos = []
page = 1
while True:
    batch = get(f"https://api.github.com/users/{owner}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"] and r["name"].lower() != owner.lower())
    if len(batch) < 100:
        break
    page += 1

# The public contribution calendar is the same source represented in the arcade.
calendar = None
if os.environ.get("GH_TOKEN"):
    try:
        payload = json.dumps({
            "query": "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}",
            "variables": {"login": owner},
        }).encode()
        request = Request("https://api.github.com/graphql", data=payload,
                          headers={**headers, "Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            result = json.load(response)
        calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except (OSError, KeyError, TypeError, ValueError):
        # Do not display invented contribution counts when the API is unavailable.
        calendar = None

languages = Counter(r["language"] or "Unclassified" for r in repos)
counts = languages.most_common(4 if len(languages) <= 4 else 3)
other = len(repos) - sum(n for _, n in counts)
if other:
    counts.append(("Other", other))

colors = ("#ffdc55", "#62dfff", "#ff7caf", "#9a8fff")
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 168" role="img" aria-labelledby="title desc">',
         '<title id="title">High scores — public GitHub projects</title>',
         '<desc id="desc">Public project repositories, GitHub activity and primary repository languages.</desc>',
         '<rect x="0.5" y="0.5" width="859" height="167" rx="12" fill="#0d1428" stroke="#263b75"/>',
         '<path d="M14 46H846" stroke="#263b75" stroke-dasharray="4 5"/>',
         '<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace">',
         '<text x="24" y="30" font-size="17" font-weight="700" fill="#ffdc55" letter-spacing="2">HIGH SCORES</text>',
         '<text x="836" y="29" text-anchor="end" font-size="11" fill="#9baad0">PUBLIC GITHUB DATA</text>']

if calendar is not None:
    activity = calendar["totalContributions"]
    active_days = sum(day["contributionCount"] > 0 for week in calendar["weeks"] for day in week["contributionDays"])
    metrics = [(24, "PUBLIC CONTRIBUTIONS", activity, colors[0]),
               (174, "ACTIVE DAYS", active_days, colors[1]),
               (324, "PROJECT REPOS", len(repos), colors[2])]
else:
    metrics = [(24, "PROJECT REPOS", len(repos), colors[0]),
               (174, "LANGUAGES", len(languages), colors[1]),
               (324, "FORKS", sum(r["forks_count"] for r in repos), colors[2])]
for x, label, value, color in metrics:
    parts += [f'<text x="{x}" y="92" font-weight="700" font-size="38" fill="{color}">{value:,}</text>',
              f'<text x="{x}" y="114" font-size="11" fill="#b5c0de">{label}</text>']
if calendar is not None:
    parts.append('<text x="24" y="141" font-size="10" fill="#8795bb">PUBLIC ACTIVITY · LAST 12 MONTHS</text>')
parts += ['<path d="M465 61V145" stroke="#263b75"/>',
          '<text x="488" y="73" font-size="11" font-weight="700" fill="#c8d5fa">REPOSITORY LANGUAGE MIX</text>']
x = 488
for i, (name, n) in enumerate(counts):
    w = 348 * n / max(len(repos), 1)
    parts.append(f'<rect x="{x:.2f}" y="84" width="{w:.2f}" height="9" fill="{colors[i]}"/>')
    x += w
for i, (name, n) in enumerate(counts):
    x = 488 + (i % 2) * 174
    y = 116 + (i // 2) * 21
    parts += [f'<rect x="{x}" y="{y-8}" width="7" height="7" fill="{colors[i]}"/>',
              f'<text x="{x+13}" y="{y}" font-size="11" fill="#b5c0de">{escape(name)} · {n}</text>']
parts += ['</g></svg>']
Path("dist").mkdir(exist_ok=True)
Path("dist/arcade-stats.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")
