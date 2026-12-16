
import os
import json
import urllib.request
from pathlib import Path
from datetime import date, timedelta
from xml.sax.saxutils import escape

USERNAME = "Anikagarg-681"
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($username: String!) {
  user(login: $username) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

payload = json.dumps({
    "query": QUERY,
    "variables": {"username": USERNAME}
}).encode()

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(result["errors"])

weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
days = [day for week in weeks for day in week["contributionDays"]]

W, H = 1000, 300
LEFT, TOP, BOTTOM = 45, 55, 245
MAX_VALUE = max(1, max(d["contributionCount"] for d in days))

coords = []
for i, day in enumerate(days):
    x = LEFT + i * (900 / max(1, len(days) - 1))
    y = BOTTOM - (day["contributionCount"] / MAX_VALUE) * 165
    coords.append((x, y))

path = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in coords)
area = path + f" L {coords[-1][0]:.2f},{BOTTOM} L {coords[0][0]:.2f},{BOTTOM} Z"

svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
viewBox="0 0 {W} {H}" width="1000" height="300">
<defs>
  <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#9333EA" stop-opacity=".45"/>
    <stop offset="100%" stop-color="#9333EA" stop-opacity=".02"/>
  </linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="3" result="blur"/>
    <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
<rect width="100%" height="100%" rx="12" fill="#21152F"/>
<text x="500" y="30" fill="#D8A7FF" font-size="20"
text-anchor="middle" font-family="Arial">Anika's Contribution Activity</text>
{''.join(f'<line x1="{LEFT}" y1="{y}" x2="950" y2="{y}" stroke="#59416A" stroke-dasharray="3 5"/>' for y in [80,120,160,200,245])}
<path d="{area}" fill="url(#fill)"/>
<path d="{path}" fill="none" stroke="#A855F7"
stroke-width="1.5" stroke-linecap="round"
stroke-linejoin="round" filter="url(#glow)"
stroke-dasharray="5000" stroke-dashoffset="5000">
  <animate attributeName="stroke-dashoffset" from="5000" to="0"
  dur="4s" fill="freeze"/>
</path>
<text x="500" y="280" fill="#D8C7E8" font-size="12"
text-anchor="middle" font-family="Arial">Last 12 months · Daily contributions</text>
</svg>
"""

output = Path("assets/activity-graph.svg")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(svg, encoding="utf-8")

print(f"Graph generated successfully: {output}")
