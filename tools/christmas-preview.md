# Christmas homepage

> Retired 29 December 2026: `index.html` now carries the New Year intro and
> `/index-xmas` returns 404. Do not restore by copying `index-old.html` or
> `index-xmas.html` over `index.html`; both predate the current homepage content.
> Move only the marked Christmas blocks across.

Open `/` using the local server to view the Christmas homepage. It adds the
Christmas effects from `index-xmas.html` to the current homepage, including
its GCC regulatory updates. `index-old.html` saves the prior homepage exactly.
Apache blocks public requests to that backup.

All runtime files for the seasonal layer live together in `assets/christmas/`:

- `assets/christmas/christmas-effects.css`
- `assets/christmas/christmas-effects.js`
- `assets/christmas/evergreen.svg`
- `assets/christmas/ornaments.svg`
- `assets/christmas/snowflake.svg`
- `assets/christmas/santa.webp` and `assets/christmas/santa-arm.webp`
- `assets/christmas/great-vibes-christmas.woff2` and its `OFL.txt` licence

The greeting uses a locally hosted Great Vibes calligraphy subset for “Merry
Christmas”, sourced from Google Fonts under the SIL Open Font License. Snow
mixes small soft flakes with larger six-point crystals. Each flake has its own
random size, starting position, speed, opacity, horizontal drift and flutter.

Santa is an original 3D character in an animated-film style, modelled and
path-traced for this site; no stock art or third-party character is used. He is
two equally sized, stacked WebPs: the body and the waving forearm, which pivots
on the elbow through `transform-origin` in `.nk-xmas-santa-arm`. He stands
bottom right on wide screens and centred under the greeting on portrait phones.
Visitors who prefer reduced motion never download him. His two files sit outside
the audit's 15 KB budget, which covers the vector, font and code assets. The
source is in `tools/christmas-santa/`; to render him again (about 25 minutes on
an M4):

```sh
cd tools/christmas-santa
node render.mjs 0 704 880 96 /tmp/santa-body.raw
node render.mjs 1 704 880 256 /tmp/santa-arm.raw
python3 finish.py 704 880 /tmp/santa-body.raw /tmp/santa-arm.raw ../../assets/christmas
```

The introduction runs on each page visit: 2.5 seconds minimum, followed by a
900 ms fade. It waits for local fonts and the first hero background, with a
4.2 second readiness limit. An independent 6 second fallback reveals the page
if the seasonal script is unavailable. It never waits on `window.load` or
third-party requests. Enter website, Escape, Tab, focus on another control, or
scrolling dismisses the introduction immediately.
The seasonal script loads asynchronously so a stalled download cannot delay
the shared navigation, form and consent scripts.

Reduced motion skips the introduction and particles entirely. The page's
Pause festive effects button pauses the continuing margin decoration. CSS
animations also pause in hidden tabs. Mobile uses fewer and smaller particles
and gifts. Decorative layers never receive pointer events, and the original
cookie controls and dialogs remain above the introduction.

Timing constants are at the start of the Christmas JavaScript. After changing
either seasonal CSS or JS, refresh its SHA-256 version prefix (first 12 hex
characters) in `index.html` and `index-xmas.html`, matching this repository's
asset convention.

## Verification

With Playwright installed and local Chrome available, run:

```sh
python3 tools/audit-christmas.py --base-url http://127.0.0.1:8766
```

Use `--browser` to select a different Chromium executable. Screenshots and a
JSON report are written to `/tmp/nikki-xmas-audit`. The audit mocks external
resources, CAPTCHA and enquiry delivery; it sends no real lead submissions.
It verifies asset versions, desktop/tablet/mobile/landscape layouts, loader
recovery, reduced motion, controls, menus, forms and dialogs. Pass
`--original-sha256` with the pre-change homepage hash to verify the backup and
the addition of Christmas markup.

