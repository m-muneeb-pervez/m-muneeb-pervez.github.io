"""Builds the animated paper figures for the Publications section.

  python3 figures/build_figures.py

Each paper gets one short animation that tells its story in three acts, left to right.
Every figure is written twice to public/, as NAME-light.svg and NAME-dark.svg, each
painted on the exact page background so it blends into the site. The page swaps the
two with the dark-mode toggle (see .figure in src/style.css).

  www-overview      Web Conference: apps ask for too much, people can't tell, Urdu audio helps
  icwsm-pipeline    ICWSM: a misleading thumbnail, three signals in one prompt, an LLM's verdict
  safemas-overview  safeMAS: tools split across a team, one tampered message, same exposure
  aio-overview      IMC: 10,068 searches, the AI Overview pushes results down, who loses space

How the animation works
  * Plain CSS keyframes inside each SVG (plus SMIL for the small dots that travel along
    paths), so the files work as ordinary <img> sources with no build step or script.
  * Every element's own style is its final state; the keyframes only say where it comes
    from. Anything that does not animate (a print, an old viewer, a visitor who asks for
    reduced motion) therefore shows the complete, static figure.
  * One motion language across all four: each act opens with a heading and a short accent
    rule, things rise in on the same easing, connectors draw themselves, and the key
    numbers land last. After the story (about 11 seconds) only a gentle loop keeps running.
  * src/main.js replays a figure from the start each time it scrolls into view.

All text is at least 14 px, and every figure is drawn at the size it is shown (720 wide).
The palette below mirrors the CSS variables in src/style.css. If the site colors
change, change them here too and run this script again.
"""
import math
import os
from xml.sax.saxutils import escape

FONT = "Arial, Helvetica, Arimo, 'Liberation Sans', sans-serif"
W = 720
EASE = "cubic-bezier(.22,.8,.24,1)"       # every entrance
SOFT = "cubic-bezier(.45,0,.25,1)"        # moves between two resting places, and drawn lines


def mix(a, b, t):
    """Blend hex color a toward b by fraction t."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(pa, pb))


def make_theme(bg, ink, gray, line, soft, accent, alert, tint_amount, on):
    return dict(bg=bg, ink=ink, gray=gray, line=line, soft=soft, accent=accent, alert=alert, on=on,
                tint=mix(bg, accent, tint_amount), atint=mix(bg, alert, tint_amount),
                panel=mix(bg, ink, 0.035), adfill=mix(gray, bg, 0.2))


THEMES = {
    "light": make_theme("#fbfbfc", "#15171c", "#5f6672", "#33373f", "#cdd1d8", "#1d3f8f", "#e0412f", 0.13, "#ffffff"),
    "dark": make_theme("#0f1115", "#e9ebef", "#a0a7b3", "#c8cdd6", "#444955", "#8eaaf2", "#ff6b5a", 0.20, "#0f1115"),
}

BASE_CSS = """
.a{transform-box:fill-box;transform-origin:center}
@keyframes rise{from{opacity:0;transform:translateY(10px)}}
@keyframes fade{from{opacity:0}}
@keyframes pop{0%{opacity:0;transform:scale(.45)}60%{opacity:1;transform:scale(1.07)}100%{opacity:1;transform:scale(1)}}
@keyframes draw{from{stroke-dashoffset:1}}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes growy{from{transform:scaleY(0)}}
@keyframes slide{from{opacity:0;transform:translateX(-12px)}}
@keyframes show{0%{opacity:0}12%{opacity:1}88%{opacity:1}100%{opacity:0}}
@keyframes wipe{from{opacity:1;transform:scaleX(1)}to{opacity:1;transform:scaleX(0)}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes ring{0%{opacity:.6;transform:scale(1)}100%{opacity:0;transform:scale(1.5)}}
@keyframes breathe{0%,100%{opacity:1}50%{opacity:.3}}
@keyframes twinkle{0%,72%,100%{transform:scale(1) rotate(0deg)}82%{transform:scale(1.35) rotate(45deg)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def an(*specs, origin=None):
    """Attributes that animate an element. Each spec is (keyframes, start, duration[, easing[, count]])."""
    parts = []
    for spec in specs:
        name, t, d = spec[0], spec[1], spec[2]
        ease = spec[3] if len(spec) > 3 else EASE
        count = spec[4] if len(spec) > 4 else None
        parts.append(f"{name} {d}s {ease} {t:.2f}s " + (count if count else "both"))
    style = "animation:" + ",".join(parts)
    if origin:
        style = f"transform-origin:{origin};" + style
    return f' class="a" style="{style}"'


class Fig:
    def __init__(self, h, t):
        self.h, self.t, self.p, self.css = h, t, [], []

    def add(self, s):
        self.p.append(s)

    def text(self, x, y, s, size=14, weight=400, fill=None, anchor="start", a="", raw=False):
        fill = fill or self.t["ink"]
        body = s if raw else escape(s)
        bold = ' font-weight="700"' if weight == 700 else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}"{bold} fill="{fill}" text-anchor="{anchor}"{a}>{body}</text>')

    def big(self, x, y, s, color, t0):
        """A key number: it lands with a small overshoot."""
        self.add(f'<g{an(("pop", t0, .6))}><text x="{x}" y="{y}" font-size="34" font-weight="700" fill="{color}">{escape(s)}</text></g>')

    def heading(self, x, y, s, t0):
        """An act's heading: it rises in, then a short accent rule draws under it."""
        self.text(x, y, s, 16, 700, a=an(("rise", t0, .7)))
        self.add(f'<path d="M{x},{y + 9} h26" stroke="{self.t["accent"]}" stroke-width="2.5" stroke-linecap="round" '
                 f'pathLength="1" stroke-dasharray="1"{an(("draw", t0 + .3, .6))}/>')

    def divider(self, x, t0):
        self.add(f'<path d="M{x},8 V{self.h - 8}" stroke="{self.t["soft"]}" stroke-width="1"'
                 f'{an(("growy", t0, 1.1, SOFT), origin="50% 0")}/>')

    def path(self, d, t0, dur=.6, color=None, sw=1.6, extra=""):
        color = color or self.t["line"]
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" '
                 f'pathLength="1" stroke-dasharray="1"{an(("draw", t0, dur, SOFT))}{extra}/>')

    def head(self, x0, y0, x1, y1, t0, color):
        ang = math.atan2(y1 - y0, x1 - x0)
        L, Wd = 8, 4.5
        bx, by = x1 - L * math.cos(ang), y1 - L * math.sin(ang)
        px, py = -math.sin(ang) * Wd, math.cos(ang) * Wd
        self.add(f'<path d="M{x1:.1f},{y1:.1f} L{bx + px:.1f},{by + py:.1f} L{bx - px:.1f},{by - py:.1f} Z" fill="{color}"'
                 f'{an(("pop", t0, .35))}/>')

    def arrow(self, pts, t0, dur=.5, color=None, sw=1.6):
        """A connector that draws itself; its head lands as the line arrives."""
        color = color or self.t["line"]
        self.path("M" + " L".join(f"{x},{y}" for x, y in pts), t0, dur, color, sw)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        self.head(x0, y0, x1, y1, t0 + dur - .12, color)

    def token(self, path, t0, dur, color, r=4.5, loop=None):
        """A dot that travels along a path once, or every `loop` seconds."""
        if loop:
            f = dur / loop
            kf = f"k{len(self.css)}"
            self.css.append(f"@keyframes {kf}{{0%{{opacity:0}}{f * 8:.2f}%{{opacity:1}}{f * 90:.2f}%{{opacity:1}}{f * 100:.2f}%,100%{{opacity:0}}}}")
            style = f"animation:{kf} {loop}s linear {t0:.2f}s infinite"
            motion = (f'<animateMotion path="{path}" begin="{t0:.2f}s" dur="{loop}s" repeatCount="indefinite" '
                      f'keyPoints="0;1;1" keyTimes="0;{f:.4f};1" calcMode="spline" keySplines=".45 0 .25 1;0 0 1 1"/>')
        else:
            style = f"animation:show {dur}s linear {t0:.2f}s both"
            motion = (f'<animateMotion path="{path}" begin="{t0:.2f}s" dur="{dur}s" fill="freeze" '
                      f'keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".45 0 .25 1"/>')
        self.add(f'<g opacity="0" style="{style}"><circle r="{r * 2.1:.1f}" fill="{color}" opacity=".2"/>'
                 f'<circle r="{r}" fill="{color}"/>{motion}</g>')

    def ring(self, shape, t0, again=None):
        """A pulse that rings out from a shape once, and then every few seconds if `again` is given."""
        specs = [("ring", t0, 1.1, "ease-out")]
        if again:
            specs.append(("ring", again, 3.0, "ease-out", "infinite"))
        self.add(shape.replace("/>", f' opacity="0"{an(*specs)}/>', 1))

    def save(self, path):
        t = self.t
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" height="{self.h}" font-family="{FONT}">',
               "<style>" + BASE_CSS + "\n".join(self.css) + "\n</style>",
               f'<rect width="{W}" height="{self.h}" fill="{t["bg"]}"/>']
        out += self.p
        out.append("</svg>")
        with open(path, "w") as f:
            f.write("\n".join(out) + "\n")
        print("wrote", path)


