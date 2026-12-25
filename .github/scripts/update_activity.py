#!/usr/bin/env python3
"""Update the Recent Activity section in README.md between markers.

Fetches the latest public events for the profile owner via the GitHub API
and rewrites the content between <!--START_SECTION:activity--> and
<!--END_SECTION:activity-->. Designed to run in GitHub Actions with
GITHUB_TOKEN, but also works locally with `gh auth token` or no token
(rate-limited).

Usage:
    GITHUB_TOKEN=... python3 .github/scripts/update_activity.py
    # or: GH_TOKEN=... python3 .github/scripts/update_activity.py

Exit codes: 0 = updated (or no changes needed), 1 = error.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "likharlakshya456-boop"
README = Path("README.md")
START = "<!--START_SECTION:activity-->"
END = "<!--END_SECTION:activity-->"
MAX_ITEMS = 5


def api_get(path: str) -> list[dict]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    url = f"https://api.github.com{path}"
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-activity-updater")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def esc(text: str) -> str:
    # Escape markdown link text minimally; keep URLs intact.
    return text.replace("[", "\\[").replace("]", "\\]")


def fmt_date(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return iso[:10]


def repo_label(repository_url: str) -> str:
    """'https://api.github.com/repos/owner/name' -> 'owner/name'."""
    parts = [p for p in repository_url.rstrip("/").split("/") if p]
    if len(parts) >= 2:
        owner, name = parts[-2], parts[-1]
        if owner == name == OWNER:  # the profile repo itself
            return "this profile repo"
        return f"{owner}/{name}"
    return "this repo"


def build_section() -> str:
    """Return the markdown to place between the activity markers."""
    entries: list[tuple[str, str]] = []  # (sort_key_date, markdown_line)

    try:
        prs = api_get(f"/search/issues?q=author:{OWNER}+type:pr&sort=updated&order=desc&per_page=10")
        for item in (prs.get("items", []) if isinstance(prs, dict) else []):
            title = esc(item.get("title", "Untitled PR"))
            url = item.get("html_url", "#")
            repo = repo_label(item.get("repository_url", ""))
            date = fmt_date(item.get("updated_at", ""))
            pr_meta = item.get("pull_request") or {}
            if pr_meta.get("merged_at"):
                state = "merged"
            elif item.get("state") == "closed":
                state = "closed"
            else:
                state = item.get("state", "open")
            entries.append((date, f"- PR [{title}]({url}) in `{repo}` — {state} · {date}"))
    except Exception as exc:  # noqa: BLE001
        print(f"warning: PR search failed: {exc}", file=sys.stderr)

    try:
        issues = api_get(f"/search/issues?q=author:{OWNER}+type:issue&sort=updated&order=desc&per_page=10")
        for item in (issues.get("items", []) if isinstance(issues, dict) else []):
            title = esc(item.get("title", "Untitled issue"))
            url = item.get("html_url", "#")
            repo = repo_label(item.get("repository_url", ""))
            date = fmt_date(item.get("updated_at", ""))
            entries.append((date, f"- Issue [{title}]({url}) in `{repo}` — {item.get('state', 'open')} · {date}"))
    except Exception as exc:  # noqa: BLE001
        print(f"warning: issue search failed: {exc}", file=sys.stderr)

    try:
        releases = api_get(f"/repos/{OWNER}/{OWNER}/releases?per_page=10")
        for rel in (releases if isinstance(releases, list) else []):
            name = esc(rel.get("name") or rel.get("tag_name") or "Release")
            url = rel.get("html_url", "#")
            date = fmt_date(rel.get("published_at") or rel.get("created_at") or "")
            entries.append((date, f"- Release [{name}]({url}) · {date}"))
    except Exception as exc:  # noqa: BLE001
        print(f"warning: release fetch failed: {exc}", file=sys.stderr)

    # Newest first, then cap.
    entries.sort(key=lambda e: e[0], reverse=True)
    lines = [line for _, line in entries[:MAX_ITEMS]]

    if not lines:
        lines.append("- No recent public activity yet — new PRs, issues and releases appear here automatically.")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return "\n".join(lines) + f"\n\n<sub>Updated {today} · via GitHub Actions</sub>"


def main() -> int:
    if not README.exists():
        print("error: README.md not found", file=sys.stderr)
        return 1
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("error: activity markers not found in README.md", file=sys.stderr)
        return 1

    section = build_section()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    new_text, n = pattern.subn(f"{START}\n{section}\n{END}", text, count=1)
    if n == 0:
        print("error: could not replace activity section", file=sys.stderr)
        return 1

    if new_text == text:
        print("activity section already up to date")
        return 0

    README.write_text(new_text, encoding="utf-8")
    print("activity section updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
