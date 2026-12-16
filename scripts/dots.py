import json, os, sys, random, datetime, urllib.request

LOGIN = os.environ.get("GH_LOGIN", "Anikagarg-681")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT = os.environ.get("OUT", "assets/contributions.svg")

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{ contributionDays{ date contributionCount contributionLevel } }
      }
    }
  }
}"""

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": "bearer " + TOKEN, "Content-Type": "application/json", "User-Agent": "dots-graph"},
    )
    with urllib.request.urlopen(req) as r:
        d = json.load(r)
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(day["date"], day["contributionCount"], LEVELS[day["contributionLevel"]]) for day in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks

def render(total, weeks):
    cell, r, pad_l, pad_t = 17, 5.6, 56, 104
    cols = len(weeks)
    W = pad_l + cols * cell + 40
    H = pad_t + 7 * cell + 62
    colors = ["#2a1747", "#6d28d9", "#9333ea", "#c084fc", "#f0abfc"]
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    o.append('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0716"/><stop offset="1" stop-color="#1a0b33"/></linearGradient>'
             '<linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c084fc"/></linearGradient></defs>')
    o.append(f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)" stroke="#4c1d95" stroke-opacity="0.6"/>')
    o.append(f'<text x="28" y="44" font-family="Segoe UI, Arial, sans-serif" font-size="22" font-weight="700" fill="url(#t)">{total} contributions in the last year</text>')
    o.append('<text x="28" y="66" font-family="Courier New, monospace" font-size="12" letter-spacing="2" fill="#a78bfa">EVERY DOT IS A DAY OF BUILDING</text>')
    months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    last_m = None
    for i, col in enumerate(weeks):
        if not col: continue
        dt = datetime.date.fromisoformat(col[0][0])
        if dt.month != last_m and dt.day <= 14:
            o.append(f'<text x="{pad_l + i*cell}" y="{pad_t-12}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#a78bfa">{months[dt.month-1]}</text>')
            last_m = dt.month
    for di, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        o.append(f'<text x="24" y="{pad_t + di*cell + cell/2 + 4}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#a78bfa">{name}</text>')
    for i, col in enumerate(weeks):
        for (date, n, lvl) in col:
            dt = datetime.date.fromisoformat(date)
            row = (dt.weekday() + 1) % 7
            cx = pad_l + i * cell + cell / 2
            cy = pad_t + row * cell + cell / 2
            rad = r if lvl else r - 1.4
            title = f'<title>{n} contributions on {date}</title>'
            if lvl >= 2:
                delay = (i * 0.07) % 5
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{colors[lvl]}">{title}'
                         f'<animate attributeName="opacity" values="1;0.55;1" dur="3.2s" begin="{delay:.2f}s" repeatCount="indefinite"/></circle>')
            else:
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{colors[lvl]}">{title}</circle>')
    ly = H - 26
    lx = W - 40 - 5 * 22 - 70
    o.append(f'<text x="{lx}" y="{ly+4}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#a78bfa">Less</text>')
    for k in range(5):
        o.append(f'<circle cx="{lx+38+k*20}" cy="{ly}" r="5.2" fill="{colors[k]}"/>')
    o.append(f'<text x="{lx+38+5*20}" y="{ly+4}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#a78bfa">More</text>')
    o.append('</svg>')
    return "\n".join(o)

if __name__ == "__main__":
    total, weeks = fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(total, weeks))
    print("wrote", OUT, "total", total)