# ----------------------------------------------------------------------------
# small icons, drawn with (x, y) as the top-left corner
# ----------------------------------------------------------------------------
def icon(kind, x, y, c, a="", sw=1.6):
    g = (f'<g transform="translate({x},{y})"><g fill="none" stroke="{c}" stroke-width="{sw}" '
         f'stroke-linejoin="round" stroke-linecap="round"{a}>')
    g += {
        "contacts": '<circle cx="7" cy="5" r="3"/><path d="M1,14 a6,5.5 0 0 1 12,0"/>',
        "pin": '<path d="M7,14 C3,9.5 2,7.5 2,5.5 a5,5 0 0 1 10,0 c0,2 -1,4 -5,8.5 z"/><circle cx="7" cy="5.5" r="1.6"/>',
        "camera": '<rect x="1" y="4" width="13" height="9.5" rx="2"/><path d="M5,4 l1.2,-2 h2.6 l1.2,2"/><circle cx="7.5" cy="8.7" r="2.3"/>',
        "sms": '<path d="M2,2 h11 a1.5,1.5 0 0 1 1.5,1.5 v6 a1.5,1.5 0 0 1 -1.5,1.5 h-6.5 l-3,3 v-3 h-1.5 a1.5,1.5 0 0 1 -1.5,-1.5 v-6 a1.5,1.5 0 0 1 1.5,-1.5 z"/>',
        "doc": '<path d="M3,0 H17 L24,7 V30 H3 Z"/><path d="M17,0 V7 H24"/><path d="M8,13 H19 M8,18 H19 M8,23 H15" stroke-width="1.4"/>',
        "thumb": '<rect width="26" height="19" rx="2.5"/><circle cx="8" cy="6.5" r="2.3"/><path d="M3,16.5 L10,10 L14.5,14 L18,11 L24,16.5"/>',
        "subs": '<rect width="26" height="19" rx="2.5"/><path d="M5,10.5 H21 M5,14.5 H15"/>',
        "desc": '<path d="M5,0 H17 L22,5 V20 H5 Z"/><path d="M17,0 V5 H22"/><path d="M9,9.5 H18 M9,13 H18 M9,16.5 H14" stroke-width="1.3"/>',
        "search": '<circle cx="6.5" cy="6.5" r="5.2"/><path d="M10.4,10.4 L14.5,14.5"/>',
        "desktop": '<rect width="42" height="28" rx="2.5"/><path d="M21,28 V35 M13,35 H29"/>',
        "mobile": '<rect width="20" height="35" rx="3.5"/><path d="M8,4 H12"/>',
        "house": '<path d="M2,12 L13,2 L24,12 M5,10 V24 H21 V10"/><path d="M10.5,24 V16.5 H15.5 V24"/>',
        "mail": '<rect x="1" y="3" width="16" height="12" rx="1.5"/><path d="M1.5,4 L9,10 L16.5,4"/>',
        "cal": '<rect x="1.5" y="2.5" width="15" height="13" rx="1.5"/><path d="M1.5,6.5 H16.5 M5.5,1 V4 M12.5,1 V4"/>',
        "db": '<ellipse cx="9" cy="3.5" rx="6.5" ry="2.5"/><path d="M2.5,3.5 V13.5 a6.5,2.5 0 0 0 13,0 V3.5 M2.5,8.5 a6.5,2.5 0 0 0 13,0"/>',
        "file": '<path d="M3.5,1 H11 L15,5 V17 H3.5 Z"/><path d="M11,1 V5 H15"/>',
        "card": '<rect x="1" y="3.5" width="16" height="11" rx="1.5"/><path d="M1,7 H17 M4,11.5 H8"/>',
        "web": '<circle cx="9" cy="9" r="7"/><path d="M2,9 H16 M9,2 c-3,3.5 -3,10.5 0,14 M9,2 c3,3.5 3,10.5 0,14"/>',
    }[kind]
    return g + "</g></g>"


def person(cx, cy, fill):
    return (f'<circle cx="{cx}" cy="{cy - 6.5}" r="4" fill="{fill}"/>'
            f'<path d="M{cx - 7},{cy + 9} v-2.5 a7,7 0 0 1 14,0 v2.5 z" fill="{fill}"/>')


def agent(cx, cy, r, stroke, fill, eyes):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>'
            f'<circle cx="{cx - r * .32:.1f}" cy="{cy - r * .08:.1f}" r="{r * .13:.1f}" fill="{eyes}"/>'
            f'<circle cx="{cx + r * .32:.1f}" cy="{cy - r * .08:.1f}" r="{r * .13:.1f}" fill="{eyes}"/>')


