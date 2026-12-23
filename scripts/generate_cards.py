"""Render burgundy GitHub activity cards from genuine GitHub data.

Run by .github/workflows/profile-cards.yml. Uses only the standard library.

  python scripts/generate_cards.py               # live data (needs GITHUB_TOKEN)
  python scripts/generate_cards.py --placeholder # honest "awaiting first sync" cards
  python scripts/generate_cards.py --demo --out <dir>
                                                 # local layout preview, watermarked
                                                 # DEMO DATA; never write it to assets/

The token is read from the environment, sent only to api.github.com, and never
written into any output file. If the API call fails the script exits non-zero
and leaves the previously generated cards untouched.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "assets" / "generated"

# palette
MIDNIGHT, WINE_DARK, BURGUNDY, WINE = "#10070C", "#190B12", "#451126", "#701A3D"
ROSE, ROSE_PALE, IVORY = "#C77B9B", "#E5B5C7", "#F8F0F3"
LEVELS = {  # GitHub's own quartile buckets
    "NONE": "#24111B",
    "FIRST_QUARTILE": BURGUNDY,
    "SECOND_QUARTILE": WINE,
    "THIRD_QUARTILE": "#A3456C",
    "FOURTH_QUARTILE": ROSE_PALE,
}
LANG_COLORS = [ROSE_PALE, ROSE, "#A3456C", WINE, "#8E5A70", "#5C2A40"]

SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


# --------------------------------------------------------------------------- data

def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-cards-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors") or not payload.get("data", {}).get("user"):
        raise RuntimeError(f"GitHub API error: {payload.get('errors')}")
    return payload["data"]["user"]


def streaks(days: list[dict], today: dt.date) -> tuple[int, int]:
    counts = [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for d in days]
    counts = [c for c in counts if c[0] <= today]
    longest = run = 0
    for _, n in counts:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    current = 0
    seq = list(reversed(counts))
    if seq and seq[0][0] == today and seq[0][1] == 0:
        seq = seq[1:]  # today isn't over yet; don't break the streak on it
    for _, n in seq:
        if n == 0:
            break
        current += 1
    return current, longest


def summarise(user: dict, today: dt.date) -> dict:
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days, today)
    langs: dict[str, int] = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return {
        "weeks": cal["weeks"],
        "total": cal["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in user["repositories"]["nodes"]),
        "followers": user["followers"]["totalCount"],
        "current_streak": cur,
        "longest_streak": longest,
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]),
        "updated": today.isoformat(),
    }


def demo_data(today: dt.date) -> dict:
    """Random layout-testing data. Output is watermarked and must never be published."""
    rnd = random.Random(7)
    start = today - dt.timedelta(days=today.weekday() + 1 + 52 * 7)
    weeks, day = [], start
    while day <= today:
        week = []
        for _ in range(7):
            if day > today:
                break
            n = rnd.choice([0, 0, 0, 1, 2, 3, 5, 8])
            lvl = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"][min(4, (n + 1) // 2)]
            week.append({"date": day.isoformat(), "contributionCount": n, "contributionLevel": lvl})
            day += dt.timedelta(days=1)
        weeks.append({"contributionDays": week})
    days = [d for w in weeks for d in w["contributionDays"]]
    cur, longest = streaks(days, today)
    return {
        "weeks": weeks, "total": sum(d["contributionCount"] for d in days),
        "commits": 0, "prs": 0, "issues": 0, "repos": 0, "stars": 0, "followers": 0,
        "current_streak": cur, "longest_streak": longest,
        "languages": [("Python", 600), ("C", 250), ("Jupyter Notebook", 150)],
        "updated": today.isoformat(),
    }


# ----------------------------------------------------------------------- render

def frame(w: int, h: int, uid: str, title: str, body: str, watermark: str = "") -> str:
    wm = ""
    if watermark:
        wm = (f'<text x="{w/2}" y="{h/2}" text-anchor="middle" font-family="{MONO}" font-size="44" '
              f'font-weight="700" fill="{IVORY}" fill-opacity="0.22" transform="rotate(-8 {w/2} {h/2})" '
              f'letter-spacing="6">{escape(watermark)}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{uid}-t">
  <title id="{uid}-t">{escape(title)}</title>
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="{WINE_DARK}"/>
    </linearGradient>
    <radialGradient id="{uid}-gl" cx="0.85" cy="0" r="0.8">
      <stop offset="0" stop-color="{WINE}" stop-opacity="0.35"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{w}" height="{h}" rx="14" fill="url(#{uid}-bg)"/>
  <rect width="{w}" height="{h}" rx="14" fill="url(#{uid}-gl)"/>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="13.5" fill="none" stroke="{WINE}" stroke-opacity="0.6"/>
{body}
{wm}
</svg>
"""


