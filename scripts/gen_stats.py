#!/usr/bin/env python3
"""
Generate stats.svg: real GitHub contributions in the last year, active days,
best week, peak day, and a weekly sparkline -- drawn directly from GitHub's
contribution calendar (no third-party stat-card service that can rate-limit or
go down).

Uses `gh api graphql` when GH_TOKEN / GITHUB_TOKEN is set (e.g. GitHub Actions),
and falls back to GitHub's public contributions HTML endpoint when run locally.

Run:
    GH_TOKEN=<token> python3 scripts/gen_stats.py
    python3 scripts/gen_stats.py
"""
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
USERNAME = os.environ.get("GH_USERNAME", "Soumyadip-2004499")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch_graphql(token: str) -> tuple[list[dict], int]:
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={USERNAME}"],
        capture_output=True,
        text=True,
        env={**os.environ, "GH_TOKEN": token},
    )
    if result.returncode != 0:
        raise RuntimeError(f"gh api graphql failed:\n{result.stderr}")
    data = json.loads(result.stdout)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days: list[dict] = []
    for w in cal["weeks"]:
        for d in w["contributionDays"]:
            days.append({"date": d["date"], "count": int(d["contributionCount"])})
    return days, int(cal["totalContributions"])


def fetch_public_html() -> tuple[list[dict], int]:
    url = f"https://github.com/users/{USERNAME}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    # Map element id -> ISO date
    id_to_date: dict[str, str] = {}
    for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"', html):
        id_to_date[m.group(2)] = m.group(1)
    for m in re.finditer(r'id="([^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html):
        id_to_date.setdefault(m.group(1), m.group(2))

    date_counts: dict[str, int] = {}
    for m in re.finditer(r'for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        cid, text = m.group(1), m.group(2).strip()
        if cid not in id_to_date:
            continue
        if text.startswith("No contribution"):
            count = 0
        else:
            cm = re.match(r"(\d+)\s+contribution", text)
            count = int(cm.group(1)) if cm else 0
        date_counts[id_to_date[cid]] = count

    days = [{"date": dt, "count": date_counts[dt]} for dt in sorted(date_counts)]
    total_m = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contribution', html)
    total = int(total_m.group(1).replace(",", "")) if total_m else sum(d["count"] for d in days)
    return days, total


def compute(days: list[dict], total: int) -> dict:
    active_days = sum(1 for d in days if d["count"] > 0)
    peak_day = max((d["count"] for d in days), default=0)

    # Group into ISO/Sunday-based 7-day calendar buckets matching GitHub weeks
    week_totals: list[int] = []
    bucket: dict[tuple[int, int], int] = {}
    for d in days:
        dt = datetime.date.fromisoformat(d["date"])
        # Shift so Sunday starts the week (matching GitHub's contribution grid)
        sunday = dt - datetime.timedelta(days=(dt.weekday() + 1) % 7)
        key = (sunday.year, sunday.timetuple().tm_yday)
        bucket[key] = bucket.get(key, 0) + d["count"]
    week_totals = [bucket[k] for k in sorted(bucket)]
    best_week = max(week_totals) if week_totals else 0

    return {
        "total": total,
        "active_days": active_days,
        "best_week": best_week,
        "peak_day": peak_day,
        "week_totals": week_totals,
    }


def sparkline_paths(values: list[int], width: float, height: float, pad: float = 8.0):
    if not values or max(values) == 0:
        return "", "", (0.0, height - pad), (0.0, height - pad)
    n = len(values)
    vmax = max(values)
    xs = [pad + i * (width - 2 * pad) / max(n - 1, 1) for i in range(n)]
    ys = [height - pad - (v / vmax) * (height - 2 * pad) for v in values]

    # Smooth cubic Bezier path via Catmull-Rom tangents (clamped so line never dips below baseline)
    pts = list(zip(xs, ys))
    segs = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    min_y, max_y = pad * 0.5, height - pad
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = max(min_y, min(max_y, p1[1] + (p2[1] - p0[1]) / 6.0))
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = max(min_y, min(max_y, p2[1] - (p3[1] - p1[1]) / 6.0))
        segs.append(f"C{c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")

    line = " ".join(segs)
    area = f"{line} L{xs[-1]:.1f},{height - pad:.1f} L{xs[0]:.1f},{height - pad:.1f} Z"
    peak_idx = max(range(n), key=lambda i: values[i])
    return line, area, pts[peak_idx], pts[-1]


def render(stats: dict) -> str:
    W, H = 540, 220
    chart_w, chart_h = W - 48, 76
    line, area, peak_pt, last_pt = sparkline_paths(stats["week_totals"], chart_w, chart_h)

    return f"""<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub contribution statistics for {USERNAME}">
  <defs>
    <linearGradient id="sparkFill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ff3333" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#ff3333" stop-opacity="0.01"/>
    </linearGradient>
    <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#991b1b"/>
      <stop offset="45%" stop-color="#ff3333"/>
      <stop offset="100%" stop-color="#ff6b6b"/>
    </linearGradient>
    <filter id="dotGlow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .bg {{ fill: #0d1117; stroke: #21262d; stroke-width: 1; }}
    .tag {{ font: 500 9.5px 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: #6e7681; letter-spacing: 1.4px; }}
    .num {{ font: 700 48px 'Space Grotesk', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; fill: #f0f6fc; }}
    .lbl {{ font: 400 11.5px 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: #8b949e; }}
    .stat-num {{ font: 700 20px 'Space Grotesk', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; fill: #f0f6fc; }}
    .stat-lbl {{ font: 400 9.5px 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: #6e7681; letter-spacing: 0.8px; }}
    .grid {{ stroke: #1c2128; stroke-width: 1; }}
  </style>

  <rect class="bg" x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8"/>

  <!-- Header -->
  <circle cx="24" cy="22" r="2.8" fill="#ff3333">
    <animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/>
  </circle>
  <text x="34" y="25.5" class="tag">GITHUB TELEMETRY // LAST 365 DAYS</text>
  <line x1="24" y1="36" x2="{W - 24}" y2="36" stroke="#1c2128" stroke-width="1"/>

  <!-- Main Metric -->
  <text x="24" y="88" class="num">{stats['total']:,}</text>
  <text x="24" y="108" class="lbl">contributions in the last year</text>

  <!-- Right Column Metrics -->
  <text x="{W - 196}" y="72" text-anchor="end" class="stat-num">{stats['active_days']}</text>
  <text x="{W - 196}" y="86" text-anchor="end" class="stat-lbl">ACTIVE DAYS</text>

  <text x="{W - 110}" y="72" text-anchor="end" class="stat-num">{stats['best_week']}</text>
  <text x="{W - 110}" y="86" text-anchor="end" class="stat-lbl">BEST WEEK</text>

  <text x="{W - 24}" y="72" text-anchor="end" class="stat-num">{stats['peak_day']}</text>
  <text x="{W - 24}" y="86" text-anchor="end" class="stat-lbl">PEAK DAY</text>

  <!-- Weekly Sparkline -->
  <g transform="translate(24, 122)">
    <line x1="0" y1="{chart_h / 2:.1f}" x2="{chart_w}" y2="{chart_h / 2:.1f}" class="grid" stroke-dasharray="3 4"/>
    <line x1="0" y1="{chart_h - 8}" x2="{chart_w}" y2="{chart_h - 8}" class="grid"/>
    <path d="{area}" fill="url(#sparkFill)"/>
    <path d="{line}" fill="none" stroke="url(#lineGrad)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="{peak_pt[0]:.1f}" cy="{peak_pt[1]:.1f}" r="3" fill="#ff3333" filter="url(#dotGlow)"/>
    <circle cx="{last_pt[0]:.1f}" cy="{last_pt[1]:.1f}" r="2.6" fill="#ffffff" stroke="#ff3333" stroke-width="1.5"/>
  </g>
</svg>
"""


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            days, total = fetch_graphql(token)
        except Exception as exc:
            print(f"GraphQL fallback ({exc}); trying public HTML...", file=sys.stderr)
            days, total = fetch_public_html()
    else:
        days, total = fetch_public_html()

    stats = compute(days, total)
    svg = render(stats)
    out = ROOT / "stats.svg"
    changed = not out.exists() or out.read_text(encoding="utf-8") != svg
    out.write_text(svg, encoding="utf-8")
    print(
        f"total={stats['total']} active_days={stats['active_days']} "
        f"best_week={stats['best_week']} peak_day={stats['peak_day']} "
        f"weeks={len(stats['week_totals'])}"
    )
    print(f"{'wrote' if changed else 'unchanged'}: {out}")


if __name__ == "__main__":
    main()
