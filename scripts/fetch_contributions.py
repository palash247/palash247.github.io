#!/usr/bin/env python3
"""Fetch the public GitHub contribution calendar and write _data/contributions.json.

Uses GitHub's public profile endpoint, so no token is needed. Private contributions
show up as counts only if "Include private contributions" is on in the GitHub profile.
"""
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

USER = sys.argv[1] if len(sys.argv) > 1 else "palash247"
OUT = Path(__file__).resolve().parent.parent / "_data" / "contributions.json"

req = urllib.request.Request(
    f"https://github.com/users/{USER}/contributions",
    headers={"User-Agent": "Mozilla/5.0 (contributions-fetch)"},
)
html = urllib.request.urlopen(req, timeout=30).read().decode()

cells = {}
for td in re.finditer(r'<td[^>]*class="ContributionCalendar-day"[^>]*>', html):
    tag = td.group(0)
    d = re.search(r'data-date="([\d-]+)"', tag).group(1)
    level = int(re.search(r'data-level="(\d)"', tag).group(1))
    cid = re.search(r'id="([^"]+)"', tag).group(1)
    cells[cid] = {"date": d, "level": level, "count": 0}

for tip in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
    cid, text = tip.groups()
    m = re.match(r"\s*(\d+) contribution", text)
    if cid in cells and m:
        cells[cid]["count"] = int(m.group(1))

if not cells:
    sys.exit("no contribution cells found; GitHub markup may have changed")

days = sorted(cells.values(), key=lambda c: c["date"])
# Group into Sunday-first weeks, like GitHub.
weeks, current = [], []
for c in days:
    if date.fromisoformat(c["date"]).isoweekday() % 7 == 0 and current:
        weeks.append(current)
        current = []
    current.append(c)
if current:
    weeks.append(current)

# Month labels: the first week whose first day starts a new month.
months, last = [], None
for i, w in enumerate(weeks):
    m = date.fromisoformat(w[0]["date"]).strftime("%b")
    if m != last:
        months.append({"week": i, "label": m})
        last = m
# A partial first month leaves no room for its label.
if len(months) > 1 and months[1]["week"] - months[0]["week"] < 3:
    months.pop(0)

total_m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
total = int(total_m.group(1).replace(",", "")) if total_m else sum(c["count"] for c in days)

OUT.write_text(json.dumps({
    "user": USER,
    "total": total,
    "total_display": f"{total:,}",
    "from": days[0]["date"],
    "to": days[-1]["date"],
    "months": months,
    "weeks": weeks,
}, separators=(",", ":")) + "\n")
print(f"{USER}: {total} contributions, {len(weeks)} weeks -> {OUT}")