def header(x: int, y: int, w: int, kicker: str, title: str, right: str) -> str:
    return (f'  <text x="{x}" y="{y}" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{ROSE}">{escape(kicker)}</text>\n'
            f'  <text x="{x}" y="{y+30}" font-family="{SERIF}" font-size="24" fill="{IVORY}">{escape(title)}</text>\n'
            f'  <text x="{w-x}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{ROSE}" fill-opacity="0.75">{escape(right)}</text>\n')


def render_heatmap(d: dict, watermark: str = "") -> str:
    H, cell, gap = 230, 12, 3
    step = cell + gap
    left, top = 58, 96
    W = max(860, left + len(d["weeks"]) * step - gap + 32)
    out = [header(32, 38, W, "CONTRIBUTIONS · LAST 12 MONTHS",
                  f"{d['total']:,} contributions in the last year", f"updated {d['updated']}")]
    # month labels
    last_month, last_col = None, -9
    for i, wk in enumerate(d["weeks"]):
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        if first.month != last_month:
            if i - last_col >= 3 and i < len(d["weeks"]) - 2:
                out.append(f'  <text x="{left + i*step}" y="{top-10}" font-family="{MONO}" font-size="10" fill="{ROSE}" fill-opacity="0.8">{first.strftime("%b")}</text>')
                last_col = i
            last_month = first.month
    for r, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'  <text x="{left-10}" y="{top + r*step + 10}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{ROSE}" fill-opacity="0.8">{lab}</text>')
    # cells (first week may start mid-week)
    for i, wk in enumerate(d["weeks"]):
        for day in wk["contributionDays"]:
            wd = (dt.date.fromisoformat(day["date"]).weekday() + 1) % 7  # Sunday = 0
            n = day["contributionCount"]
            colour = LEVELS.get(day["contributionLevel"], LEVELS["NONE"])
            out.append(f'  <rect x="{left + i*step}" y="{top + wd*step}" width="{cell}" height="{cell}" rx="2.5" fill="{colour}">'
                       f'<title>{day["date"]}: {n} contribution{"s" if n != 1 else ""}</title></rect>')
    # legend
    lx, ly = W - 32 - 5*step - 70, H - 22
    out.append(f'  <text x="{lx}" y="{ly+10}" font-family="{MONO}" font-size="10" fill="{ROSE}" fill-opacity="0.8">Less</text>')
    for k, colour in enumerate(LEVELS.values()):
        out.append(f'  <rect x="{lx + 34 + k*step}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{colour}"/>')
    out.append(f'  <text x="{lx + 40 + 5*step}" y="{ly+10}" font-family="{MONO}" font-size="10" fill="{ROSE}" fill-opacity="0.8">More</text>')
    out.append(f'  <text x="32" y="{ly+10}" font-family="{MONO}" font-size="10" fill="{ROSE}" fill-opacity="0.6">Source: GitHub contribution calendar</text>')
    return frame(W, H, "vhm", f"{d['total']} GitHub contributions in the last year", "\n".join(out), watermark)


