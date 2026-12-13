# mochi-site

Website of the iOS app **Mochi: Japan Travel Phrases** ([App Store](https://apps.apple.com/app/id6843756155)): landing page, Support, Privacy Policy, Terms of Use and press kit, in English, German, Spanish, French and Italian. Served by GitHub Pages on the custom domain `mochijapan.app` (DNS at Cloudflare, "DNS only"; `www` redirects to the apex).

- https://mochijapan.app/
- https://mochijapan.app/privacy/ · /terms/ · /support/ (the app links to these: don't move them)
- https://mochijapan.app/press/
- The same pages under `/de/`, `/es/`, `/fr/` and `/it/`

## Changing a page

The HTML files are generated and committed; GitHub Pages serves them as they are. Don't edit an `index.html` by hand: change `src/`, then run

    python3 build.py

(Python 3, nothing to install.) Commit `src/` and the generated pages together. `python3 build.py --check` tells you if they are out of step.

| What | Where |
|---|---|
| Landing page and press kit texts, titles, descriptions, labels | `src/content/<lang>/strings.json` |
| Support, privacy, terms | `src/content/<lang>/support.html`, `privacy.html`, `terms.html` |
| Page structure | `src/pages/` (head, language menu and badge are in `build.py`) |
| Text files inside the press kit ZIP | `src/press-kit/`, then `python3 build.py --press-kit` |
| Share images `assets/og*.png` | `src/og.html`, then `python3 build.py --og` (needs Google Chrome) and bump `OG_VERSION` |
| Styles and script | `home.css` (landing), `style.css` (other pages), `site.css` and `site.js` (all pages) |

Translations use the app's own terms: see `docs/l10n-style.md` in the app's repository (informal du / tú / tu / tu). When the English legal text changes, update all four translations and the date.

`assets/badges/` holds Apple's App Store badges, unmodified (from https://toolbox.marketingtools.apple.com/). Keep them at least 40 px high, with clear space of a quarter of their height.

Contact: support@mochijapan.app.
