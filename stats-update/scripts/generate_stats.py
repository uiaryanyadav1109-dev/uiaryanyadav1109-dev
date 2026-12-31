#!/usr/bin/env python3
"""Generate winter-themed GitHub stat cards as SVG files. Needs the `gh` CLI with GH_TOKEN set.
Run with --placeholder to write empty cards without calling the API."""
import json, subprocess, sys, datetime, html
USER = "uiaryanyadav1109-dev"
OUT = "assets"
FONT = "'Segoe UI',Helvetica,Arial,sans-serif"
COLORS = ["#7DD3FC", "#38BDF8", "#818CF8", "#A5B4FC", "#99F6E4", "#CBD5E1", "#F0ABFC", "#94A3B8"]

def gh(*args):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr.strip())
    return json.loads(r.stdout) if r.stdout.strip() else None

def frame(title, body, h=195):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 {h}" width="495" height="{h}" role="img" aria-label="{html.escape(title)}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0B1530"/><stop offset="1" stop-color="#1D4170"/></linearGradient></defs>
<rect x="1" y="1" width="493" height="{h-2}" rx="14" fill="url(#bg)" stroke="#BAE6FD" stroke-opacity=".4"/>
<text x="24" y="34" font-family="{FONT}" font-size="17" font-weight="600" letter-spacing="1" fill="#F8FAFC">{html.escape(title)}</text>
<line x1="24" y1="46" x2="471" y2="46" stroke="#BAE6FD" stroke-opacity=".25"/>
{body}</svg>'''

def stats_card(d):
    rows = [("Public repositories", d["repos"]), ("Stars earned", d["stars"]), ("Public commits", d["commits"]),
            ("Pull requests", d["prs"]), ("Issues", d["issues"]), ("Followers", d["followers"])]
    b = ""
    for i, (k, v) in enumerate(rows):
        x = 24 + (i % 2) * 230; y = 76 + (i // 2) * 38
        b += f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="12" fill="#BAE6FD">{k}</text><text x="{x}" y="{y+19}" font-family="{FONT}" font-size="18" font-weight="700" fill="#F8FAFC">{v}</text>'
    return frame("GitHub Statistics", b)

def langs_card(langs):
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:8]
    b = ""; x = 24.0
    for i, (n, v) in enumerate(top):
        w = 447 * v / tot
        b += f'<rect x="{x:.1f}" y="60" width="{max(w,1):.1f}" height="10" fill="{COLORS[i]}"/>'; x += w
    if not top: b += '<rect x="24" y="60" width="447" height="10" fill="#334155"/>'
    for i, (n, v) in enumerate(top):
        cx = 24 + (i % 2) * 230; cy = 98 + (i // 2) * 22
        b += f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{COLORS[i]}"/><text x="{cx+18}" y="{cy}" font-family="{FONT}" font-size="12" fill="#E2E8F0">{html.escape(n)} {100*v/tot:.1f}%</text>'
    if not top: b += f'<text x="24" y="100" font-family="{FONT}" font-size="12" fill="#BAE6FD">Updates after the first workflow run</text>'
    b += f'<text x="24" y="187" font-family="{FONT}" font-size="10" fill="#94A3B8">By code size in public, non-fork repositories. Not a skill measure.</text>'
    return frame("Most Used Languages", b, 200)

def streak_card(s):
    cols = [("Contributions, last year", s["total"]), ("Current streak", f'{s["cur"]} days'), ("Longest streak", f'{s["best"]} days')]
    b = ""
    for i, (k, v) in enumerate(cols):
        cx = 24 + i * 150
        b += f'<text x="{cx}" y="100" font-family="{FONT}" font-size="26" font-weight="700" fill="#F8FAFC">{v}</text><text x="{cx}" y="124" font-family="{FONT}" font-size="11" fill="#BAE6FD">{k}</text>'
    b += f'<text x="24" y="170" font-family="{FONT}" font-size="10" fill="#94A3B8">Public contributions. Updated {s["date"]}.</text>'
    return frame("Contribution Streak", b)

def collect():
    repos = gh(f"users/{USER}/repos?per_page=100&type=owner", "--paginate")
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        for k, v in (gh(f"repos/{USER}/{r['name']}/languages") or {}).items(): langs[k] = langs.get(k, 0) + v
    u = gh(f"users/{USER}")
    q = lambda kind, extra="": gh(f"search/{kind}?q={extra}&per_page=1")["total_count"]
    stats = {"repos": u["public_repos"], "followers": u["followers"], "stars": sum(r["stargazers_count"] for r in own),
             "commits": q("commits", f"author:{USER}"), "prs": q("issues", f"author:{USER}+type:pr"), "issues": q("issues", f"author:{USER}+type:issue")}
    query = 'query{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}' % USER
    cal = gh("graphql", "-f", f"query={query}")["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = sorted((d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"])
    today = datetime.date.today().isoformat(); days = [d for d in days if d[0] <= today]
    best = run = 0
    for _, c in days: run = run + 1 if c else 0; best = max(best, run)
    cur = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c: cur += 1
        elif i == 0: continue
        else: break
    return stats, langs, {"total": cal["totalContributions"], "cur": cur, "best": best, "date": today}

if __name__ == "__main__":
    if "--placeholder" in sys.argv:
        stats = {k: "–" for k in ("repos", "stars", "commits", "prs", "issues", "followers")}; langs = {}
        streak = {"total": "–", "cur": "–", "best": "–", "date": "after first run"}
    else: stats, langs, streak = collect()
    for name, svg in (("github-stats", stats_card(stats)), ("top-langs", langs_card(langs)), ("streak", streak_card(streak))):
        open(f"{OUT}/{name}.svg", "w").write(svg)