def render_stats(d: dict, watermark: str = "") -> str:
    W, H = 860, 320
    out = [header(32, 38, W, "GITHUB ACTIVITY", "At a glance", f"updated {d['updated']}")]
    tiles = [
        ("Contributions · 12 mo", d["total"]), ("Current streak · days", d["current_streak"]),
        ("Longest streak · days", d["longest_streak"]), ("Commits · 12 mo", d["commits"]),
        ("Pull requests · 12 mo", d["prs"]), ("Issues · 12 mo", d["issues"]),
        ("Public repositories", d["repos"]), ("Stars earned", d["stars"]),
    ]
    tw, th, gx, gy, x0, y0 = 188, 62, 12, 12, 32, 88
    for k, (label, value) in enumerate(tiles):
        x, y = x0 + (k % 4) * (tw + gx), y0 + (k // 4) * (th + gy)
        out.append(f'  <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="8" fill="{BURGUNDY}" fill-opacity="0.35" stroke="{WINE}" stroke-opacity="0.7"/>')
        out.append(f'  <text x="{x+14}" y="{y+34}" font-family="{SERIF}" font-size="24" fill="{IVORY}">{value:,}</text>')
        out.append(f'  <text x="{x+14}" y="{y+52}" font-family="{SANS}" font-size="11" fill="{ROSE_PALE}" fill-opacity="0.8">{escape(label)}</text>')
    # languages
    ly = 266
    out.append(f'  <text x="32" y="{ly-12}" font-family="{MONO}" font-size="10" letter-spacing="2" fill="{ROSE}">LANGUAGES · PUBLIC REPOSITORIES, BY CODE SIZE</text>')
    total = sum(s for _, s in d["languages"])
    bar_w = W - 64
    if total == 0:
        out.append(f'  <rect x="32" y="{ly}" width="{bar_w}" height="8" rx="4" fill="#24111B"/>')
        out.append(f'  <text x="32" y="{ly+30}" font-family="{SANS}" font-size="12" fill="{ROSE_PALE}" fill-opacity="0.8">No language data yet. This fills in automatically as public repositories are added.</text>')
    else:
        top = d["languages"][:5]
        other = total - sum(s for _, s in top)
        if other > 0:
            top.append(("Other", other))
        out.append(f'  <clipPath id="vhs-clip"><rect x="32" y="{ly}" width="{bar_w}" height="8" rx="4"/></clipPath>')
        out.append('  <g clip-path="url(#vhs-clip)">')
        x = 32.0
        for k, (name, size) in enumerate(top):
            w = bar_w * size / total
            out.append(f'    <rect x="{x:.1f}" y="{ly}" width="{w:.1f}" height="8" fill="{LANG_COLORS[k % len(LANG_COLORS)]}"/>')
            x += w
        out.append("  </g>")
        x = 32.0
        for k, (name, size) in enumerate(top):
            label = f"{name} {100*size/total:.1f}%"
            out.append(f'  <circle cx="{x+4:.1f}" cy="{ly+26}" r="4" fill="{LANG_COLORS[k % len(LANG_COLORS)]}"/>')
            out.append(f'  <text x="{x+13:.1f}" y="{ly+30}" font-family="{SANS}" font-size="12" fill="{ROSE_PALE}">{escape(label)}</text>')
            x += 22 + 7.2 * len(label)
    return frame(W, H, "vhs", "GitHub activity statistics", "\n".join(out), watermark)


def render_placeholder(kind: str) -> str:
    W, H = 860, 190
    uid = "vhp" + kind[0]
    title = "Contribution heatmap" if kind == "heatmap" else "GitHub activity"
    body = header(32, 38, W, "AWAITING FIRST SYNC", title, "no data yet")
    body += (f'  <text x="{W/2}" y="{H/2+30}" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{ROSE_PALE}">'
             'This card is generated from live GitHub data by a scheduled GitHub Action.</text>\n'
             f'  <text x="{W/2}" y="{H/2+54}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="{ROSE}" fill-opacity="0.8">'
             'It will appear here after the workflow first runs.</text>')
    return frame(W, H, uid, f"{title}: awaiting first sync", body)


# ------------------------------------------------------------------------- main

def write(out_dir: Path, name: str, svg: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / name).write_text(svg, encoding="utf-8")
    print(f"wrote {out_dir / name}")


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--placeholder", action="store_true")
    g.add_argument("--demo", action="store_true")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--login", default=os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER"))
    a = ap.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()

    if a.placeholder:
        write(a.out, "heatmap.svg", render_placeholder("heatmap"))
        write(a.out, "stats.svg", render_placeholder("stats"))
        return 0
    if a.demo:
        if a.out.resolve() == DEFAULT_OUT.resolve():
            print("refusing to write demo data into assets/generated; pass --out <scratch dir>", file=sys.stderr)
            return 2
        d = demo_data(today)
        write(a.out, "heatmap.svg", render_heatmap(d, "DEMO DATA"))
        write(a.out, "stats.svg", render_stats(d, "DEMO DATA"))
        return 0

    token = os.environ.get("GITHUB_TOKEN")
    if not token or not a.login:
        print("GITHUB_TOKEN and a login (GH_USER / --login) are required", file=sys.stderr)
        return 2
    d = summarise(fetch(a.login, token), today)
    write(a.out, "heatmap.svg", render_heatmap(d))
    write(a.out, "stats.svg", render_stats(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
