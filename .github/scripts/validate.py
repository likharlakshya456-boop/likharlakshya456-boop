#!/usr/bin/env python3
"""Validate profile README repo: SVGs, local refs, markers, secrets.

Run locally:  python3 .github/scripts/validate.py
Run in CI:    see .github/workflows/validate.yml

Checks (all must pass):
  1. Every assets/*.svg is well-formed XML and has no <script>.
  2. Every animated SVG has a prefers-reduced-motion guard.
  3. Every SVG has an accessible root (role+aria-label, or aria-hidden).
  4. No SVG text below the 11px mobile-legibility floor.
  5. Every ./assets/... reference in README.md exists on disk.
  6. README.md contains each activity marker exactly once.
  7. README stats dict and hero-banner.svg agree (no drift).
  8. No plaintext email in SVGs (README mailto is intentional).
  9. No obvious secrets (tokens, AWS keys) in tracked files.
 10. All workflow YAML parses and every `uses:` is pinned to a SHA.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(".")
MIN_FONT_SIZE = 11  # px in viewBox units — see assets/README.md
FAILURES: list[str] = []


def fail(msg: str) -> None:
    FAILURES.append(msg)
    print(f"FAIL: {msg}")


def ok(msg: str) -> None:
    print(f"ok:   {msg}")


def check_svgs() -> None:
    svgs = sorted(Path("assets").glob("*.svg"))
    if not svgs:
        fail("no SVGs found in assets/")
        return
    for svg in svgs:
        text = svg.read_text(encoding="utf-8")
        try:
            ET.fromstring(text)
        except ET.ParseError as exc:
            fail(f"{svg}: invalid XML: {exc}")
            continue
        if "<script" in text.lower():
            fail(f"{svg}: contains <script> (must stay script-free for GitHub sanitizer)")
        # Animated SVGs must respect reduced motion.
        if "@keyframes" in text and "prefers-reduced-motion" not in text:
            fail(f"{svg}: animated but missing prefers-reduced-motion guard")
        # No plaintext email in SVG text (scrapable).
        if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
            fail(f"{svg}: contains plaintext email address")
        # Accessibility: informative art needs role+label, decoration needs aria-hidden.
        root = text[text.find("<svg"):text.find(">", text.find("<svg")) + 1]
        if 'aria-hidden="true"' not in root and not (
            'role="img"' in root and 'aria-label=' in root
        ):
            fail(f"{svg}: root <svg> needs role=\"img\" + aria-label, or aria-hidden=\"true\"")
        # Mobile legibility: a 1200-wide viewBox is scaled to ~1/3 on phones.
        for size in re.findall(r'font-size="([\d.]+)"', text):
            if float(size) < MIN_FONT_SIZE:
                fail(f"{svg}: font-size={size} is below the {MIN_FONT_SIZE}px mobile-legibility floor")
        ok(f"{svg}: valid XML, script-free, a11y, reduced-motion, email, font-size checks passed")


def check_readme_refs() -> None:
    readme = Path("README.md")
    if not readme.exists():
        fail("README.md missing")
        return
    text = readme.read_text(encoding="utf-8")
    refs = sorted(set(re.findall(r"\./assets/[^\"')\s]+", text)))
    for ref in refs:
        if not Path(ref).exists():
            fail(f"README.md references missing file: {ref}")
        else:
            ok(f"README.md ref exists: {ref}")
    # Activity markers exactly once.
    for marker in ("<!--START_SECTION:activity-->", "<!--END_SECTION:activity-->"):
        count = text.count(marker)
        if count != 1:
            fail(f"README.md: marker {marker} appears {count}x (expected 1)")
        else:
            ok(f"README.md marker present once: {marker}")
    # No duplicate pin-card section (table is source of truth).
    if "github-readme-stats.vercel.app/api/pin" in text:
        fail("README.md: github-readme-stats pin cards reintroduced — the \"Featured Shipped Systems\" "
                 "headings are the source of truth (see CONTRIBUTING.md)")
    else:
        ok("README.md: no duplicate pin cards")


def check_stats_consistency() -> None:
    """The README whoami dict is the single source of truth for these numbers.

    Both hero variants print the numbers, so both are checked.
    """
    readme = Path("README.md").read_text(encoding="utf-8")

    m = re.search(
        r'"stats":\s*\{\s*"public_repos":\s*(\d+),\s*"live_systems":\s*(\d+),\s*'
        r'"backtest_strategies":\s*(\d+)\s*\}',
        readme,
    )
    if not m:
        fail('README.md: `"stats": {"public_repos": N, "live_systems": N, '
             '"backtest_strategies": N}` block not found — it is the stats source of truth')
        return
    repos, live, backtest = (int(x) for x in m.groups())

    # (file, label used in that file, expected value)
    targets = [
        ("assets/hero-banner.svg", "repos", repos),
        ("assets/hero-banner.svg", "live systems", live),
        ("assets/hero-banner.svg", "backtest strategies", backtest),
        ("assets/hero-mobile.svg", "repos", repos),
        ("assets/hero-mobile.svg", "live systems", live),
        ("assets/hero-mobile.svg", "backtests", backtest),
    ]
    seen = set()
    for path, label, want in targets:
        svg = Path(path)
        if not svg.exists():
            fail(f"{path} missing (it is referenced by README.md)")
            continue
        text = svg.read_text(encoding="utf-8")
        mm = re.search(rf"{re.escape(label)}\s*<tspan[^>]*>(\d+)</tspan>", text)
        if not mm:
            fail(f"{path}: could not read '{label}' stat")
            continue
        got = int(mm.group(1))
        key = (path, label)
        if key in seen:
            continue
        seen.add(key)
        if got != want:
            fail(
                f"stats drift: {path} shows {label}={got} but README whoami says {want}. "
                f"Edit the README `stats` dict, then update both hero SVGs to match."
            )
        else:
            ok(f"stats in sync: {label}={want} ({path})")


def check_workflows() -> None:
    try:
        import yaml  # type: ignore
    except ImportError:
        print("skip: PyYAML not installed — workflow YAML parse skipped (install pyyaml to enable)")
        yaml = None  # type: ignore
    for wf in sorted(Path(".github/workflows").glob("*.yml")):
        text = wf.read_text(encoding="utf-8")
        if yaml is not None:
            try:
                yaml.safe_load(text)
            except Exception as exc:  # noqa: BLE001
                fail(f"{wf}: invalid YAML: {exc}")
                continue
        # Every uses: must be pinned to a 40-char SHA (allow local ./ refs).
        for m in re.finditer(r"uses:\s*(\S+)", text):
            ref = m.group(1)
            if ref.startswith("./") or ref.startswith("docker://"):
                continue
            if "@" not in ref:
                fail(f"{wf}: unpinned action (no @): {ref}")
            elif not re.search(r"@[0-9a-f]{40}\b", ref):
                fail(f"{wf}: action not pinned to SHA: {ref}")
            else:
                ok(f"{wf}: pinned {ref}")
        ok(f"{wf}: YAML + pinning checks done")


def check_secrets() -> None:
    patterns = [
        (r"AKIA[0-9A-Z]{16}", "AWS access key"),
        (r"ghp_[A-Za-z0-9]{20,}", "GitHub PAT (ghp_)"),
        (r"github_pat_[A-Za-z0-9_]{20,}", "GitHub PAT (github_pat_)"),
        (r"sk-[A-Za-z0-9]{20,}", "OpenAI-style secret key"),
    ]
    for path in [Path("README.md"), *sorted(Path("assets").glob("*.svg")), *sorted(Path(".github").rglob("*.yml"))]:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat, label in patterns:
            if re.search(pat, text):
                fail(f"{path}: possible {label} found")
    ok("secret scan done (no matches above = pass)")


def main() -> int:
    check_svgs()
    check_readme_refs()
    check_stats_consistency()
    check_workflows()
    check_secrets()
    print()
    if FAILURES:
        print(f"{len(FAILURES)} check(s) failed.")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
