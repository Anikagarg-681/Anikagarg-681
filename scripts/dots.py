import json, os, datetime, urllib.request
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
    for s in (4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300, 400, 500):
        if v <= s: return s
    return int(v * 1.2)

def smooth(pts):
    n = len(pts)
    if n < 3:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    h = [xs[i+1] - xs[i] for i in range(n-1)]
    d = [(ys[i+1] - ys[i]) / h[i] for i in range(n-1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i-1] * d[i] <= 0 else 2 * d[i-1] * d[i] / (d[i-1] + d[i])
    path = f"M{xs[0]:.1f},{ys[0]:.1f}"
    for i in range(n - 1):
        c1x = xs[i] + h[i] / 3; c1y = ys[i] + m[i] * h[i] / 3
        c2x = xs[i+1] - h[i] / 3; c2y = ys[i+1] - m[i+1] * h[i] / 3
        path += f" C{c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {xs[i+1]:.1f},{ys[i+1]:.1f}"
    return path

def render(total, days):
    months = OrderedDict()
    for date, n in days:
        months.setdefault(date[:7], []).append((date, n))
    keys = list(months.keys())[-12:]
    names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    totals = [sum(n for _, n in months[k]) for k in keys]
    active = [sum(1 for _, n in months[k] if n > 0) for k in keys]

    W, H = 1000, 470
    L, R, T, B = 64, 40, 128, 96
    pw, ph = W - L - R, H - T - B
    colw = pw / len(keys)
    ymax = nice_max(max(totals) or 1)
    def y(v): return T + ph - (v / ymax) * ph
    pts = [(L + colw * i + colw / 2, y(t)) for i, t in enumerate(totals)]
    base = T + ph
    peak_i = max(range(len(totals)), key=lambda i: totals[i])

    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, Arial, sans-serif" text-rendering="geometricPrecision">')
    o.append('<defs>'
             '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0716"/><stop offset="1" stop-color="#1a0b33"/></linearGradient>'
             '<linearGradient id="ttl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c084fc"/></linearGradient>'
             '<linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c084fc"/><stop offset="0.5" stop-color="#e879f9"/><stop offset="1" stop-color="#fb7185"/></linearGradient>'
             '<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a855f7" stop-opacity="0.55"/><stop offset="1" stop-color="#a855f7" stop-opacity="0"/></linearGradient>'
             '<filter id="gl" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5"/></filter>'
             f'<clipPath id="reveal"><rect x="0" y="0" width="0" height="{H}"><animate attributeName="width" from="0" to="{W}" dur="1.8s" fill="freeze"/></rect></clipPath>'
             '</defs>')
    o.append(f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)" stroke="#6d28d9" stroke-opacity="0.45"/>')
    o.append(f'<text x="{W/2}" y="52" text-anchor="middle" font-size="30" font-weight="800" fill="url(#ttl)">{total} contributions in the last year</text>')
    o.append(f'<text x="{W/2}" y="82" text-anchor="middle" font-size="14" font-weight="600" fill="#a78bfa" letter-spacing="3">MONTH BY MONTH</text>')
    o.append(f'<line x1="{W/2-26}" y1="96" x2="{W/2+26}" y2="96" stroke="#a855f7" stroke-width="3" stroke-linecap="round"/>')

    step = max(1, ymax // 4)
    t = 0
    while t <= ymax:
        yy = y(t)
        dash = "" if t == 0 else ' stroke-dasharray="3 7"'
        o.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#c4b5fd" stroke-opacity="{0.5 if t == 0 else 0.16}" stroke-width="1"{dash}/>')
        o.append(f'<text x="{L-14}" y="{yy+5:.1f}" text-anchor="end" font-size="13" fill="#a78bfa">{t}</text>')
        t += step

    line = smooth(pts)
    area = f"{line} L{pts[-1][0]:.1f},{base} L{pts[0][0]:.1f},{base} Z"
    o.append('<g clip-path="url(#reveal)">')
    o.append(f'<path d="{area}" fill="url(#ar)"/>')
    o.append(f'<path d="{line}" fill="none" stroke="#a855f7" stroke-opacity="0.45" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" filter="url(#gl)"/>')
    o.append(f'<path d="{line}" fill="none" stroke="url(#ln)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append('</g>')

    for i, ((x, yv), tot) in enumerate(zip(pts, totals)):
        if tot > 0:
            if i == peak_i:
                o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="15" fill="#fb7185" opacity="0.55" filter="url(#gl)"/>')
                o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="8.5" fill="#fff1f2" stroke="#fb7185" stroke-width="3.5"/>')
                o.append(f'<rect x="{x-24:.1f}" y="{yv-42:.1f}" width="48" height="24" rx="12" fill="#fb7185"/>')
                o.append(f'<text x="{x:.1f}" y="{yv-25:.1f}" text-anchor="middle" font-size="14" font-weight="800" fill="#ffffff">{tot}</text>')
            else:
                o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="6" fill="#0b0716" stroke="#e879f9" stroke-width="3"/>')
                o.append(f'<text x="{x:.1f}" y="{yv-16:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#f5d0fe">{tot}</text>')
        else:
            o.append(f'<circle cx="{x:.1f}" cy="{yv:.1f}" r="3.5" fill="#6d28d9" opacity="0.8"/>')
        mm = int(keys[i][5:])
        o.append(f'<text x="{x:.1f}" y="{base+28}" text-anchor="middle" font-size="14" font-weight="700" fill="#e9d5ff">{names[mm-1]}</text>')
        o.append(f'<text x="{x:.1f}" y="{base+47}" text-anchor="middle" font-size="11.5" fill="#a78bfa">{active[i]} days</text>')
    o.append('</svg>')
    return "\n".join(o)

if __name__ == "__main__":
    total, days = fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(total, days))
    print("wrote", OUT, "total", total)