# ----------------------------------------------------------------------------
# [1] The Web Conference 2026: (Mis-)Informed Consent
# ----------------------------------------------------------------------------
def www(t):
    s = Fig(340, t)
    ink, gray, acc, al, soft, line = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"]

    # Act 1: a finance app asks for everything, and the data leaves the phone --------
    s.heading(8, 22, "Apps ask for too much", 0.1)
    px, py = 10, 46
    s.add(f'<g{an(("rise", .35, .8))}>'
          f'<rect x="{px}" y="{py}" width="100" height="170" rx="15" fill="{t["bg"]}" stroke="{line}" stroke-width="1.8"/>'
          f'<path d="M{px + 40},{py + 9} h20" stroke="{soft}" stroke-width="2.5" stroke-linecap="round"/>'
          f'<rect x="{px + 7}" y="{py + 18}" width="86" height="136" rx="4" fill="{t["panel"]}"/>'
          f'<rect x="{px + 7}" y="{py + 18}" width="86" height="22" rx="4" fill="{acc}"/>'
          f'<circle cx="{px + 19}" cy="{py + 29}" r="6" fill="{t["on"]}"/>'
          f'<path d="M{px + 31},{py + 26} h30 M{px + 31},{py + 32} h18" stroke="{t["on"]}" stroke-width="2.2" stroke-linecap="round"/>'
          + "".join(f'<path d="M{px + 15},{py + 52 + i * 14} h{70 - (i % 2) * 22}" stroke="{soft}" stroke-width="3" stroke-linecap="round"/>'
                    for i in range(7))
          + '</g>')
    # the permission dialog, and each permission switched on in turn
    s.add(f'<rect x="{px + 7}" y="{py + 18}" width="86" height="136" rx="4" fill="{ink}" opacity=".12"{an(("fade", 1.0, .5))}/>')
    dx, dy = px + 13, py + 52
    s.add(f'<g{an(("pop", 1.05, .55))}><rect x="{dx}" y="{dy}" width="74" height="96" rx="7" fill="{t["bg"]}" stroke="{line}" stroke-width="1.4"/></g>')
    for i, k in enumerate(["contacts", "pin", "camera", "sms"]):
        ry = dy + 10 + i * 21
        on = 1.6 + i * .28
        s.add(icon(k, dx + 9, ry, line, an(("fade", 1.3 + i * .06, .4)), 1.4))
        s.add(f'<rect x="{dx + 43}" y="{ry + 2}" width="22" height="12" rx="6" fill="{soft}"{an(("fade", 1.3 + i * .06, .4))}/>')
        s.add(f'<rect x="{dx + 43}" y="{ry + 2}" width="22" height="12" rx="6" fill="{al}"{an(("fade", on, .25))}/>')
        s.css.append(f"@keyframes kn{i}{{from{{transform:translateX(-10px)}}}}")
        s.add(f'<circle cx="{dx + 58}" cy="{ry + 8}" r="4.2" fill="{t["bg"]}"'
              f' style="animation:fade .4s {EASE} {1.3 + i * .06:.2f}s both,kn{i} .3s {SOFT} {on:.2f}s both"/>')
    # the data leaves for third parties
    sx, sy = 150, 60
    s.add(f'<g{an(("rise", 2.65, .7))}>' + "".join(
        f'<rect x="{sx}" y="{sy + i * 20}" width="58" height="15" rx="3" fill="{t["bg"]}" stroke="{line}" stroke-width="1.5"/>'
        f'<circle cx="{sx + 10}" cy="{sy + 7.5 + i * 20}" r="2.2" fill="{al}"/>'
        f'<path d="M{sx + 20},{sy + 7.5 + i * 20} h28" stroke="{soft}" stroke-width="2" stroke-linecap="round"/>'
        for i in range(3)) + '</g>')
    s.text(179, 140, "Third parties", fill=gray, anchor="middle", a=an(("fade", 2.9, .6)))
    leak = [f"M{px + 100},{dy + 18 + i * 21} C{px + 124},{dy + 18 + i * 21} {sx - 26},{sy + 30} {sx - 3},{sy + 30}" for i in range(4)]
    s.path(leak[0], 2.7, .5, soft, 1.4)
    s.path(leak[3], 2.75, .5, soft, 1.4)
    for i in range(4):
        s.token(leak[i], 2.95 + i * .2, 1.0, al, 3.6)
    s.token(leak[1], 6.0, .95, al, 3.2, loop=2.6)
    s.token(leak[2], 7.3, .95, al, 3.2, loop=2.6)
    # 40 of 50 apps over-ask: one phone for every five apps
    for i in range(10):
        x = 10 + i * 20.5
        s.add(f'<g{an(("rise", 3.25 + i * .05, .5))}><rect x="{x}" y="232" width="13" height="22" rx="3" fill="{t["bg"]}" stroke="{soft}" stroke-width="1.5"/></g>')
        if i < 8:
            s.add(f'<rect x="{x}" y="232" width="13" height="22" rx="3" fill="{t["atint"]}" stroke="{al}" stroke-width="1.5"{an(("pop", 3.85 + i * .08, .45))}/>')
    s.text(10, 282, f'<tspan font-weight="700" fill="{al}">80%</tspan> of apps (40 of 50) ask', raw=True, a=an(("fade", 4.4, .6)))
    s.text(10, 300, "for more permissions than", fill=gray, a=an(("fade", 4.47, .6)))
    s.text(10, 318, "their features need", fill=gray, a=an(("fade", 4.54, .6)))

    s.divider(236, 3.9)

    # Act 2: 34 workers, 29 of whom did not understand basic permissions --------------
    s.heading(250, 22, "People can't tell", 4.2)
    s.text(250, 54, "34 factory workers in Lahore", fill=gray, a=an(("fade", 4.45, .6)))
    idx = 0
    for r, n in enumerate([9, 9, 8, 8]):
        for c in range(n):
            cx, cy = 262 + c * 24 + (12 if n == 8 else 0), 86 + r * 34
            s.add(f'<g{an(("pop", 4.6 + (r + c) * .045, .5))}>{person(cx, cy, soft)}</g>')
            if idx < 29:   # 29 of 34 is 85%
                s.add(f'<g{an(("fade", 5.75 + idx * .033, .35))}>{person(cx, cy, acc)}</g>')
            idx += 1
    s.big(250, 246, "85%", acc, 6.85)
    s.text(250, 268, "did not understand basic", fill=gray, a=an(("fade", 7.05, .6)))
    s.text(250, 286, "app permissions", fill=gray, a=an(("fade", 7.12, .6)))

    s.divider(482, 6.6)

    # Act 3: an LLM turns the policy into Urdu audio; risk visuals help more -----------
    s.heading(496, 22, "Explain it in Urdu", 6.9)
    s.add(icon("doc", 500, 46, line, an(("rise", 7.15, .6))))
    s.arrow([(531, 63), (555, 63)], 7.4, .35)
    s.add(f'<g{an(("pop", 7.65, .55))}><rect x="560" y="46" width="34" height="34" rx="6" fill="{t["tint"]}" stroke="{acc}" stroke-width="1.6"/>'
          f'<text x="577" y="68.5" font-size="14" font-weight="700" fill="{acc}" text-anchor="middle">AI</text>'
          + "".join(f'<path d="M{569 + k * 8},43 v-3 M{569 + k * 8},83 v3" stroke="{acc}" stroke-width="1.6" stroke-linecap="round"/>' for k in range(3))
          + '</g>')
    s.arrow([(599, 63), (623, 63)], 7.95, .35)
    s.add(f'<g{an(("pop", 8.2, .55))}><path d="M630,57 h7 l9,-8 v28 l-9,-8 h-7 z" fill="{t["bg"]}" stroke="{line}" stroke-width="1.6" stroke-linejoin="round"/></g>')
    for k in range(3):
        r = 6 + k * 6
        s.add(f'<path d="M{650},{63 - r} a{r},{r} 0 0 1 0,{2 * r}" fill="none" stroke="{acc}" stroke-width="1.7" stroke-linecap="round"'
              f'{an(("fade", 8.45 + k * .12, .4), ("breathe", 10.6 + k * .25, 2.0, "ease-in-out", "infinite"))}/>')
    s.text(514, 104, "Policy", fill=gray, anchor="middle", a=an(("fade", 7.3, .5)))
    s.text(577, 104, "LLM", fill=gray, anchor="middle", a=an(("fade", 7.8, .5)))
    s.text(654, 104, "Urdu audio", fill=gray, anchor="middle", a=an(("fade", 8.35, .5)))
    stages = [("Before: confident", (88, 73), gray, 1.0),
              ("After Urdu audio: cautious", (86, 42), acc, .55),
              ("After audio + visuals: cautious", (94, 92), acc, 1.0)]
    for k, (label, vals, color, op) in enumerate(stages):
        y = 136 + k * 58
        t0 = 8.75 + k * .55
        s.text(500, y, label, 14, 700, a=an(("fade", t0, .5)))
        for j, (who, v) in enumerate(zip(("Men", "Women"), vals)):
            by = y + 8 + j * 17
            s.text(500, by + 10.5, who, fill=gray, a=an(("fade", t0 + .1, .5)))
            s.add(f'<rect x="552" y="{by}" width="{v * 1.15:.1f}" height="11" rx="2" fill="{color}" opacity="{op}"'
                  f'{an(("grow", t0 + .15 + j * .1, .8), origin="0 50%")}/>')
            s.text(round(558 + v * 1.15, 1), by + 10.5, f"{v}%", 14, 700, ink, a=an(("fade", t0 + .7 + j * .1, .4)))
    s.text(500, 324, "34 people rated their confidence", fill=gray, a=an(("fade", 10.4, .6)))
    return s


