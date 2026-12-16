import json, os, sys, random, datetime, urllib.request
from collections import OrderedDict

LOGIN = os.environ.get("GH_LOGIN", "Anikagarg-681")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT = os.environ.get("OUT", "assets/contributions.svg")

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{ contributionDays{ date contributionCount } }
      }
    }
  }
}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": "bearer " + TOKEN, "Content-Type": "application/json", "User-Agent": "dots-graph"},
    )
    with urllib.request.urlopen(req) as r:
        d = json.load(r)
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(x["date"], x["contributionCount"]) for w in cal["weeks"] for x in w["contributionDays"]]
    return cal["totalContributions"], days

def nice_max(v):
    for s in (4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100):
        if v <= s: return s
    return int(v) + 10

def render(total, days):
    months = OrderedDict()
    for date, n in days:
        months.setdefault(date[:7], []).append((date, n))
    keys = list(months.keys())[-12:]
    names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    W, H = 1000, 452
    L, R, T, B = 74, 36, 110, 96
    pw, ph = W - L - R, H - T - B
    colw = pw / len(keys)

    maxday = max((n for k in keys for _, n in months[k]), default=1) or 1
    ymax = nice_max(maxday)
    totals = [sum(n for _, n in months[k]) for k in keys]
    tmax = max(totals) or 1
    def y(v): return T + ph - (v / ymax) * ph
    def ty(t): return T + ph - (t / tmax) * ph * 0.82 - 6

    allpos = sorted(n for k in keys for _, n in months[k] if n > 0)
    hi = allpos[int(len(allpos) * 0.7)] if allpos else 1

    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, Arial, sans-serif">')
    o.append('<defs>'
             '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0716"/><stop offset="1" stop-color="#1a0b33"/></linearGradient>'
             '<linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c084fc"/></linearGradient>'
             '<filter id="gl" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3.5"/></filter>'
             '</defs>')
    o.append(f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)" stroke="#4c1d95" stroke-opacity="0.6"/>')
    o.append(f'<text x="{W/2}" y="46" text-anchor="middle" font-size="26" font-weight="700" fill="url(#t)">{total} contributions, month by month</text>')
    o.append(f'<text x="{W/2}" y="72" text-anchor="middle" font-size="13" fill="#a78bfa" letter-spacing="1.5">EACH DOT IS A DAY OF BUILDING  ·  THE LINE IS THE MONTHLY TOTAL</text>')

    step = max(1, ymax // 5)
    t = 0
    while t <= ymax:
        yy = y(t)
        o.append(f'<line x1="{L}" y1="{yy}" x2="{W-R}" y2="{yy}" stroke="#a78bfa" stroke-opacity="{0.45 if t == 0 else 0.12}" stroke-width="1"/>')
        o.append(f'<text x="{L-12}" y="{yy+4}" text-anchor="end" font-size="11" fill="#a78bfa">{t}</text>')
        t += step

    pts = []
    for i, k in enumerate(keys):
        cx = L + colw * i + colw / 2
        yy, mm = int(k[:4]), int(k[5:])
        data = months[k]
        active = [(d, n) for d, n in data if n > 0]
        peak = max((n for _, n in active), default=0)
        groups = {}
        for d, n in active:
            groups.setdefault(n, []).append(d)
        peak_done = False
        for n, ds in groups.items():
            m = len(ds)
            gap = 11
            for j, d in enumerate(ds):
                dx = (j - (m - 1) / 2) * gap
                px, py = cx + dx, y(n)
                if n == peak and not peak_done:
                    peak_done = True
                    o.append(f'<circle cx="{px}" cy="{py}" r="9" fill="#f0abfc" opacity="0.7" filter="url(#gl)"/>')
                    o.append(f'<circle cx="{px}" cy="{py}" r="6.5" fill="#f0abfc" stroke="#ffffff" stroke-width="1.2"><title>{n} contributions on {d} (busiest day)</title></circle>')
                elif n >= hi:
                    o.append(f'<circle cx="{px}" cy="{py}" r="5.5" fill="#a855f7" stroke="#e9d5ff" stroke-width="0.8" opacity="0.95"><title>{n} contributions on {d}</title></circle>')
                else:
                    o.append(f'<circle cx="{px}" cy="{py}" r="5" fill="#9a92b5" opacity="0.55"><title>{n} contributions on {d}</title></circle>')
        pts.append((cx, ty(totals[i]), totals[i]))
        o.append(f'<text x="{cx}" y="{H-B+24}" text-anchor="middle" font-size="12.5" font-weight="600" fill="#e9d5ff">{names[mm-1]}</text>')
        o.append(f'<text x="{cx}" y="{H-B+41}" text-anchor="middle" font-size="11" fill="#fb7185">{totals[i]} total</text>')
        o.append(f'<text x="{cx}" y="{H-B+57}" text-anchor="middle" font-size="10.5" fill="#a78bfa">{len(active)} active days</text>')

    path = "M" + " L".join(f"{x:.1f},{yv:.1f}" for x, yv, _ in pts)
    o.append(f'<path d="{path}" fill="none" stroke="#fb7185" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
             '<animate attributeName="stroke-dashoffset" from="1" to="0" dur="2.2s" fill="freeze"/></path>')
    for x, yv, tot in pts:
        o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="6.5" fill="#fb7185" stroke="#0b0716" stroke-width="2"/>')
    o.append('</svg>')
    return "\n".join(o)

if __name__ == "__main__":
    total, days = fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(total, days))
    print("wrote", OUT, "total", total)
