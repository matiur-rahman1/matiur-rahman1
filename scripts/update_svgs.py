#!/usr/bin/env python3
"""Auto-updates hero.svg, stats_languages.svg, and activity_graph.svg via GitHub GraphQL API."""

import json
import math
import os
import re
import urllib.request
from pathlib import Path

TOKEN = os.environ["GITHUB_TOKEN"]
USER = os.environ.get("GITHUB_USER", "matiur-rahman1")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
      totalCommitContributions
    }
    repositories(first: 100, ownerAffiliations: OWNER) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def fetch_stats():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode("utf-8"),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-updater"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))["data"]["user"]


def update_hero(repos: int, contribs: int, commits: int):
    p = ASSETS / "hero.svg"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(r'(<text x="15" y="31"[^>]*>)\d+(</text>\s*<text x="15" y="52"[^>]*>Public Repos</text>)', rf"\\g<1>{repos}\\g<2>", txt)
    txt = re.sub(r'(<text x="145" y="31"[^>]*>)\d+(</text>\s*<text x="145" y="52"[^>]*>Yearly Contribs</text>)', rf"\\g<1>{contribs}\\g<2>", txt)
    txt = re.sub(r'(<text x="275" y="31"[^>]*>)\d+(</text>\s*<text x="275" y="52"[^>]*>Total Commits</text>)', rf"\\g<1>{commits}\\g<2>", txt)
    p.write_text(txt, encoding="utf-8")


def update_activity(weeks, total: int):
    weekly_counts = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    n = len(weekly_counts)
    max_c = max(weekly_counts) if max(weekly_counts) > 0 else 1
    x0, y0, w_plot, h_plot = 58, 72, 810, 145
    pts, circles = [], []
    for i, cnt in enumerate(weekly_counts):
        x = x0 + (i / max(1, n - 1)) * w_plot
        y = y0 + h_plot - (cnt / max_c) * (h_plot - 12)
        pts.append((x, y, cnt))
        if cnt == max_c:
            circles.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="#f59e0b" stroke-width="2">'
                f'<animate attributeName="r" values="4;13;4" dur="2.2s" repeatCount="indefinite"/>'
                f'<animate attributeName="stroke-opacity" values="0.9;0;0.9" dur="2.2s" repeatCount="indefinite"/>'
                f'</circle>'
            )
        if cnt > 0:
            circles.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#ffffff" stroke="#f59e0b" stroke-width="1.8"/>')

    line_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)
    area_d = line_d + f" L {x0+w_plot:.1f},{y0+h_plot:.1f} L {x0:.1f},{y0+h_plot:.1f} Z"
    grid_svg, month_labels, seen_m = [], [], set()
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = y0 + h_plot - frac * (h_plot - 12)
        grid_svg.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0+w_plot}" y2="{gy:.1f}" stroke="#21262d" stroke-width="1"/>')
        grid_svg.append(f'<text x="{x0-10}" y="{gy+4:.1f}" text-anchor="end" fill="#8b949e" font-family="Consolas, monospace" font-size="10.5">{int(round(frac*max_c))}</text>')
    for i, w in enumerate(weeks):
        d0 = w["contributionDays"][0]["date"]
        if d0[:7] not in seen_m and i % 4 == 0:
            seen_m.add(d0[:7])
            mx = x0 + (i / max(1, n - 1)) * w_plot
            month_labels.append(f'<text x="{mx:.1f}" y="{y0+h_plot+20}" text-anchor="middle" fill="#8b949e" font-family="Segoe UI, Arial, sans-serif" font-size="10.5">{d0[5:7]}/{d0[2:4]}</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260" role="img" aria-label="Animated Contribution Activity Graph">
  <defs>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  <rect width="900" height="260" rx="16" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <text x="26" y="34" fill="#ffffff" font-family="Segoe UI, Arial, sans-serif" font-size="16.5" font-weight="800">Contribution Activity</text>
  <text x="26" y="53" fill="#8b949e" font-family="Segoe UI, Arial, sans-serif" font-size="11.5">Weekly commit &amp; PR trajectory · {total} contributions over the last 52 weeks</text>
  <text x="868" y="36" text-anchor="end" fill="#fbbf24" font-family="Consolas, monospace" font-size="12">peak: {max_c}/wk</text>
  {"".join(grid_svg)}
  {"".join(month_labels)}
  <path d="{area_d}" fill="url(#areaGrad)">
    <animate attributeName="opacity" values="0.65;1;0.65" dur="4s" repeatCount="indefinite"/>
  </path>
  <path d="{line_d}" fill="none" stroke="#fbbf24" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="1400" stroke-dashoffset="1400">
    <animate attributeName="stroke-dashoffset" from="1400" to="0" dur="2.2s" fill="freeze"/>
  </path>
  {"".join(circles)}
</svg>"""
    (ASSETS / "activity_graph.svg").write_text(svg, encoding="utf-8")


def main():
    u = fetch_stats()
    cc = u["contributionsCollection"]
    repos = u["repositories"]["nodes"]
    total_contribs = cc["contributionCalendar"]["totalContributions"]
    commits = cc["totalCommitContributions"]
    update_hero(len(repos), total_contribs, commits)
    update_activity(cc["contributionCalendar"]["weeks"], total_contribs)
    print(f"Updated SVGs: repos={len(repos)}, contribs={total_contribs}, commits={commits}")


if __name__ == "__main__":
    main()