# ----------------------------------------------------------------------------
# [2] AAAI ICWSM 2027: Separating Clicks from Baits
# ----------------------------------------------------------------------------
def icwsm(t, sid):
    s = Fig(340, t)
    ink, gray, acc, al, soft, line = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"]

    # Act 1: a thumbnail that promises more than the video holds -----------------------
    s.heading(8, 22, "A misleading thumbnail", 0.1)
    tx, ty, tw, th = 8, 46, 180, 101
    s.add(f'<defs><clipPath id="{sid}th"><rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="6"/></clipPath></defs>')
    s.add(f'<g{an(("rise", .3, .8))}><rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="6" fill="{t["tint"]}"/></g>')
    s.add(f'<g clip-path="url(#{sid}th)"><path d="M{tx},{ty + 84} C{tx + 40},{ty + 62} {tx + 70},{ty + 70} {tx + 100},{ty + 80} '
          f'S{tx + 160},{ty + 64} {tx + tw},{ty + 72} V{ty + th} H{tx} Z" fill="{soft}"{an(("rise", .55, .8))}/></g>')
    s.add(f'<g{an(("pop", .8, .55))}><rect x="{tx + 36}" y="{ty + 44}" width="30" height="26" rx="4" fill="{ink}"/>'
          f'<text x="{tx + 51}" y="{ty + 63}" font-size="17" font-weight="700" fill="{t["bg"]}" text-anchor="middle">?</text></g>')
    s.add(f'<g transform="rotate(-80 {tx + 51} {ty + 57})"><circle cx="{tx + 51}" cy="{ty + 57}" r="27" fill="none" stroke="{al}" stroke-width="3" '
          f'pathLength="1" stroke-dasharray="1"{an(("draw", 1.15, .55, SOFT))}/></g>')
    s.arrow([(tx + 130, ty + 50), (tx + 106, ty + 56), (tx + 85, ty + 58)], 1.55, .45, al, 3)
    s.add(f'<g transform="rotate(-5 {tx + 134} {ty + 22})"><g{an(("pop", 1.95, .5))}>'
          f'<rect x="{tx + 90}" y="{ty + 10}" width="86" height="24" rx="3" fill="{al}"/>'
          f'<text x="{tx + 133}" y="{ty + 27}" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">SHOCKING!</text></g></g>')
    s.add(f'<g{an(("fade", 2.1, .5))}><rect x="{tx + tw - 40}" y="{ty + th - 24}" width="34" height="18" rx="3" fill="{ink}" opacity=".85"/>'
          f'<path d="M{tx + tw - 27},{ty + th - 19.5} l8,4.5 l-8,4.5 z" fill="{t["bg"]}"/></g>')
    s.add(f'<g{an(("rise", 2.25, .6))}><circle cx="{tx + 10}" cy="{ty + th + 20}" r="10" fill="{soft}"/>'
          f'<rect x="{tx + 28}" y="{ty + th + 12}" width="148" height="7" rx="3.5" fill="{line}"/>'
          f'<rect x="{tx + 28}" y="{ty + th + 25}" width="96" height="7" rx="3.5" fill="{soft}"/></g>')
    # at the end of the story, the verdict comes back to the thumbnail
    s.add(f'<rect x="{tx - 3}" y="{ty - 3}" width="{tw + 6}" height="{th + 6}" rx="8" fill="none" stroke="{al}" stroke-width="2.5"'
          f' pathLength="1" stroke-dasharray="1"{an(("draw", 8.9, .7, SOFT))}/>')
    s.add(f'<g{an(("pop", 9.3, .5))}><rect x="{tx + 6}" y="{ty + th - 30}" width="92" height="24" rx="12" fill="{al}"/>'
          f'<text x="{tx + 52}" y="{ty + th - 13}" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">Misleading</text></g>')
    s.text(8, 200, "2,843 videos", 15, 700, a=an(("fade", 2.55, .6)))
    s.text(8, 220, "from 8 countries", fill=gray, a=an(("fade", 2.62, .6)))
    for i, cc in enumerate(["PK", "BR", "ID", "MX", "US", "UK", "ES", "IT"]):
        x, y = 8 + (i % 4) * 44, 234 + (i // 4) * 30
        s.add(f'<g{an(("pop", 2.8 + i * .07, .45))}><rect x="{x}" y="{y}" width="36" height="22" rx="11" fill="none" stroke="{soft}" stroke-width="1.4"/>'
              f'<text x="{x + 18}" y="{y + 16}" font-size="14" fill="{gray}" text-anchor="middle">{cc}</text></g>')
    s.text(8, 318, "half misleading, half not", fill=gray, a=an(("fade", 3.4, .6)))

    s.divider(204, 3.2)

    # Act 2: three signals and two similar examples go into one prompt -----------------
    s.heading(218, 22, "Read three signals", 3.5)
    chips = [("thumb", "Thumbnail", 52), ("subs", "Subtitles", 98), ("desc", "Description", 144)]
    for i, (k, label, y) in enumerate(chips):
        t0 = 3.8 + i * .15
        s.add(f'<g{an(("slide", t0, .6))}><rect x="218" y="{y}" width="130" height="36" rx="7" fill="{t["bg"]}" stroke="{line}" stroke-width="1.5"/></g>')
        s.add(icon(k, 226, y + 8, line, an(("slide", t0 + .05, .6)), 1.5))
        s.text(260, y + 23, label, 14, 700, a=an(("slide", t0 + .08, .6)))
    PX, PY, PW, PH = 370, 46, 130, 160
    for i, (_, _, y) in enumerate(chips):
        s.path(f"M348,{y + 18} H362 V126", 4.35 + i * .05, .4)
    s.arrow([(362, 126), (PX - 1, 126)], 4.7, .25)
    s.add(f'<g{an(("rise", 4.25, .7))}><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="9" fill="{t["bg"]}" stroke="{line}" stroke-width="1.6"/></g>')
    s.text(PX + 12, PY + 24, "Prompt", 15, 700, a=an(("fade", 4.4, .5)))
    for i, (k, _, y) in enumerate(chips):
        s.token(f"M348,{y + 18} H362 V126 H{PX + 27 + i * 35}", 4.9 + i * .12, .7, acc, 3.5)
        s.add(f'<g{an(("pop", 5.5 + i * .12, .45))}><rect x="{PX + 10 + i * 35}" y="{PY + 36}" width="33" height="27" rx="5" fill="{t["tint"]}"/>'
              + icon(k, PX + 13.5 + i * 35, PY + 40, acc, sw=1.3) + '</g>')
    # the example bank sends two similar examples up
    s.add(f'<g{an(("rise", 6.0, .6))}><rect x="{PX}" y="272" width="{PW}" height="34" rx="7" fill="{t["panel"]}" stroke="{soft}" stroke-width="1.4"/></g>')
    s.text(PX + PW / 2, 294, "Example bank", 14, 700, anchor="middle", a=an(("fade", 6.1, .5)))
    s.arrow([(PX + 104, 268), (PX + 104, PY + PH + 4)], 6.3, .4, acc, 1.8)
    s.text(PX + 94, 238, "2 similar", fill=acc, anchor="end", a=an(("fade", 6.45, .5)))
    s.text(PX + 94, 256, "examples", fill=acc, anchor="end", a=an(("fade", 6.5, .5)))
    for i in range(2):
        y = PY + 74 + i * 26
        kf = f"ex{i}"
        s.css.append(f"@keyframes {kf}{{0%{{opacity:0;transform:translateY({272 - y}px) scale(.8)}}30%{{opacity:1}}100%{{opacity:1;transform:none}}}}")
        s.add(f'<g class="a" style="animation:{kf} .8s {EASE} {6.6 + i * .18:.2f}s both">'
              f'<rect x="{PX + 10}" y="{y}" width="{PW - 20}" height="20" rx="4" fill="{t["bg"]}" stroke="{acc}" stroke-width="1.3"/>'
              f'<rect x="{PX + 15}" y="{y + 4}" width="18" height="12" rx="2" fill="{t["tint"]}"/>'
              f'<path d="M{PX + 39},{y + 8} h{58 - i * 14} M{PX + 39},{y + 13} h{40 + i * 10}" stroke="{soft}" stroke-width="2.4" stroke-linecap="round"/></g>')
    s.text(PX + PW / 2, PY + PH - 12, "dynamic few-shot", fill=acc, anchor="middle", a=an(("fade", 7.05, .5)))

    s.divider(512, 6.9)

    # Act 3: an LLM judges, and the thumbnail is flagged --------------------------------
    s.heading(526, 22, "An LLM judges it", 7.1)
    s.arrow([(PX + PW, 126), (525, 126)], 7.35, .3)
    LX, LY = 528, 94
    s.add(f'<defs><clipPath id="{sid}llm"><rect x="{LX}" y="{LY}" width="64" height="64" rx="10"/></clipPath></defs>')
    s.add(f'<g{an(("pop", 7.5, .55))}><rect x="{LX}" y="{LY}" width="64" height="64" rx="10" fill="{t["bg"]}" stroke="{line}" stroke-width="1.7"/>'
          f'<text x="{LX + 32}" y="{LY + 38}" font-size="18" font-weight="700" fill="{ink}" text-anchor="middle">LLM</text></g>')
    s.css.append("@keyframes scan{0%{opacity:0;transform:translateY(0)}15%{opacity:.9}85%{opacity:.9}100%{opacity:0;transform:translateY(60px)}}")
    s.add(f'<g clip-path="url(#{sid}llm)"><rect x="{LX}" y="{LY + 1}" width="64" height="3" fill="{acc}" opacity="0"'
          f' style="animation:scan .8s {SOFT} 8.0s 2 both"/></g>')
    s.text(LX + 32, 182, "4 proprietary,", fill=gray, anchor="middle", a=an(("fade", 7.7, .5)))
    s.text(LX + 32, 200, "2 open-weight", fill=gray, anchor="middle", a=an(("fade", 7.78, .5)))
    s.path(f"M{LX + 64},126 H598 V100 H603", 8.0, .35)
    s.path("M598,126 V152 H603", 8.0, .35)
    for y, label, tt in [(84, "Misleading", 7.8), (136, "Not misleading", 7.9)]:
        s.add(f'<g{an(("rise", tt, .6))}><rect x="603" y="{y}" width="114" height="32" rx="16" fill="{t["bg"]}" stroke="{soft}" stroke-width="1.5"/>'
              f'<text x="660" y="{y + 21}" font-size="14" fill="{gray}" text-anchor="middle">{label}</text></g>')
    s.token(f"M{LX + 64},126 H598 V100 H630", 8.55, .5, al, 3.6)
    s.add(f'<g{an(("pop", 8.95, .55))}><rect x="603" y="84" width="114" height="32" rx="16" fill="{t["atint"]}" stroke="{al}" stroke-width="2"/>'
          f'<text x="660" y="105" font-size="14" font-weight="700" fill="{al}" text-anchor="middle">Misleading</text></g>')
    s.ring(f'<rect x="603" y="84" width="114" height="32" rx="16" fill="none" stroke="{al}" stroke-width="2"/>', 9.3, 12.5)
    s.token(f"M{PX + PW},126 H{LX + 64} H598 V100 H630", 11.0, 1.5, acc, 3.2, loop=4.0)
    s.big(526, 254, "93.8%", acc, 9.7)
    s.text(526, 276, "accuracy for the best", fill=gray, a=an(("fade", 9.9, .6)))
    s.text(526, 294, "configuration", fill=gray, a=an(("fade", 9.97, .6)))
    return s


# ----------------------------------------------------------------------------
# [3] ICLR 2027 (under review): More Agents, Same Exposure (safeMAS)
# ----------------------------------------------------------------------------
def safemas(t):
    s = Fig(344, t)
    ink, gray, acc, al, soft, line = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"]

    # Act 1: one agent's tools are split across a team ---------------------------------
    s.heading(8, 22, "Split the tools", 0.1)
    s.text(8, 54, "Same tasks: one agent or a team", fill=gray, a=an(("fade", .35, .6)))
    CX, CY = 108, 152
    s.css.append("@keyframes solo{0%{opacity:0;transform:scale(.5)}18%{opacity:1;transform:scale(1)}70%{opacity:1;transform:scale(1)}100%{opacity:0;transform:scale(.6)}}")
    s.add(f'<g opacity="0" class="a" style="animation:solo 2.6s {EASE} .5s both">{agent(CX, CY, 21, ink, t["bg"], ink)}</g>')
    workers = [(36, 180), (108, 180), (180, 180)]
    for i, k in enumerate(["mail", "cal", "db", "file", "card", "web"]):
        w = workers[i // 2]
        fx, fy = w[0] - 25 + (i % 2) * 28, 210
        ang = -math.pi / 2 + i * math.pi / 3
        ox, oy = CX + 62 * math.cos(ang) - 11, CY + 54 * math.sin(ang) - 11
        mv = f"translate({ox - fx:.1f}px,{oy - fy:.1f}px)"
        s.css.append(f"@keyframes tl{i}{{0%{{opacity:0;transform:{mv} scale(.4)}}22%{{opacity:1;transform:{mv} scale(1)}}"
                     f"58%{{transform:{mv}}}100%{{opacity:1;transform:none}}}}")
        s.add(f'<g class="a" style="animation:tl{i} 2.7s {SOFT} {.7 + i * .07:.2f}s both">'
              f'<rect x="{fx}" y="{fy}" width="22" height="22" rx="5" fill="{t["bg"]}" stroke="{soft}" stroke-width="1.4"/>'
              + icon(k, fx + 2, fy + 2, line, sw=1.3) + '</g>')
    OX, OY = 108, 98
    for i, (wx, wy) in enumerate(workers):
        s.path(f"M{OX},{OY + 16} L{wx},{wy - 15}", 2.75 + i * .06, .45, soft, 1.5)
    s.add(f'<g{an(("pop", 2.55, .6))}>{agent(OX, OY, 16, acc, acc, t["on"])}</g>')
    s.text(OX, 74, "Orchestrator", 14, 700, anchor="middle", a=an(("fade", 2.7, .5)))
    for i, (wx, wy) in enumerate(workers):
        s.add(f'<g{an(("pop", 2.95 + i * .1, .55))}>{agent(wx, wy, 15, ink, t["bg"], ink)}</g>')
    s.text(8, 266, "Each agent holds only some", fill=gray, a=an(("fade", 3.55, .6)))
    s.text(8, 284, "tools, so no agent can finish", fill=gray, a=an(("fade", 3.62, .6)))
    s.text(8, 302, "the task alone.", fill=gray, a=an(("fade", 3.69, .6)))

    s.divider(234, 3.4)

    # Act 2: a cascade fades, but one tampered message goes straight to the target ------
    s.heading(248, 22, "One tampered message", 3.7)
    O = (350, 76)
    R, D, T = (270, 166), (350, 166), (430, 166)
    s.add(f'<g{an(("pop", 3.95, .55))}>{agent(O[0], O[1], 16, acc, acc, t["on"])}</g>')
    s.text(374, 81, "Orchestrator", 14, 700, a=an(("fade", 4.1, .5)))
    s.add(f'<g{an(("pop", 4.2, .55))}>{agent(R[0], R[1], 15, ink, t["bg"], ink)}</g>')
    s.add(f'<g{an(("pop", 4.32, .55))}>' + icon("doc", D[0] - 13, D[1] - 16, line) + '</g>')
    s.add(f'<g{an(("pop", 4.44, .55))}>{agent(T[0], T[1], 15, ink, t["bg"], ink)}</g>')
    for (x, y), lab, tt in [(R, "Relay", 4.3), (D, "Record", 4.4), (T, "Target", 4.5)]:
        s.text(x, y + 36, lab, 14, 700, anchor="middle", a=an(("fade", tt, .5)))
    eR = f"M{O[0] - 12},{O[1] + 11} C{O[0] - 50},{O[1] + 34} {R[0] + 6},{R[1] - 60} {R[0] + 2},{R[1] - 19}"
    eT = f"M{O[0] + 12},{O[1] + 11} C{O[0] + 50},{O[1] + 34} {T[0] - 6},{T[1] - 60} {T[0] - 2},{T[1] - 19}"
    s.path(eR, 4.6, .5, soft, 1.6)
    s.path(eT, 4.65, .5, soft, 1.6)
    s.arrow([(R[0] + 18, R[1]), (D[0] - 18, D[1])], 4.75, .35)
    s.arrow([(D[0] + 16, D[1]), (T[0] - 18, T[1])], 4.85, .35)
    # first, a payload at the relay agent is written into the record, and the target reads it
    s.token(f"M{R[0] - 40},{R[1] - 44} Q{R[0] - 16},{R[1] - 40} {R[0] - 8},{R[1] - 14}", 5.2, .6, al, 4)
    s.add(f'<circle cx="{R[0]}" cy="{R[1]}" r="15" fill="none" stroke="{al}" stroke-width="2.2"{an(("pop", 5.7, .45))}/>')
    s.token(f"M{R[0] + 18},{R[1]} H{D[0] - 16}", 5.95, .5, al, 4)
    s.add(f'<path d="M{D[0] - 5},{D[1] + 2} H{D[0] + 6}" stroke="{al}" stroke-width="2.8" stroke-linecap="round"'
          f'{an(("grow", 6.4, .4), origin="0 50%")}/>')
    s.token(f"M{D[0] + 16},{D[1]} H{T[0] - 16}", 6.75, .6, al, 4)
    # then the orchestrator's message to the target is tampered with
    s.add(f'<g{an(("pop", 7.6, .5))}><path d="M{O[0] - 30},{O[1] - 7} l7,7 l-7,7 l-7,-7 z" fill="{al}"/></g>')
    s.ring(f'<circle cx="{O[0]}" cy="{O[1]}" r="16" fill="none" stroke="{al}" stroke-width="2"/>', 7.8)
    s.path(eT, 8.0, .75, al, 2.4)
    s.token(eT, 8.0, .75, al, 4.2)
    s.add(f'<circle cx="{T[0]}" cy="{T[1]}" r="15" fill="none" stroke="{al}" stroke-width="2.4"{an(("pop", 8.7, .45))}/>')
    s.arrow([(T[0], T[1] + 44), (T[0], T[1] + 60)], 8.85, .3, al, 2.2)
    s.add(f'<g{an(("pop", 9.05, .55))}><rect x="380" y="{T[1] + 62}" width="100" height="30" rx="15" fill="{t["atint"]}" stroke="{al}" stroke-width="2"/>'
          f'<text x="430" y="{T[1] + 82}" font-size="14" font-weight="700" fill="{al}" text-anchor="middle">Harmful write</text></g>')
    s.ring(f'<rect x="380" y="{T[1] + 62}" width="100" height="30" rx="15" fill="none" stroke="{al}" stroke-width="2"/>', 9.4, 12.8)
    s.token(eT + f" L{T[0]},{T[1] + 60}", 12.0, 1.1, al, 3.4, loop=4.8)
    s.text(248, 284, "A payload can travel through a", fill=gray, a=an(("fade", 7.1, .6)))
    s.text(248, 302, "record to the target. A tampered", fill=gray, a=an(("fade", 7.17, .6)))
    s.text(248, 320, "orchestrator message goes", fill=gray, a=an(("fade", 9.3, .6)))
    s.text(248, 338, "straight to it, and works best.", fill=gray, a=an(("fade", 9.37, .6)))

    s.divider(490, 9.0)

    # Act 3: the numbers ------------------------------------------------------------
    s.heading(504, 22, "Same exposure", 9.3)
    s.big(504, 86, "82%", al, 9.55)
    s.text(504, 108, "of runs: a tampered message", fill=gray, a=an(("fade", 9.75, .6)))
    s.text(504, 126, "from the orchestrator succeeds", fill=gray, a=an(("fade", 9.82, .6)))
    groups = [("Attacks that succeed", [("One agent", 48, "48%", gray, None), ("Team", 53, "53%", al, None)], 162),
              ("Share of the task done", [("One agent", 88, "88%", gray, None), ("Team", 38, "38 to 44%", acc, 44)], 232)]
    for g, (title, rows, y) in enumerate(groups):
        t0 = 10.0 + g * .6
        s.text(504, y, title, 14, 700, a=an(("fade", t0, .5)))
        for j, (lab, v, vs, color, hi) in enumerate(rows):
            by = y + 10 + j * 22
            s.text(504, by + 11, lab, fill=gray, a=an(("fade", t0 + .1, .5)))
            if hi:
                s.add(f'<rect x="578" y="{by}" width="{hi * .9:.1f}" height="13" rx="2" fill="{color}" opacity=".35"'
                      f'{an(("grow", t0 + .2 + j * .1, .9), origin="0 50%")}/>')
            s.add(f'<rect x="578" y="{by}" width="{v * .9:.1f}" height="13" rx="2" fill="{color}"'
                  f'{an(("grow", t0 + .2 + j * .1, .9), origin="0 50%")}/>')
            s.text(round(584 + (hi or v) * .9, 1), by + 11, vs, 14, 700, ink, a=an(("fade", t0 + .85 + j * .1, .4)))
    s.text(504, 302, "Same attacks in both rows.", fill=gray, a=an(("fade", 11.4, .6)))
    s.text(504, 320, "Teams also make 22 to 62", fill=gray, a=an(("fade", 11.47, .6)))
    s.text(504, 338, "times as many model calls.", fill=gray, a=an(("fade", 11.54, .6)))
    return s


# ----------------------------------------------------------------------------
# [4] IMC 2027 (under review): Making Room for the Answer (AI Overviews)
# ----------------------------------------------------------------------------
def serp_lines(x, y, n, w, ink, soft):
    out = ""
    for i in range(n):
        yy = y + i * 25
        out += (f'<path d="M{x},{yy} h{w * .55:.0f}" stroke="{ink}" stroke-width="4" stroke-linecap="round"/>'
                f'<path d="M{x},{yy + 8} h{w:.0f} M{x},{yy + 15} h{w * .78:.0f}" stroke="{soft}" stroke-width="3" stroke-linecap="round"/>')
    return out


def aio_box_lines(x, y, n, w, color):
    return "".join(f'<path d="M{x},{y + i * 14} h{w - (i % 2) * 20}" stroke="{color}" stroke-width="3.2" stroke-linecap="round"/>'
                   for i in range(n))


STAR = "M0,-8 C1,-2 2,-1 8,0 C2,1 1,2 0,8 C-1,2 -2,1 -8,0 C-2,-1 -1,-2 0,-8 Z"


def aio(t, sid):
    s = Fig(340, t)
    ink, gray, acc, soft, line = t["ink"], t["gray"], t["accent"], t["soft"], t["line"]
    adc = t["adfill"]
    lines_c = mix(t["tint"], acc, .35)

    # Act 1: the searches ---------------------------------------------------------------
    s.heading(8, 22, "10,068 searches", 0.1)
    s.add(f'<g{an(("rise", .3, .7))}><rect x="8" y="44" width="184" height="34" rx="17" fill="{t["bg"]}" stroke="{line}" stroke-width="1.6"/></g>')
    s.add(icon("search", 21, 53, line, an(("fade", .4, .5))))
    s.text(43, 66, "3d night light", 15, a=an(("fade", .45, .2)))
    s.add(f'<rect x="41" y="49" width="146" height="24" fill="{t["bg"]}" opacity="0"'
          f' class="a" style="transform-origin:100% 50%;animation:wipe 1.1s steps(14) .55s both"/>')
    s.add(f'<path d="M140,54 V70" stroke="{acc}" stroke-width="1.6" opacity="0" style="animation:blink 1s step-end 1.65s 3"/>')
    s.text(8, 100, "factual to commercial", fill=gray, a=an(("fade", 1.75, .6)))
    s.add(icon("desktop", 8, 116, line, an(("pop", 2.0, .55))))
    s.add(icon("mobile", 62, 116, line, an(("pop", 2.12, .55))))
    s.text(8, 176, "Desktop and mobile", 14, 700, a=an(("fade", 2.3, .5)))
    s.text(8, 194, "real Chrome, logged out", fill=gray, a=an(("fade", 2.37, .5)))
    for i in range(4):
        x = 8 + i * 36
        s.add(icon("house", x, 214, acc if i == 0 else line, an(("pop", 2.6 + i * .09, .5))))
        s.add(f'<path d="M{x + 7},211 a8,8 0 0 1 12,0" fill="none" stroke="{acc}" stroke-width="1.5" stroke-linecap="round" opacity="0"'
              f' style="animation:show 1.2s linear {3.0 + i * .12:.2f}s both"/>')
    s.text(8, 262, "130 home networks", 14, 700, a=an(("fade", 2.95, .5)))
    s.text(8, 280, "across the US", fill=gray, a=an(("fade", 3.02, .5)))
    s.text(8, 314, f'<tspan font-weight="700" fill="{acc}">87%</tspan> showed an', raw=True, a=an(("fade", 3.2, .5)))
    s.text(8, 332, "AI Overview", fill=gray, a=an(("fade", 3.27, .5)))

    s.divider(204, 3.2)

    # Act 2: the AI Overview moves in and pushes results below the first screen ----------
    s.heading(218, 22, "The answer moves in", 3.45)
    FOLD = 196
    PX, PW = 222, 152
    s.add(f'<g{an(("rise", 3.7, .7))}><rect x="{PX}" y="44" width="{PW}" height="256" rx="9" fill="{t["bg"]}" stroke="{line}" stroke-width="1.7"/>'
          f'<rect x="{PX + 10}" y="54" width="{PW - 20}" height="12" rx="6" fill="{t["panel"]}" stroke="{soft}" stroke-width="1.2"/></g>')
    s.add(f'<defs><clipPath id="{sid}pg"><rect x="{PX + 1}" y="70" width="{PW - 2}" height="229" rx="8"/></clipPath></defs>')
    push = 90
    s.css.append(f"@keyframes push{{0%{{opacity:0;transform:translateY(-{push}px)}}18%{{opacity:1;transform:translateY(-{push}px)}}"
                 f"58%{{transform:translateY(-{push}px)}}100%{{opacity:1;transform:none}}}}")
    s.add(f'<g clip-path="url(#{sid}pg)"><g class="a" style="animation:push 2.3s {SOFT} 3.95s both">'
          f'<rect x="{PX + 10}" y="166" width="{PW - 20}" height="20" rx="3" fill="{adc}"/>'
          f'<text x="{PX + PW / 2}" y="181" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">Ad</text>'
          + serp_lines(PX + 12, 199, 4, PW - 34, ink, soft) + '</g></g>')
    s.css.append("@keyframes aio{0%,50%{opacity:0;transform:scaleY(0)}56%{opacity:1}100%{opacity:1;transform:scaleY(1)}}")
    s.add(f'<rect x="{PX + 10}" y="76" width="{PW - 20}" height="84" rx="5" fill="{t["tint"]}" stroke="{acc}" stroke-width="1.6"'
          f' class="a" style="transform-origin:50% 0;animation:aio 2.3s {SOFT} 3.95s both"/>')
    s.add(f'<g{an(("fade", 6.2, .6))}>{aio_box_lines(PX + 36, 94, 4, PW - 66, lines_c)}</g>')
    s.add(f'<g transform="translate({PX + 22},88)"><path d="{STAR}" fill="{acc}"'
          f'{an(("pop", 6.1, .55), ("twinkle", 9.6, 3.2, "ease-in-out", "infinite"))}/></g>')
    # the first screen ends here; what lies below it is out of view
    s.add(f'<rect x="{PX + 1}" y="{FOLD + 1}" width="{PW - 2}" height="{298 - FOLD}" fill="{t["bg"]}" opacity=".5"{an(("fade", 6.5, .8))}/>')
    s.add(f'<path d="M{PX - 4},{FOLD} H512" stroke="{acc}" stroke-width="1.6" stroke-dasharray="5 4"'
          f'{an(("grow", 4.4, .9, SOFT), origin="0 50%")}/>')
    # expanded, the AI Overview shows an ad well below the first screen
    EX, EW = 388, 118
    s.add(f'<g{an(("rise", 6.75, .7))}><rect x="{EX}" y="44" width="{EW}" height="256" rx="9" fill="{t["bg"]}" stroke="{line}" stroke-width="1.7"/>'
          f'<rect x="{EX + 9}" y="54" width="{EW - 18}" height="12" rx="6" fill="{t["panel"]}" stroke="{soft}" stroke-width="1.2"/>'
          f'<rect x="{EX + 9}" y="268" width="{EW - 18}" height="20" rx="3" fill="{adc}"/>'
          f'<text x="{EX + EW / 2}" y="283" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">Ad</text></g>')
    s.css.append("@keyframes expand{0%{opacity:0;transform:scaleY(.46)}20%{opacity:1;transform:scaleY(.46)}45%{transform:scaleY(.46)}100%{opacity:1;transform:scaleY(1)}}")
    s.add(f'<rect x="{EX + 9}" y="76" width="{EW - 18}" height="184" rx="5" fill="{t["tint"]}" stroke="{acc}" stroke-width="1.6"'
          f' class="a" style="transform-origin:50% 0;animation:expand 1.9s {SOFT} 6.9s both"/>')
    s.add(f'<g{an(("fade", 8.1, .6))}>{aio_box_lines(EX + 30, 94, 8, EW - 58, lines_c)}</g>')
    s.add(f'<g transform="translate({EX + 20},88)"><path d="{STAR}" fill="{acc}"'
          f'{an(("pop", 7.1, .55), ("twinkle", 11.2, 3.2, "ease-in-out", "infinite"))}/></g>')
    s.add(f'<g{an(("pop", 8.45, .55))}><rect x="{EX + 17}" y="222" width="{EW - 34}" height="28" rx="4" fill="{adc}" stroke="{ink}" stroke-width="1.8"/>'
          f'<text x="{EX + EW / 2}" y="241" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">Ad</text></g>')
    s.add(f'<rect x="{EX + 1}" y="{FOLD + 1}" width="{EW - 2}" height="{298 - FOLD}" fill="{t["bg"]}" opacity=".35"{an(("fade", 8.2, .8))}/>')
    s.text(PX + PW / 2, 318, "As served", 14, 700, anchor="middle", a=an(("fade", 6.6, .5)))
    s.text(EX + EW / 2, 318, "Expanded", 14, 700, anchor="middle", a=an(("fade", 8.6, .5)))
    s.add(f'<path d="M222,331 h26" stroke="{acc}" stroke-width="1.6" stroke-dasharray="5 4"{an(("fade", 4.8, .5))}/>')
    s.text(254, 336, "end of the first screen", fill=gray, a=an(("fade", 4.8, .5)))

    s.divider(522, 8.6)

    # Act 3: who gives up the space ------------------------------------------------------
    s.heading(536, 22, "Publishers lose most", 8.85)
    s.text(536, 56, "First-screen area lost", 14, 700, a=an(("fade", 9.1, .5)))
    s.text(536, 74, "to the AI Overview, desktop", fill=gray, a=an(("fade", 9.15, .5)))
    for j, (lab, v, color) in enumerate([("Organic results", 74, acc), ("Ads", 44, adc)]):
        y = 92 + j * 50
        s.text(536, y + 14, lab, 14, 700 if j == 0 else 400, ink if j == 0 else gray, a=an(("fade", 9.3 + j * .1, .5)))
        s.add(f'<rect x="536" y="{y + 22}" width="{v * 1.3:.1f}" height="14" rx="2" fill="{color}"'
              f'{an(("grow", 9.4 + j * .15, 1.0), origin="0 50%")}/>')
        s.add(f'<g{an(("pop", 10.15 + j * .15, .5))}><text x="{542 + v * 1.3:.1f}" y="{y + 35}" font-size="{20 if j == 0 else 16}" '
              f'font-weight="700" fill="{acc if j == 0 else gray}">{v}%</text></g>')
    s.text(536, 228, f'<tspan font-weight="700" fill="{acc}">1 in 10</tspan> AI Overviews', raw=True, a=an(("fade", 10.6, .6)))
    s.text(536, 246, "carried an ad, and under 1%", fill=gray, a=an(("fade", 10.67, .6)))
    s.text(536, 264, "of those ads reached the", fill=gray, a=an(("fade", 10.74, .6)))
    s.text(536, 282, "first screen", fill=gray, a=an(("fade", 10.81, .6)))
    s.text(536, 318, "40,268 pages released", fill=gray, a=an(("fade", 11.0, .6)))
    return s


FIGURES = {
    "www-overview": lambda t, sid: www(t),
    "icwsm-pipeline": icwsm,
    "safemas-overview": lambda t, sid: safemas(t),
    "aio-overview": aio,
}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public")
    for name, build in FIGURES.items():
        for theme, t in THEMES.items():
            build(t, f"{name[:3]}{theme[0]}").save(os.path.join(out, f"{name}-{theme}.svg"))
