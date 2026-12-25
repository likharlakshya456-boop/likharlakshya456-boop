# assets/ — SVG art guide

Eight hand-authored SVGs — six wide (1200px), two phone-width (400px). No build step, no external fonts, no scripts, no raster images. Edit them as source, not exported files.

| File | Size (in viewBox units) | Role | Animated |
| :--- | :--- | :--- | :--- |
| `avatar.svg` | 200 × 200 | Monogram avatar, top of README | Yes (orbit rings, pulse) |
| `hero-banner.svg` | 1200 × 320 | Hero: name, role, pipeline diagram, stats readout — desktop/tablet | Yes (pulse, dash flow, scan bar, aurora) |
| `hero-mobile.svg` | 400 × 540 | Same hero re-authored for phone width, stacked pipeline | No (static) |
| `ribbon.svg` | 1200 × 64 | "Available now" status strip | Yes (pulse, sweep, caret) |
| `divider.svg` | 1200 × 18 | Section divider, `aria-hidden` | Yes (glint slide) |
| `system-map.svg` | 1200 × 184 | Four-layer delivery flow diagram — desktop/tablet | Yes (dashed arrows) |
| `system-map-mobile.svg` | 400 × 560 | Same diagram stacked vertically for phone width | No (static) |
| `footer.svg` | 1200 × 104 | Closing banner, motto + contact | No |

## Responsive strategy

A 1200px-wide banner in a 390px phone column is scaled to ~⅓, so 13px labels land near 4 physical pixels. Bumping the desktop font sizes cannot fix that — the artwork itself has to be re-authored at phone scale.

So the two widest pieces ship in pairs, swapped with `<picture>`:

```html
<picture>
  <source media="(max-width: 720px)" srcset="./assets/hero-mobile.svg" />
  <img src="./assets/hero-banner.svg" width="100%" alt="…" />
</picture>
```

`<picture>` + `<source media>` is on GitHub's allowed-HTML list (the contribution-snake section uses the same element for dark/light). Rules for the phone variants:

- Author them at 400 units wide, **not** 1200 scaled down. Minimum 11.5px text; body text 12–12.5px.
- Static — no `@keyframes`. Users on phones get no motion at all, which also covers reduced-motion for free.
- Same palette, same `role="img"` + `aria-label`, same `viewBox` ratio sanity.
- Keep the content in sync with the wide version. Duplication is the price of legibility; `validate.py` cross-checks the three stat numbers in both hero files.

## Design tokens

Keep these consistent — every file uses the same palette:

| Token | Hex | Used for |
| :--- | :--- | :--- |
| Background deep | `#070b14` → `#0b1222` → `#0d152a` | Page/banner gradients |
| Surface | `#0f172a` | Chips, node boxes |
| Border | `#1e293b` | 1–1.5px strokes on every panel |
| Accent cyan | `#38bdf8` | Primary highlight, web layer |
| Accent indigo | `#818cf8` | Secondary highlight, backend layer |
| Accent violet | `#c084fc` | AI layer |
| Accent emerald | `#34d399` | Success/available/ship layer |
| Text primary | `#e2e8f0` / `#f1f5f9` | Headings and key values |
| Text body | `#cbd5e1` | Body copy |
| Text muted | `#94a3b8` / `#64748b` | Meta labels |

Fonts are system stacks only (no webfonts — GitHub blocks them):

```css
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace; }
.sans { font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
```

## Rules every file must follow

1. **Script-free.** No `<script>`, no `on*=` handlers, no `<foreignObject>`. GitHub's sanitizer strips them and the file renders blank.
2. **Reduced motion.** Every animated file ends its `<style>` block with:
   ```css
   @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
   ```
   CI fails without it.
3. **Accessible roots.** Informative art: `role="img"` + a descriptive `aria-label`. Pure decoration: `aria-hidden="true"`.
4. **Mobile-legible text.** Minimum 11px in viewBox units on the 1200-wide files; prefer 12–13px for meta text and 15px+ for body. On the 400-wide phone variants, minimum 11.5px and 12–12.5px for body. Never add 9–10px text.
5. **No plaintext email.** Use `name [at] domain [dot] com`. The only live `mailto:` is the email badge in `README.md`.
6. **Edit with anchors, not magic numbers.** All positions are absolute coordinates in the 1200-wide grid. The four `system-map.svg` cards sit at x = 26, 336, 636, 936 with widths 266/256/256/238 and 10px gaps between; keep that rhythm if you add a fifth card (it will not fit — widen the viewBox instead).

## Animation inventory

| Keyframe | File | Period | What moves |
| :--- | :--- | :--- | :--- |
| `spinCW` / `spinCCW` | avatar | 10 s / 16 s | Orbit rings rotate in opposite directions |
| `softPulse` | avatar | 2.4 s | Orbit nodes + availability dot fade |
| `pulseDot` | hero | 2.4 s | Status dots breathe |
| `dashFlow` | hero | 2.6 s | Pipeline edges march |
| `scanBar` | hero | 6.5 s | Top hairline sweeps left → right |
| `driftA` / `driftB` | hero | 15 s / 19 s | Blurred aurora blobs drift |
| `rbPulse` / `rbSweep` / `rbBlink` | ribbon | 2.2 s / 4.8 s / 1.4 s | Status dot, top sweep, terminal caret |
| `slide` | divider | 5.2 s | Gradient glint travels the line |
| `flow` | system-map | 2.1 s | `stroke-dashoffset` march on arrows |

All are linear/ease-in-out `infinite`. Nothing flashes faster than ~1 Hz, so there is no seizure risk even before the reduced-motion guard kicks in. The two phone variants are intentionally static.

## Editing workflow

```bash
# 1. Edit the SVG in a text editor (not Illustrator/Figma export — they add bloat)

# 2. Check it is still valid XML and still passes policy
python3 -c "import xml.etree.ElementTree as ET; ET.parse('assets/hero-banner.svg')"
python3 .github/scripts/validate.py

# 3. Preview: open the file in a browser
#    Animated SVGs animate on their own when opened directly.

# 4. Check contrast/legibility at phone width: zoom the browser to ~33%
```

## Changing a stat in the hero

The three numbers in the bottom stats line (`repos`, `live systems`, `backtest strategies`) are **not** free-floating. They must equal the `stats` dict in `README.md`'s `> whoami` block — in **both** `hero-banner.svg` and `hero-mobile.svg`. `validate.py` compares all three and fails on drift.

Edit the README dict, then both SVGs, then validate. Never edit an SVG alone.

## Verifying layout without a renderer

There is no SVG rasteriser in CI. Two cheap substitutes:

- `validate.py` fails on any `font-size` below the legibility floor and on malformed XML.
- For geometry, measure instead of eyeballing: `pip install pillow`, load `DejaVuSansMono.ttf` / `DejaVuSans-Bold.ttf` at the element's `font-size`, and compare `getlength(text)` against the container's right edge. DejaVu is wider than `ui-monospace`/Consolas, so a fit under DejaVu is a safe fit everywhere. Collapse whitespace first — SVG collapses runs of spaces by default.
