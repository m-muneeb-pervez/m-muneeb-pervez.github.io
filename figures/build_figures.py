"""Builds the animated paper figures for the Publications section.

  python3 figures/build_figures.py

Each paper gets one short animation that tells its story in a few beats.
Every figure is written twice to public/, as NAME-light.svg and NAME-dark.svg, each
with a transparent background so it sits on the page in either theme. The page swaps the
two with the dark-mode toggle (see .figure in src/style.css).

  www-overview      Web Conference: one phone drives the story; apps, people and what changed react to it
  icwsm-pipeline    ICWSM: an LLM sweeps a feed of thumbnails and sorts it into misleading and not
  safemas-overview  safeMAS: tools split across a team, one tampered message, same exposure
  aio-overview      ACM IMC: 10,068 searches, the AI Overview pushes results down, who loses space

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
@keyframes draw{0%{stroke-dashoffset:1;opacity:0}1%{opacity:1}}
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
        specs = [("ring", t0, 1.1, "ease-out", "forwards")]
        if again:
            specs.append(("ring", again, 3.0, "ease-out", "infinite"))
        self.add(shape.replace("/>", f' opacity="0"{an(*specs)}/>', 1))

    def save(self, path):
        t = self.t
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" height="{self.h}" font-family="{FONT}">',
               "<style>" + BASE_CSS + "\n".join(self.css) + "\n</style>"]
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
# [2] The ACM Web Conference 2026: (Mis-)Informed Consent
# ----------------------------------------------------------------------------
def www(t, sid):
    s = Fig(340, t)
    ink, gray, acc, al, soft, line, bg = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"], t["bg"]
    s.css.append("@keyframes held{0%{opacity:0}5%{opacity:1}92%{opacity:1}100%{opacity:0}}")
    s.add(f'<defs><clipPath id="{sid}scr"><rect x="50" y="40" width="150" height="262" rx="6"/></clipPath>'
          f'<clipPath id="{sid}pol"><rect x="50" y="78" width="150" height="224"/></clipPath>'
          f'<linearGradient id="{sid}sw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{acc}" stop-opacity="0"/>'
          f'<stop offset=".8" stop-color="{acc}" stop-opacity=".25"/><stop offset="1" stop-color="{acc}" stop-opacity=".7"/></linearGradient>'
          f'<radialGradient id="{sid}gl"><stop offset="0" stop-color="{acc}" stop-opacity=".22"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></radialGradient></defs>')

    # the phone, which drives the whole story ---------------------------------------------
    s.add(f'<circle cx="125" cy="170" r="150" fill="url(#{sid}gl)"{an(("fade", 6.2, 1.2))}/>')
    s.add(f'<g{an(("rise", .1, .9))}><rect x="40" y="12" width="170" height="316" rx="26" fill="{bg}" stroke="{line}" stroke-width="2"/>'
          f'<rect x="50" y="40" width="150" height="262" rx="6" fill="{t["panel"]}"/>'
          f'<path d="M110,26 h30" stroke="{soft}" stroke-width="4" stroke-linecap="round"/>'
          f'<path d="M105,315 h40" stroke="{soft}" stroke-width="3" stroke-linecap="round"/></g>')
    # 1. a finance app asks for everything, and gets it
    A0, AD = .5, 3.1
    s.add(f'<g opacity="0" style="animation:held {AD}s linear {A0}s both">'
          f'<rect x="50" y="40" width="150" height="30" fill="{acc}"/>'
          f'<circle cx="66" cy="55" r="7" fill="{t["on"]}"/>'
          f'<text x="80" y="60" font-size="14" font-weight="700" fill="{t["on"]}">Finance app</text>'
          f'<rect x="50" y="70" width="150" height="232" fill="{ink}" opacity=".08"/>'
          f'<g{an(("pop", .8, .55))}><rect x="58" y="84" width="134" height="180" rx="10" fill="{bg}" stroke="{soft}" stroke-width="1.2"/>'
          f'<text x="68" y="107" font-size="14" font-weight="700" fill="{ink}">Allow access?</text></g>')
    for i, (k, label) in enumerate([("contacts", "Contacts"), ("pin", "Location"), ("camera", "Camera"), ("sms", "Messages")]):
        y = 118 + i * 28
        on = 1.35 + i * .28
        s.add(icon(k, 66, y, line, an(("fade", 1.0 + i * .06, .4)), 1.4))
        s.add(f'<text x="88" y="{y + 12}" font-size="14" fill="{ink}"{an(("fade", 1.0 + i * .06, .4))}>{label}</text>')
        s.add(f'<rect x="160" y="{y + 1}" width="24" height="13" rx="6.5" fill="{soft}"{an(("fade", 1.0 + i * .06, .4))}/>'
              f'<rect x="160" y="{y + 1}" width="24" height="13" rx="6.5" fill="{al}"{an(("fade", on, .25))}/>')
        s.css.append(f"@keyframes kn{i}{{from{{transform:translateX(-11px)}}}}")
        s.add(f'<circle cx="177.5" cy="{y + 7.5}" r="4.5" fill="{bg}" style="animation:fade .4s {EASE} {1.0 + i * .06:.2f}s both,kn{i} .3s {SOFT} {on:.2f}s both"/>')
    s.add(f'<g{an(("pop", 1.25, .5))}><rect x="68" y="232" width="114" height="24" rx="12" fill="{al}"/>'
          f'<text x="125" y="249" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">Allow all</text></g>')
    s.ring(f'<circle cx="125" cy="244" r="13" fill="none" stroke="{al}" stroke-width="2.5"/>', 2.55)
    s.add(f'<circle cx="125" cy="244" r="9" fill="{ink}" fill-opacity=".28" opacity="0" style="animation:show .5s linear 2.4s both"/>')
    s.add('</g>')
    # 2. then the privacy policy: a wall of English that never ends
    P0, PD = 3.45, 2.75
    lines = "".join(f'<path d="M62,{84 + i * 9} h{124 - (i * 37) % 52}" stroke="{soft}" stroke-width="3" stroke-linecap="round"/>' for i, _ in enumerate(range(44)))
    s.css.append("@keyframes scroll{to{transform:translateY(-150px)}}")
    s.add(f'<g opacity="0" style="animation:held {PD}s linear {P0}s both">'
          f'<text x="62" y="64" font-size="14" font-weight="700" fill="{gray}">Privacy policy</text>'
          f'<path d="M62,73 H188" stroke="{soft}" stroke-width="1"/>'
          f'<g clip-path="url(#{sid}pol)"><g style="animation:scroll 6s linear {P0}s both">{lines}</g></g></g>')
    # 3. an LLM rewrites it: Urdu audio, and a picture for each risk
    s.css.append("@keyframes sweep{0%{opacity:0;transform:translateY(0)}10%{opacity:1}88%{opacity:1}100%{opacity:0;transform:translateY(300px)}}")
    s.add(f'<g clip-path="url(#{sid}scr)"><rect x="50" y="-20" width="150" height="60" fill="url(#{sid}sw)" opacity="0"'
          f' style="animation:sweep 1s {SOFT} 5.75s both"/></g>')
    # the LLM's version gets its own header bar, inside the screen
    s.add(f'<rect x="50" y="40" width="150" height="30" fill="{acc}"{an(("fade", 6.05, .45))}/>')
    s.add(f'<g transform="translate(66,55)"><g{an(("pop", 6.1, .55), ("twinkle", 7.0, 3.2, "ease-in-out", "infinite"))}>'
          f'<path d="{STAR}" transform="scale(1.05)" fill="{t["on"]}"/></g></g>')
    s.text(80, 60, "LLM version", 14, 700, t["on"], a=an(("fade", 6.15, .5)))
    s.add(f'<g{an(("pop", 6.25, .55))}><circle cx="80" cy="104" r="19" fill="{acc}"/>'
          f'<path d="M74,94.5 l15,9.5 l-15,9.5 z" fill="{t["on"]}"/></g>')
    s.text(108, 109, "Urdu audio", 14, 700, acc, a=an(("fade", 6.4, .5)))
    s.css.append("@keyframes wave{0%,100%{transform:scaleY(.3)}50%{transform:scaleY(1)}}")
    for i, hgt in enumerate([8, 16, 24, 14, 28, 20, 32, 18, 26, 12, 30, 22, 16, 26, 10, 20, 14, 8, 12]):
        s.add(f'<rect x="{64 + i * 6.6:.1f}" y="{156 - hgt / 2}" width="3.6" height="{hgt}" rx="1.8" fill="{acc}"'
              f' class="a" style="animation:growy .45s {EASE} {6.4 + i * .03:.2f}s both,'
              f'wave {0.8 + (i % 4) * .16:.2f}s ease-in-out {7.0 + i * .05:.2f}s infinite"/>')
    s.text(62, 200, "Risk visuals", 14, 700, ink, a=an(("fade", 6.9, .5)))
    for i, k in enumerate(["contacts", "pin", "camera", "sms"]):
        x, y = 62 + (i % 2) * 66, 210 + (i // 2) * 44
        t0 = 7.0 + i * .12
        s.add(f'<g{an(("pop", t0, .5))}><rect x="{x}" y="{y}" width="60" height="38" rx="7" fill="{bg}" stroke="{soft}" stroke-width="1.2"/></g>')
        s.add(icon(k, x + 22, y + 11, line, an(("fade", t0 + .1, .4)), 1.5))
        s.add(f'<circle cx="{x + 54}" cy="{y + 6}" r="5" fill="{al}" stroke="{bg}" stroke-width="1.5"{an(("pop", t0 + .2, .4))}/>')
    # sound travels from the phone to the people
    s.css.append("@keyframes go{0%{opacity:0;transform:translateX(0)}25%{opacity:.9}100%{opacity:0;transform:translateX(66px)}}")
    for j in range(3):
        s.add(f'<path d="M216,92 a20,20 0 0 1 0,40" fill="none" stroke="{acc}" stroke-width="2.4" stroke-linecap="round" opacity="0"'
              f' style="animation:go 1.8s ease-out {6.5 + j * .6:.2f}s infinite"/>')

    # the right side: apps, people, and what changed ----------------------------------------
    X0 = 298
    s.text(X0, 22, f'<tspan font-weight="700" fill="{al}">80%</tspan> of apps (40 of 50) ask for too much', raw=True, a=an(("fade", 2.45, .6)))
    over = sorted(range(50), key=lambda k: (k * 37) % 50)[:40]
    for k in range(50):
        x, y = X0 + (k % 25) * 16.4, 34 + (k // 25) * 16
        s.add(f'<rect x="{x:.1f}" y="{y}" width="12" height="12" rx="3" fill="none" stroke="{soft}" stroke-width="1.3"{an(("pop", 1.3 + (k % 25) * .02, .4))}/>')
        if k in over:
            s.add(f'<rect x="{x:.1f}" y="{y}" width="12" height="12" rx="3" fill="{t["atint"]}" stroke="{al}" stroke-width="1.5"'
                  f'{an(("pop", 2.0 + (k % 25) * .035, .4))}/>')
    confused = sorted(range(34), key=lambda k: (k * 23) % 34)[:29]
    for k in range(34):
        x, hy = 306 + (k % 17) * 23.6, 100 + (k // 17) * 42
        t0 = 3.55 + (k % 17) * .03 + (k // 17) * .08
        body = (f'<circle cx="{x:.1f}" cy="{hy}" r="5.5" fill="{{f}}"/>'
                f'<path d="M{x - 8:.1f},{hy + 18} v-3 a8,8 0 0 1 16,0 v3 z" fill="{{f}}"/>')
        s.add(f'<g{an(("rise", t0, .5))}>{body.format(f=t["adfill"])}</g>')
        s.add(f'<g{an(("fade", 7.0 + (k % 17) * .04, .4))}>{body.format(f=mix(t["adfill"], acc, .7))}</g>')
        if k in confused:
            q0 = 4.15 + ((k * 7) % 17) * .05
            s.add(f'<text x="{x:.1f}" y="{hy - 10}" font-size="14" font-weight="700" fill="{gray}" text-anchor="middle" opacity="0"'
                  f' style="animation:held {7.0 + (k % 17) * .04 - q0:.2f}s linear {q0:.2f}s both">?</text>')
    s.text(X0, 186, f'<tspan font-weight="700" fill="{acc}">85%</tspan> of 34 factory workers in Lahore did not', raw=True, a=an(("fade", 4.4, .6)))
    s.text(X0, 204, "understand basic app permissions", a=an(("fade", 4.47, .6)))

    # three stages, lit in turn
    stages = [(X0, 68, "Before", 7.4), (X0 + 82, 100, "Urdu audio", 8.9), (X0 + 196, 86, "+ visuals", 10.4)]
    for j, (x, w, label, on) in enumerate(stages):
        s.add(f'<g{an(("rise", 7.1 + j * .07, .5))}><rect x="{x}" y="222" width="{w}" height="24" rx="12" fill="none" stroke="{soft}" stroke-width="1.3"/>'
              f'<text x="{x + w / 2}" y="239" font-size="14" font-weight="700" fill="{gray}" text-anchor="middle">{label}</text></g>')
        c = al if j == 0 else acc
        s.add(f'<g{an(("pop", on, .45))}><rect x="{x}" y="222" width="{w}" height="24" rx="12" fill="{c}"/></g>')
        s.text(x + w / 2, 239, label, 14, 700, t["on"], "middle", a=an(("fade", on + .25, .3)))
        if j:
            s.path(f"M{stages[j - 1][0] + stages[j - 1][1] + 2},234 H{x - 2}", on - .3, .3, soft, 1.5)
    BX, BW = 362, 250
    s.css.append("@keyframes conf{0%{opacity:1;transform:scaleX(0)}30%{transform:scaleX(1)}82%{opacity:1}100%{opacity:0;transform:scaleX(1)}}")
    for j, (who, c, v1, v2) in enumerate([("Men", 88, 86, 94), ("Women", 73, 42, 92)]):
        y = 262 + j * 30
        s.text(X0, y + 11, who, 14, 700, a=an(("fade", 7.2 + j * .08, .5)))
        s.add(f'<rect x="{BX}" y="{y}" width="{BW}" height="12" rx="6" fill="{t["panel"]}" stroke="{soft}" stroke-width=".8"{an(("fade", 7.2 + j * .08, .5))}/>')
        s.add(f'<rect x="{BX}" y="{y}" width="{BW * c / 100:.1f}" height="12" rx="6" fill="{al}" opacity="0"'
              f' class="a" style="transform-origin:0 50%;animation:conf 2.0s {SOFT} {7.5 + j * .08:.2f}s both"/>')
        kf = f"cb{j}"
        r = v1 / v2
        s.css.append(f"@keyframes {kf}{{0%{{transform:scaleX(0)}}30%,62%{{transform:scaleX({r:.3f})}}100%{{transform:scaleX(1)}}}}")
        s.add(f'<rect x="{BX}" y="{y}" width="{BW * v2 / 100:.1f}" height="12" rx="6" fill="{acc}"'
              f' class="a" style="transform-origin:0 50%;animation:{kf} 2.6s {SOFT} {9.0 + j * .08:.2f}s both"/>')
        vx = BX + BW + 10
        s.add(f'<text x="{vx}" y="{y + 12}" font-size="15" font-weight="700" fill="{al}" opacity="0" style="animation:held 1.7s linear {7.6 + j * .08:.2f}s both">{c}%</text>')
        s.add(f'<text x="{vx}" y="{y + 12}" font-size="15" font-weight="700" fill="{gray}" opacity="0" style="animation:held 1.5s linear {9.35 + j * .08:.2f}s both">{v1}%</text>')
        s.add(f'<g{an(("pop", 10.85 + j * .08, .5))}><text x="{vx}" y="{y + 12}" font-size="15" font-weight="700" fill="{acc}">{v2}%</text></g>')
    s.add(f'<text x="{X0}" y="332" font-size="14" fill="{gray}" opacity="0" style="animation:held 1.7s linear 7.5s both">felt confident installing the finance app</text>')
    s.text(X0, 332, "were cautious about installing it", fill=gray, a=an(("fade", 9.15, .5)))
    return s


# ----------------------------------------------------------------------------
# [3] AAAI ICWSM 2027: Separating Clicks from Baits
# ----------------------------------------------------------------------------
def thumb(t, kind, w=104, h=58):
    """One video thumbnail at the origin. Kinds starting with m are clickbait, g are ordinary."""
    acc, al, ink, bg, gray = t["accent"], t["alert"], t["ink"], t["bg"], t["gray"]
    night, dusk, day, room = mix(bg, acc, .5), mix(bg, acc, .3), mix(bg, acc, .15), mix(bg, gray, .22)
    dark = mix(acc, ink, .45)
    o = ""
    if kind == "m1":    # a mystery box, circled, with an arrow
        o += (f'<rect width="{w}" height="{h}" fill="{night}"/><path d="M0,44 C30,38 60,42 104,40 V58 H0 Z" fill="{dark}"/>'
              f'<rect x="26" y="20" width="18" height="16" rx="2" fill="{ink}"/><text x="35" y="33" font-size="12" font-weight="700" fill="{bg}" text-anchor="middle">?</text>'
              f'<circle cx="35" cy="28" r="15" fill="none" stroke="{al}" stroke-width="2.6"/>'
              f'<path d="M84,12 L56,24" stroke="{al}" stroke-width="3" stroke-linecap="round"/><path d="M52,26 l8,-7 l1,6 z" fill="{al}"/>')
    elif kind == "m2":  # a shocked face and a banner
        o += (f'<rect width="{w}" height="{h}" fill="{dusk}"/>'
              f'<circle cx="30" cy="30" r="17" fill="{bg}" stroke="{al}" stroke-width="2.4"/>'
              f'<circle cx="24" cy="25" r="2.4" fill="{ink}"/><circle cx="36" cy="25" r="2.4" fill="{ink}"/><ellipse cx="30" cy="36" rx="4.5" ry="6" fill="{ink}"/>'
              f'<g transform="rotate(-7 76 22)"><rect x="54" y="13" width="44" height="17" rx="2" fill="{al}"/>'
              f'<text x="76" y="26.5" font-size="12" font-weight="700" fill="{t["on"]}" text-anchor="middle">!!!</text></g>')
    elif kind == "m3":  # before and after, split by a red arrow
        o += (f'<rect width="{w / 2}" height="{h}" fill="{room}"/><rect x="{w / 2}" width="{w / 2}" height="{h}" fill="{night}"/>'
              f'<circle cx="26" cy="30" r="10" fill="{mix(room, ink, .35)}"/><circle cx="78" cy="30" r="14" fill="{bg}"/>'
              f'<circle cx="78" cy="30" r="20" fill="none" stroke="{al}" stroke-width="2.4"/>'
              f'<path d="M40,46 H58" stroke="{al}" stroke-width="3.4" stroke-linecap="round"/><path d="M62,46 l-8,-5 v10 z" fill="{al}"/>')
    elif kind == "m4":  # a glowing object and a big question mark
        o += (f'<rect width="{w}" height="{h}" fill="{night}"/><circle cx="62" cy="32" r="22" fill="{al}" opacity=".25"/>'
              f'<circle cx="62" cy="32" r="12" fill="{al}" opacity=".5"/><rect x="55" y="26" width="14" height="13" rx="2" fill="{ink}"/>'
              f'<text x="24" y="42" font-size="30" font-weight="700" fill="{al}" text-anchor="middle">?</text>')
    elif kind == "m5":  # a red circle round nothing much, and a banner
        o += (f'<rect width="{w}" height="{h}" fill="{day}"/><path d="M0,40 H104 V58 H0 Z" fill="{mix(day, ink, .3)}"/>'
              f'<rect x="58" y="24" width="12" height="16" rx="2" fill="{dark}"/><circle cx="64" cy="32" r="14" fill="none" stroke="{al}" stroke-width="2.6"/>'
              f'<g transform="rotate(6 28 16)"><rect x="6" y="8" width="44" height="17" rx="2" fill="{al}"/>'
              f'<text x="28" y="21.5" font-size="12" font-weight="700" fill="{t["on"]}" text-anchor="middle">WOW</text></g>')
    elif kind == "m6":  # a shocked face pointing at an object
        o += (f'<rect width="{w}" height="{h}" fill="{dusk}"/><circle cx="76" cy="30" r="13" fill="{bg}" stroke="{al}" stroke-width="2.2"/>'
              f'<circle cx="72" cy="27" r="2" fill="{ink}"/><circle cx="80" cy="27" r="2" fill="{ink}"/><ellipse cx="76" cy="35" rx="3.5" ry="4.5" fill="{ink}"/>'
              f'<rect x="18" y="22" width="20" height="18" rx="3" fill="{dark}"/><path d="M58,28 L44,30" stroke="{al}" stroke-width="3" stroke-linecap="round"/>'
              f'<path d="M41,30 l7,-4.5 v9 z" fill="{al}"/>')
    elif kind == "g1":  # someone talking at a desk
        f = mix(room, ink, .4)
        o += (f'<rect width="{w}" height="{h}" fill="{room}"/><rect x="66" y="10" width="26" height="20" rx="2" fill="{bg}" opacity=".7"/>'
              f'<circle cx="40" cy="24" r="8" fill="{f}"/><path d="M24,48 a16,15 0 0 1 32,0 z" fill="{f}"/>'
              f'<rect y="46" width="{w}" height="12" fill="{mix(room, ink, .25)}"/>')
    elif kind == "g2":  # hills and a sun
        o += (f'<rect width="{w}" height="{h}" fill="{day}"/><circle cx="76" cy="18" r="7" fill="#f3ead2"/>'
              f'<path d="M0,42 C24,28 44,30 62,40 S90,34 104,38 V58 H0 Z" fill="{mix(day, ink, .3)}"/>'
              f'<path d="M0,50 C30,42 70,46 104,44 V58 H0 Z" fill="{mix(day, ink, .45)}"/>')
    elif kind == "g3":  # a slide with a bar chart
        o += (f'<rect width="{w}" height="{h}" fill="{room}"/><rect x="18" y="8" width="68" height="42" rx="2" fill="{bg}"/>'
              + "".join(f'<rect x="{28 + i * 13}" y="{42 - hh}" width="8" height="{hh}" fill="{mix(bg, acc, .55)}"/>' for i, hh in enumerate([12, 20, 16, 26])))
    elif kind == "g4":  # hands holding a small object
        f = mix(day, ink, .4)
        o += (f'<rect width="{w}" height="{h}" fill="{day}"/>'
              f'<path d="M0,54 C20,34 36,38 46,40 H58 C68,38 84,34 104,54 V58 H0 Z" fill="{f}"/>'
              f'<rect x="45" y="28" width="14" height="12" rx="2" fill="{mix(day, ink, .7)}"/>')
    elif kind == "g5":  # a bowl on a table
        o += (f'<rect width="{w}" height="{h}" fill="{room}"/><rect y="38" width="{w}" height="20" fill="{mix(room, ink, .2)}"/>'
              f'<path d="M36,32 h32 a16,12 0 0 1 -32,0 z" fill="{mix(room, ink, .5)}"/>')
    else:               # g6: a street
        o += (f'<rect width="{w}" height="{h}" fill="{dusk}"/><rect x="10" y="16" width="20" height="30" fill="{mix(dusk, ink, .3)}"/>'
              f'<rect x="34" y="8" width="18" height="38" fill="{mix(dusk, ink, .4)}"/><rect x="72" y="20" width="22" height="26" fill="{mix(dusk, ink, .3)}"/>'
              f'<rect y="46" width="{w}" height="12" fill="{mix(dusk, ink, .5)}"/>')
    o += f'<rect x="{w - 20}" y="{h - 13}" width="16" height="9" rx="2" fill="{ink}" opacity=".75"/>'
    return o


def icwsm(t, sid):
    s = Fig(340, t)
    ink, gray, acc, al, soft, line = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"]
    TW, TH = 104, 58
    COLS = [8, 124, 240, 356]
    ROWS = [44, 124, 204]
    order = ["m1", "g1", "g2", "m2", "g3", "m3", "m4", "g4", "g5", "m5", "m6", "g6"]
    s.add(f'<defs><clipPath id="{sid}t"><rect width="{TW}" height="{TH}" rx="6"/></clipPath>'
          f'<linearGradient id="{sid}beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{acc}" stop-opacity="0"/>'
          f'<stop offset=".8" stop-color="{acc}" stop-opacity=".22"/><stop offset="1" stop-color="{acc}" stop-opacity=".55"/></linearGradient></defs>')

    # the two piles the feed is sorted into, shown once it is sorted
    s.add(f'<rect x="0" y="34" width="236" height="252" rx="12" fill="{t["atint"]}" opacity=".55"{an(("fade", 7.4, .9))}/>')
    s.add(f'<rect x="232" y="34" width="236" height="252" rx="12" fill="{t["tint"]}" opacity=".55"{an(("fade", 7.5, .9))}/>')
    s.add(f'<text x="8" y="22" font-size="16" font-weight="700" fill="{ink}" opacity="0" style="animation:held 7.2s linear .1s both">A feed of 12 videos</text>')
    s.text(8, 22, "Misleading", 16, 700, al, a=an(("rise", 7.3, .6)))
    s.text(240, 22, "Not misleading", 16, 700, acc, a=an(("rise", 7.4, .6)))
    s.css.append("@keyframes held{0%{opacity:0}5%{opacity:1}92%{opacity:1}100%{opacity:0}}")

    # beam timing: the LLM sweeps the feed left to right, and marks each column as it passes
    B0, BD, BX0, BX1 = 2.9, 3.0, -24, 476
    def hit(cx):
        return B0 + BD * (cx - BX0) / (BX1 - BX0)

    bad_slots = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)]
    good_slots = [(2, 0), (3, 0), (2, 1), (3, 1), (2, 2), (3, 2)]
    nb = ng = 0
    for i, kind in enumerate(order):
        c0, r0 = i % 4, i // 4
        bad = kind[0] == "m"
        if bad:
            c1, r1 = bad_slots[nb]; nb += 1
        else:
            c1, r1 = good_slots[ng]; ng += 1
        x0, y0, x1, y1 = COLS[c0], ROWS[r0], COLS[c1], ROWS[r1]
        dx, dy = x0 - x1, y0 - y1
        kf = f"mv{i}"
        s.css.append(f"@keyframes {kf}{{from{{transform:translate({dx}px,{dy}px)}}}}")
        th = hit(x0 + TW / 2)
        col = al if bad else acc
        mark = (f'<circle cx="0" cy="0" r="10" fill="{col}" stroke="{t["bg"]}" stroke-width="2"/>'
                + (f'<text x="0" y="5" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">!</text>' if bad else
                   f'<path d="M-4.5,0 l3,3.2 l6,-6.5" fill="none" stroke="{t["on"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'))
        delay = .2 + i * .07
        move = .9 + (c0 + r0) * .06
        s.add(f'<g transform="translate({x1},{y1})"><g style="animation:{kf} 1.1s {SOFT} {6.35 + (i % 4) * .05 + r0 * .04:.2f}s both">'
              f'<g{an(("pop", delay, .55))}>'
              f'<g clip-path="url(#{sid}t)">{thumb(t, kind)}</g>'
              f'<rect x="-1" y="-1" width="{TW + 2}" height="{TH + 2}" rx="7" fill="none" stroke="{soft}" stroke-width="1"/>'
              f'<path d="M0,{TH + 9} h{70 - (i * 17) % 30}" stroke="{line}" stroke-width="3.2" stroke-linecap="round"/>'
              f'<path d="M0,{TH + 17} h{40 + (i * 11) % 24}" stroke="{soft}" stroke-width="3.2" stroke-linecap="round"/></g>'
              f'<rect x="-1.5" y="-1.5" width="{TW + 3}" height="{TH + 3}" rx="7.5" fill="none" stroke="{col}" stroke-width="{3 if bad else 2}"'
              f'{an(("fade", th, .3))}/>'
              f'<g transform="translate({TW - 4},4)"><g{an(("pop", th + .05, .45))}>{mark}</g></g>'
              f'</g></g>')
        del move
    # the LLM: a beam of light with a label riding on top
    s.css.append(f"@keyframes beam{{0%{{opacity:0;transform:translateX(0)}}5%{{opacity:1}}95%{{opacity:1}}100%{{opacity:0;transform:translateX({BX1 - BX0}px)}}}}")
    s.add(f'<g opacity="0" style="animation:beam {BD}s linear {B0}s both">'
          f'<rect x="{BX0 - 46}" y="36" width="46" height="246" fill="url(#{sid}beam)"/>'
          f'<path d="M{BX0},36 V282" stroke="{acc}" stroke-width="2.5"/>'
          f'<rect x="{BX0 - 22}" y="26" width="44" height="21" rx="10.5" fill="{acc}"/>'
          f'<text x="{BX0}" y="41" font-size="13" font-weight="700" fill="{t["on"]}" text-anchor="middle">LLM</text></g>')
    s.text(8, 308, "An LLM reads each video and sorts the feed.", fill=gray, a=an(("fade", B0 + .1, .6)))
    s.text(8, 326, "The red ones promise more than the video shows.", fill=gray, a=an(("fade", hit(COLS[1] + TW / 2) + .3, .6)))

    s.divider(482, 0.8)

    # the side panel: the data, what the LLM reads, and how often it is right
    s.big(498, 50, "2,843", acc, 0.9)
    s.text(498, 72, "videos from 8 countries,", fill=gray, a=an(("fade", 1.1, .6)))
    s.text(498, 90, "half misleading and half not", fill=gray, a=an(("fade", 1.17, .6)))
    s.text(498, 124, "What the LLM reads", 14, 700, a=an(("fade", 1.9, .5)))
    for j, (k, label) in enumerate([("thumb", "Thumbnail"), ("subs", "Subtitles"), ("desc", "Description"), ("ex", "2 similar examples")]):
        y = 136 + j * 26
        t0 = 2.05 + j * .12
        if k == "ex":
            s.add(f'<g{an(("slide", t0, .5))}><rect x="498" y="{y + 1}" width="20" height="13" rx="2.5" fill="none" stroke="{line}" stroke-width="1.4"/>'
                  f'<rect x="503" y="{y + 6}" width="20" height="13" rx="2.5" fill="{t["bg"]}" stroke="{line}" stroke-width="1.4"/></g>')
        else:
            s.add(icon(k, 498 if k != "desc" else 500, y, line, an(("slide", t0, .5)), 1.4))
        s.text(532, y + 15, label, 14, a=an(("slide", t0 + .04, .5)))
        s.add(f'<circle cx="704" cy="{y + 10}" r="4" fill="{acc}"{an(("pop", B0 + .2 + j * .25, .4))}/>')
    s.big(498, 268, "93.8%", acc, 7.9)
    s.add(f'<rect x="610" y="254" width="96" height="8" rx="4" fill="{t["panel"]}" stroke="{soft}" stroke-width=".8"{an(("fade", 7.9, .4))}/>')
    s.add(f'<rect x="610" y="254" width="{96 * .938:.1f}" height="8" rx="4" fill="{acc}"{an(("grow", 8.1, 1.2, SOFT), origin="0 50%")}/>')
    s.text(498, 292, "accuracy for the best setup,", fill=gray, a=an(("fade", 8.3, .6)))
    s.text(498, 310, "testing 4 proprietary and", fill=gray, a=an(("fade", 8.37, .6)))
    s.text(498, 328, "2 open-weight LLMs", fill=gray, a=an(("fade", 8.44, .6)))
    return s


# ----------------------------------------------------------------------------
# [1] ICLR 2027 (accepted, main conference): More Agents, Same Exposure (safeMAS)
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
    s.text(248, 284, "A payload can travel through a", fill=gray, a=an(("fade", 6.0, .6)))
    s.text(248, 302, "record to the target.", fill=gray, a=an(("fade", 6.07, .6)))
    s.text(248, 320, "A tampered orchestrator message", fill=gray, a=an(("fade", 8.1, .6)))
    s.text(248, 338, "goes straight to it, and works best.", fill=gray, a=an(("fade", 8.17, .6)))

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
# [4] ACM IMC 2027 (under review): Making Room for the Answer (AI Overviews)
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
    # where each letter of "3d night light" ends, in px at 15 px (Arial and its metric twins)
    ends = [8.3, 16.7, 20.9, 29.2, 32.5, 40.9, 49.2, 53.4, 57.6, 60.9, 64.2, 72.6, 80.9, 85.1]
    QW = ends[-1] + 3
    steps = "".join(f"{i * 100 / len(ends):.2f}%{{transform:scaleX({1 - (2 + e) / QW:.4f})}}" for i, e in enumerate(ends))
    s.css.append(f"@keyframes type{{0%{{opacity:1;transform:scaleX(1)}}{steps}100%{{opacity:1;transform:scaleX(0)}}}}")
    s.add(f'<rect x="41" y="49" width="{QW}" height="24" fill="{t["bg"]}" opacity="0"'
          f' class="a" style="transform-origin:100% 50%;animation:type 1.1s step-end .55s both"/>')
    cx = 43 + ends[-1] + 2.5
    s.add(f'<path d="M{cx},54 V70" stroke="{acc}" stroke-width="1.6" opacity="0" style="animation:blink 1s step-end 1.65s 3"/>')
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
    PX, PW = 222, 135  # the two screens share the panel equally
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
    EX, EW = PX + PW + 14, PW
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
    s.text(536, 246, "carried an ad, and under", fill=gray, a=an(("fade", 10.67, .6)))
    s.text(536, 264, "1% of those ads reached", fill=gray, a=an(("fade", 10.74, .6)))
    s.text(536, 282, "the first screen", fill=gray, a=an(("fade", 10.81, .6)))
    s.text(536, 318, "40,268 pages released", fill=gray, a=an(("fade", 11.0, .6)))
    return s


FIGURES = {
    "www-overview": www,
    "icwsm-pipeline": icwsm,
    "safemas-overview": lambda t, sid: safemas(t),
    "aio-overview": aio,
}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public")
    for name, build in FIGURES.items():
        for theme, t in THEMES.items():
            build(t, f"{name[:3]}{theme[0]}").save(os.path.join(out, f"{name}-{theme}.svg"))
