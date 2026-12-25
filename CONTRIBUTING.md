# Contributing & maintenance

This repo is a GitHub profile README plus hand-authored SVG art. There is no build step — GitHub renders `README.md` directly. Everything below is about keeping it correct.

External contributors are welcome for typos and broken links. For anything structural (layout, palette, new sections), open an issue first.

---

## Quick start

```bash
git clone https://github.com/likharlakshya456-boop/likharlakshya456-boop.git
cd likharlakshya456-boop

# Validate everything CI validates (SVG XML, local refs, stats sync, action pins, secrets)
python3 -m pip install pyyaml
python3 .github/scripts/validate.py
```

The script exits non-zero on any failure. Run it before you push; the `validate` workflow runs the same checks and adds a link check.

---

## Where things live

| Path | Purpose |
| :--- | :--- |
| `README.md` | The profile page itself. |
| `assets/*.svg` | Hand-authored, script-free SVG art (see [`assets/README.md`](assets/README.md)). |
| `.github/scripts/validate.py` | All repo checks. The source of truth for "is this correct". |
| `.github/scripts/update_activity.py` | Rewrites the Recent Activity section. |
| `.github/workflows/validate.yml` | Runs validation + link check on every push and PR. |
| `.github/workflows/activity.yml` | Daily 06:00 UTC activity refresh, commits with `GITHUB_TOKEN`. |
| `.github/workflows/snake.yml` | Daily contribution snake, pushes to the `output` branch. |

---

## Common edits

### Update the stats (repos / live systems / backtest strategies)

The `stats` dict in the `> whoami` block is the **single source of truth**.

1. Edit `"stats": {"public_repos": N, "live_systems": N, "backtest_strategies": N}` in `README.md`.
2. Update the matching numbers in **both** hero SVGs — `assets/hero-banner.svg` and `assets/hero-mobile.svg`.
3. Run `python3 .github/scripts/validate.py` — it fails if any of the three disagree.
4. If `backtest_strategies` changed, also update the "23-strategy swing backtester" wording in the Bharat Market Lab blurb.

`public_repos` is also shown as a live GitHub API badge, so that badge can differ from the dict for a day after you create a repo. The dict is the number quoted in prose and in the hero art.

### Add or change a featured project

Add a `####` heading, a one-paragraph description, a `code`-style stack line, and a **Links:** line with live + source URLs. Keep the order: most impressive first. Do **not** re-add `github-readme-stats` pin cards — the headings already link to the repos, and the cards duplicated the same four projects (CI blocks them).

### Update the Recent Activity section

Normally you do nothing: `.github/workflows/activity.yml` rewrites it daily between the markers below.

```markdown
<!--START_SECTION:activity-->
...generated content...
<!--END_SECTION:activity-->
```

- Both markers must appear exactly once. Validation fails otherwise.
- To refresh by hand: `GITHUB_TOKEN=$(gh auth token) python3 .github/scripts/update_activity.py`
- The section only shows public PRs, issues and releases. On a quiet day it says "No recent public activity yet — new PRs, issues and releases appear here automatically." That is expected, not a bug.

### Edit the SVG art

Read [`assets/README.md`](assets/README.md) first. Non-negotiables:

- No `<script>`, no external fonts, no external images — GitHub's sanitizer strips or blocks them.
- Every animation must be disabled under `prefers-reduced-motion: reduce`.
- Keep `viewBox` and give the root a `role="img"` + `aria-label` (or `aria-hidden="true"` for pure decoration).
- Text below ~11px is unreadable once a 1200px-wide banner is scaled into a phone. Minimum 11px on the 1200-wide files, 11.5px on the phone variants, prefer 12–13px.
- The hero and the system map ship in pairs (`hero-banner.svg` / `hero-mobile.svg`, `system-map.svg` / `system-map-mobile.svg`) swapped with `<picture>` at 720px. If you change one, change its pair.

### Add a third-party badge or image

Every `shields.io` / `vercel.app` / `komarev` / `demolab` image is a request to a host that can rate-limit, slow down, or die. This page used to carry ~61 image requests; it now carries ~17. Before adding one:

- Is there a local SVG or plain text that says the same thing? Prefer that.
- Can an existing badge carry the new fact? Prefer that.
- Verifiable from the GitHub API? Use a `github/*` shields badge rather than a hardcoded number.

### Pin actions

Every `uses:` must be a 40-character commit SHA with the tag in a trailing comment:

```yaml
uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
```

Resolve a tag to a SHA with:

```bash
git ls-remote https://github.com/OWNER/REPO.git 'refs/tags/vX.Y.Z'
```

Dependabot (`.github/dependabot.yml`) opens monthly PRs to bump them — verify the SHA matches the new tag before merging.

### Secrets and contact details

- No tokens, keys, or `.env` files, ever. CI scans for common key patterns.
- Do not put a plaintext email inside an SVG (it is scraped). SVGs use `name [at] domain [dot] com`.
- The `mailto:` link on the email badge in `README.md` is the one intentional exception — it is the only working contact link.

---

## Pull requests

1. Branch off `main`.
2. Run `python3 .github/scripts/validate.py`.
3. Use a conventional-ish subject: `fix: correct assignment repo link`, `chore: update stats`, `ci: bump checkout`.
4. CI must be green. Link-check failures from third-party stats hosts are non-blocking by design.

## License

MIT — see [`LICENSE`](LICENSE). The SVG artwork is covered by the same license.
