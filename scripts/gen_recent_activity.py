#!/usr/bin/env python3
"""
Rewrite the "Recent activity" block in README.md between:

    <!-- recent-activity:start -->
    <!-- recent-activity:end -->

with the 5 most recently pushed public, non-fork repos (excluding the profile
repo itself). Everything outside those markers stays untouched.

Uses `gh api` when GH_TOKEN / GITHUB_TOKEN is set, otherwise falls back to
urllib against the public GitHub REST API.

Run:
    GH_TOKEN=<token> python3 scripts/gen_recent_activity.py
    python3 scripts/gen_recent_activity.py
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
USERNAME = os.environ.get("GH_USERNAME", "Soumyadip-2004499")
START = "<!-- recent-activity:start -->"
END = "<!-- recent-activity:end -->"

# Used only when a repository has no description set on GitHub yet.
FALLBACK_DESCRIPTIONS = {
    "Pennywise": "Personal finance & expense intelligence dashboard with cashflow analytics and automated insights.",
    "The-Untouchable-Lamp": "Zero-dependency HTML5 Canvas physics & procedural Web Audio interactive lamp toy.",
    "PlateVision-AI": "Indian ANPR pipeline with YOLOv8, PaddleOCR/EasyOCR, FastAPI & Next.js history dashboard.",
    "Nexus-AI": "shadcn/ui registry of Claude Code, OpenAI Codex & Grok terminal UI components.",
    "Campus-Assistant": "Python dialogue-managed campus assistant with GUI.",
    "ServiceNow-Loaner-Request-App": "Scoped ServiceNow application automating loaner device requests, approvals & lifecycle tracking.",
}


def fetch_repos() -> list[dict]:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        result = subprocess.run(
            ["gh", "api", f"users/{USERNAME}/repos?type=owner&sort=pushed&per_page=20"],
            capture_output=True,
            text=True,
            env={**os.environ, "GH_TOKEN": token},
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        print(f"gh api failed ({result.stderr.strip()}); falling back to urllib", file=sys.stderr)

    url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=pushed&per_page=20"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def relative_time(iso_ts: str) -> str:
    then = datetime.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)
    days = max(0, (now - then).days)
    if days == 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 7:
        return f"{days} days ago"
    if days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    return then.strftime("%b %Y")


def build_block(repos: list[dict], limit: int = 5) -> str:
    picked = [
        r for r in repos
        if not r.get("fork") and r.get("name", "").lower() != USERNAME.lower()
    ][:limit]
    lines = []
    for r in picked:
        desc_raw = (r.get("description") or "").strip() or FALLBACK_DESCRIPTIONS.get(r["name"], "")
        desc = f" — {desc_raw}" if desc_raw else ""
        lines.append(
            f"- **[{r['name']}]({r['html_url']})**{desc}  "
            f"<sub>{relative_time(r['pushed_at'])}</sub>"
        )
    return "\n".join(lines)


def splice(readme_text: str, block: str) -> str:
    if START not in readme_text or END not in readme_text:
        sys.exit(f"README.md is missing {START} / {END} markers.")
    before, rest = readme_text.split(START, 1)
    _, after = rest.split(END, 1)
    return f"{before}{START}\n{block}\n{END}{after}"


if __name__ == "__main__":
    repos = fetch_repos()
    block = build_block(repos)
    readme_path = ROOT / "README.md"
    original = readme_path.read_text(encoding="utf-8")
    updated = splice(original, block)
    changed = updated != original
    readme_path.write_text(updated, encoding="utf-8")
    print(block)
    print(f"\n{'updated' if changed else 'unchanged'}: {readme_path}")
