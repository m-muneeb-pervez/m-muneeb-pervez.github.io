<div align="center">

<a href="https://m-muneeb-pervez.github.io/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/readme/banner-dark.svg">
  <img src=".github/readme/banner-light.svg" alt="Muneeb Pervez. Security, privacy, and measurements." width="720">
</picture>
</a>

**[Website](https://m-muneeb-pervez.github.io/)** &nbsp;&middot;&nbsp; [CV](https://m-muneeb-pervez.github.io/Muneeb_Pervez_CV.pdf) &nbsp;&middot;&nbsp; [Google Scholar](https://scholar.google.com/citations?user=hbiyx_0AAAAJ) &nbsp;&middot;&nbsp; [LinkedIn](https://www.linkedin.com/in/muneeb-pervez)

<br>

<a href="https://m-muneeb-pervez.github.io/">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset=".github/readme/theme-switch-still.webp">
  <img src=".github/readme/theme-switch.webp" alt="The site switching to dark mode and back: ink spills from the switch and spreads across the page" width="840">
</picture>
</a>

<sub>The dark mode switch spills ink across the page.</sub>

</div>

<br>

My personal site. It is one HTML page, some CSS, and a few small scripts, built with [Vite](https://vite.dev) and no framework.

## Things to click

| Try | What happens |
| :-- | :-- |
| **The dark mode switch** | Ink spreads from the switch, and the page in its new theme shows just behind the edge. |
| **My name** | It tears apart, scrambles into symbols, and locks back into place. |
| **My photo** | It breaks into random symbols that settle back into the picture. |
| **The M logo** | It glitches while you hover, and a click takes you back to the top. |

Visitors who ask their system for reduced motion get none of these effects.

## The papers, animated

Each paper has a short animation that explains it. Open one to watch it.

<details open>
<summary><b>[1] More Agents, Same Exposure</b> &middot; ICLR 2027, Main Conference</summary>
<br>

<a href="https://m-muneeb-pervez.github.io/#pub-1">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="public/safemas-overview-dark.svg">
  <img src="public/safemas-overview-light.svg" alt="Animated overview of safeMAS: tools split across a team of LLM agents, one tampered message, same exposure" width="100%">
</picture>
</a>

</details>

<details>
<summary><b>[2] (Mis-)Informed Consent</b> &middot; The ACM Web Conference 2026</summary>
<br>

<a href="https://m-muneeb-pervez.github.io/#pub-2">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="public/www-overview-dark.svg">
  <img src="public/www-overview-light.svg" alt="Animated overview of the Web Conference study: apps ask for too much, people cannot tell, Urdu audio helps" width="100%">
</picture>
</a>

</details>

<details>
<summary><b>[3] Separating Clicks from Baits</b> &middot; AAAI ICWSM 2027</summary>
<br>

<a href="https://m-muneeb-pervez.github.io/#pub-3">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="public/icwsm-pipeline-dark.svg">
  <img src="public/icwsm-pipeline-light.svg" alt="Animated overview of the ICWSM detector: a misleading thumbnail, three signals in one prompt, an LLM's verdict" width="100%">
</picture>
</a>

</details>

<details>
<summary><b>[4] Making Room for the Answer</b> &middot; under review at ACM IMC 2027</summary>
<br>

<a href="https://m-muneeb-pervez.github.io/#pub-4">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="public/aio-overview-dark.svg">
  <img src="public/aio-overview-light.svg" alt="Animated overview of the AI Overviews study: the searches, how the answer pushes results down, who loses space" width="100%">
</picture>
</a>

</details>

## Run it

```sh
npm install
npm run dev       # local development
npm run build     # production build in dist/
npm run preview   # serve dist/ locally
```

Every push to `main` builds the site and publishes it to GitHub Pages ([`deploy.yml`](.github/workflows/deploy.yml)). The build uses relative paths, so `dist/` also works on any other static host, at a domain root or a subpath.

## Where things live

| To change | Go to |
| :-- | :-- |
| Any text on the page | [`index.html`](index.html) |
| Colors, type, and layout | [`src/style.css`](src/style.css), with the palette at the top |
| The ink, name, and photo effects | [`src/ink.js`](src/ink.js), [`src/name-glitch.js`](src/name-glitch.js), [`src/photo-decode.js`](src/photo-decode.js) |
| The paper animations | [`figures/build_figures.py`](figures/build_figures.py) |
| Visit counting | [`src/analytics.js`](src/analytics.js) |
| The photo | `public/muneeb.jpg`, a square image that is also the link preview |
| The CV | `public/Muneeb_Pervez_CV.pdf` |
| The banner above | [`.github/readme/build_banner.py`](.github/readme/build_banner.py) |

Publications are numbered `[1]` to `[4]` and cited from the text with `<a class="cite" href="#pub-N">`. The photo and the CV links appear only when their files exist, so the site never links to a missing file.

<details>
<summary><b>How the paper animations work</b></summary>
<br>

The figures are SVGs. Each one exists twice in `public/`, as `NAME-light.svg` and `NAME-dark.svg`, with a transparent background so it sits on the page in either theme. An image cannot read the page's theme, so the page shows one file or the other depending on the dark mode switch.

The animation lives inside the SVG itself (CSS keyframes, plus SMIL for the dots that travel along lines), so the files work as plain `<img>` sources. Every element's resting style is its final state, so a print, an old viewer, or a visitor who asks for reduced motion sees the complete, still figure. `src/main.js` plays a figure again from the start each time it scrolls into view.

To regenerate all eight files:

```sh
python3 figures/build_figures.py
```

The script holds the palette (mirroring `src/style.css`), the shared motion style, and one function per figure:

| Figure | Function |
| :-- | :-- |
| `safemas-overview` | `safemas()` |
| `www-overview` | `www()` |
| `icwsm-pipeline` | `icwsm()` |
| `aio-overview` | `aio()` |

If a paper's numbers or the site's colors change, edit them there and run the script again. All four are drawn at 720 px wide, with text of at least 14 px. On phones each figure scrolls sideways inside its own box (`.fig-scroll` in `src/style.css`) instead of shrinking, and tapping it opens the full-size image.

</details>

<details>
<summary><b>How visits are counted</b></summary>
<br>

Visit counts use [Umami](https://umami.is): no cookies, no tracking across sites, no consent banner.

**What counts.** A visit counts only after the visitor scrolls, moves the mouse, touches the screen, or presses a key (the `INTERACTIONS` list in `src/analytics.js`). Browsers that identify as automated are skipped. CV opens, email clicks, and outbound links are recorded as events. Once a visit is counted, `section-view` records each section the visitor reaches, once, and `leave` records the seconds spent on the page.

**Where it runs.** Only in builds that have a website ID, and never on localhost, so `npm run dev` and a plain `npm run build` have it off. The deploy workflow passes the repository variable `UMAMI_WEBSITE_ID` to the build. Counting is locked to the site's hostname, so copies on other hosts report nothing. **If the site moves to a custom domain, add it to `VITE_UMAMI_DOMAINS` (comma separated) or counting stops.**

**To set it up from scratch.** Add a website with the domain `m-muneeb-pervez.github.io` at [cloud.umami.is](https://cloud.umami.is), copy its Website ID, and save it as `UMAMI_WEBSITE_ID` under Settings, Secrets and variables, Actions, Variables. Then run the deploy workflow again.

- **Leave your own browser out:** open the site and run `localStorage.setItem('umami.disabled', '1')` in the browser console, in each browser you use.
- **Turn it off:** delete the `UMAMI_WEBSITE_ID` variable and run the deploy workflow again.
- **Test it locally:** copy `.env.example` to `.env.production`, set `VITE_UMAMI_WEBSITE_ID`, and run `npm run build`.
- **Self-host Umami:** also set `VITE_UMAMI_SRC` to your instance's script URL.

</details>
