"""Builds the animated paper figures for the Publications section.

  python3 figures/build_figures.py

Each paper gets one short animation that tells its story in three acts, left to right.
Every figure is written twice to public/, as NAME-light.svg and NAME-dark.svg, each
with a transparent background so it sits on the page in either theme. The page swaps the
two with the dark-mode toggle (see .figure in src/style.css).

  www-overview      Web Conference: apps ask for too much, Urdu audio makes it clear, people turn cautious
  icwsm-pipeline    ICWSM: a thumbnail's promise, what the video holds, sorting at scale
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
# [1] The Web Conference 2026: (Mis-)Informed Consent
# ----------------------------------------------------------------------------
def www(t, sid):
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

    # Act 2: one worker, a policy they cannot read, and the same policy as Urdu audio ---------
    s.heading(250, 22, "Make it clear in Urdu", 4.2)
    s.add(f'<defs><clipPath id="{sid}bub"><rect x="332" y="46" width="144" height="94" rx="12"/></clipPath>'
          f'<linearGradient id="{sid}sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{acc}" stop-opacity="0"/>'
          f'<stop offset=".75" stop-color="{acc}" stop-opacity=".28"/><stop offset="1" stop-color="{acc}" stop-opacity=".7"/></linearGradient>'
          f'<radialGradient id="{sid}glow"><stop offset="0" stop-color="{acc}" stop-opacity=".3"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></radialGradient></defs>')
    # the worker, holding the phone
    HX, HY = 284, 148
    s.add(f'<g{an(("rise", 4.4, .8))}><circle cx="{HX}" cy="{HY}" r="17" fill="{t["adfill"]}"/>'
          f'<path d="M{HX - 31},222 v-12 a31,27 0 0 1 62,0 v12 z" fill="{t["adfill"]}"/>'
          f'<rect x="{HX + 13}" y="172" width="19" height="32" rx="4" fill="{t["bg"]}" stroke="{line}" stroke-width="1.8"/>'
          f'<rect x="{HX + 16.5}" y="177" width="12" height="20" rx="1.5" fill="{t["tint"]}"/>'
          f'<circle cx="{HX + 14}" cy="199" r="5.5" fill="{t["adfill"]}"/></g>')
    # the speech bubble from the phone: first the policy in dense English
    s.add(f'<g{an(("pop", 4.65, .6))}><path d="M344,140 L{HX + 26},170 L366,140 Z" fill="{t["bg"]}" stroke="{line}" stroke-width="1.6" stroke-linejoin="round"/>'
          f'<rect x="332" y="46" width="144" height="94" rx="12" fill="{t["bg"]}" stroke="{line}" stroke-width="1.6"/>'
          f'<path d="M346,139.2 h18" stroke="{t["bg"]}" stroke-width="2.6"/></g>')
    s.css.append("@keyframes held{0%{opacity:0}12%{opacity:1}86%{opacity:1}100%{opacity:0}}")
    s.add(f'<g opacity="0" style="animation:held 1.9s linear 4.8s both">'
          f'<text x="346" y="68" font-size="14" font-weight="700" fill="{gray}">Privacy policy</text>'
          + "".join(f'<path d="M346,{82 + i * 7.5} h{116 - (i * 29) % 41}" stroke="{soft}" stroke-width="2.4" stroke-linecap="round"/>'
                    for i in range(7)) + '</g>')
    # confusion above the head
    s.add(f'<g opacity="0" style="animation:held 2.6s linear 5.0s both"><g{an(("pop", 5.0, .5))}>'
          f'<circle cx="{HX - 22}" cy="{HY - 34}" r="12" fill="{t["panel"]}" stroke="{soft}" stroke-width="1.4"/>'
          f'<text x="{HX - 22}" y="{HY - 28.5}" font-size="16" font-weight="700" fill="{gray}" text-anchor="middle">?</text></g></g>')
    # the LLM passes over the bubble and rewrites it
    s.css.append("@keyframes sweep{0%{opacity:0;transform:translateX(0)}10%{opacity:1}85%{opacity:1}100%{opacity:0;transform:translateX(170px)}}")
    s.add(f'<g clip-path="url(#{sid}bub)"><rect x="290" y="46" width="44" height="94" fill="url(#{sid}sweep)" opacity="0"'
          f' style="animation:sweep .95s {SOFT} 6.05s both"/></g>')
    s.add(f'<g transform="translate(476,46)"><g{an(("pop", 5.85, .55), ("twinkle", 7.2, 3.2, "ease-in-out", "infinite"))}>'
          f'<path d="{STAR}" transform="scale(1.25)" fill="{acc}"/></g></g>')
    s.add(f'<g{an(("fade", 5.9, .5))}><rect x="420" y="20" width="44" height="21" rx="10.5" fill="{t["tint"]}" stroke="{acc}" stroke-width="1.4"/>'
          f'<text x="442" y="35" font-size="13" font-weight="700" fill="{acc}" text-anchor="middle">LLM</text></g>')
    # ... into Urdu audio that keeps playing
    s.text(346, 68, "Urdu audio", 14, 700, acc, a=an(("fade", 6.55, .5)))
    s.add(f'<g{an(("pop", 6.55, .5))}><circle cx="357" cy="103" r="12" fill="{acc}"/>'
          f'<path d="M353.5,96.5 l9.5,6.5 l-9.5,6.5 z" fill="{t["on"]}"/></g>')
    s.css.append("@keyframes wave{0%,100%{transform:scaleY(.3)}50%{transform:scaleY(1)}}")
    for i, hgt in enumerate([12, 22, 32, 18, 28, 36, 20, 30, 14, 26, 34, 16, 24, 10]):
        s.add(f'<rect x="{377 + i * 6.6:.1f}" y="{103 - hgt / 2}" width="3.6" height="{hgt}" rx="1.8" fill="{acc}"'
              f' class="a" style="animation:growy .45s {EASE} {6.6 + i * .035:.2f}s both,'
              f'wave {0.8 + (i % 4) * .17:.2f}s ease-in-out {7.25 + i * .06:.2f}s infinite"/>')
    s.css.append("@keyframes arc{0%{opacity:0;transform:translateX(-4px)}30%{opacity:1}100%{opacity:0;transform:translateX(4px)}}")
    for j in range(3):
        r = 6 + j * 4.5
        s.add(f'<path d="M{HX + 35},{188 - r} a{r},{r} 0 0 1 0,{2 * r}" fill="none" stroke="{acc}" stroke-width="2" stroke-linecap="round"'
              f' opacity="0" class="a" style="transform-origin:{HX + 35}px 188px;animation:arc 1.8s ease-out {7.0 + j * .3:.2f}s infinite"/>')
    # risk visuals: each permission gets a picture and a warning
    for i, k in enumerate(["contacts", "pin", "camera", "sms"]):
        x = 336 + i * 36
        t0 = 7.15 + i * .12
        s.add(f'<g{an(("pop", t0, .5))}><rect x="{x}" y="152" width="28" height="28" rx="6" fill="{t["bg"]}" stroke="{line}" stroke-width="1.5"/></g>')
        s.add(icon(k, x + 6.5, 158.5, line, an(("fade", t0 + .1, .4)), 1.4))
        s.add(f'<circle cx="{x + 27}" cy="153" r="5" fill="{al}" stroke="{t["bg"]}" stroke-width="1.5"{an(("pop", t0 + .2, .4))}/>')
    s.text(405, 202, "Risk visuals", 14, 700, anchor="middle", a=an(("fade", 7.6, .5)))
    # the penny drops
    s.add(f'<g{an(("pop", 7.75, .55))}><circle cx="{HX - 22}" cy="{HY - 34}" r="12" fill="{t["atint"]}" stroke="{al}" stroke-width="1.6"/>'
          f'<text x="{HX - 22}" y="{HY - 28.5}" font-size="16" font-weight="700" fill="{al}" text-anchor="middle">!</text></g>')
    s.big(250, 254, "85%", acc, 5.3)
    s.text(250, 276, "of 34 factory workers in Lahore", fill=gray, a=an(("fade", 5.45, .6)))
    s.text(250, 294, "did not understand basic", fill=gray, a=an(("fade", 5.52, .6)))
    s.text(250, 312, "app permissions", fill=gray, a=an(("fade", 5.59, .6)))

    s.divider(490, 7.6)

    # Act 3: the same people, now cautious. First with audio, then with visuals too ----------
    s.heading(504, 22, "People turn cautious", 7.9)
    s.text(504, 54, f'<tspan font-weight="700" fill="{ink}">Before:</tspan> 88% of men and', raw=True, fill=gray, a=an(("fade", 8.1, .6)))
    s.text(504, 72, "73% of women felt confident", fill=gray, a=an(("fade", 8.15, .6)))
    s.text(504, 90, "installing the finance app", fill=gray, a=an(("fade", 8.2, .6)))
    # two steps, lit in turn
    for j, (x, w, label, on) in enumerate([(504, 98, "Urdu audio", 8.7), (626, 86, "+ visuals", 10.5)]):
        cx = x + w / 2
        s.add(f'<g{an(("rise", 8.45 + j * .08, .5))}><rect x="{x}" y="108" width="{w}" height="26" rx="13" fill="none" stroke="{soft}" stroke-width="1.4"/>'
              f'<text x="{cx}" y="126" font-size="14" font-weight="700" fill="{gray}" text-anchor="middle">{label}</text></g>')
        s.add(f'<g{an(("pop", on, .5))}><rect x="{x}" y="108" width="{w}" height="26" rx="13" fill="{acc}"/>'
              f'<text x="{cx}" y="126" font-size="14" font-weight="700" fill="{t["on"]}" text-anchor="middle">{label}</text></g>')
    s.path("M604,121 H624", 10.25, .3, acc, 2)
    R = 34
    for j, (cx, who, v1, v2) in enumerate([(554, "Men", 86, 94), (664, "Women", 42, 92)]):
        cy = 194
        s.add(f'<circle cx="{cx}" cy="{cy}" r="58" fill="url(#{sid}glow)"{an(("fade", 11.3 + j * .1, 1.0))}/>')
        s.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t["panel"]}" stroke-width="11"{an(("fade", 8.6 + j * .1, .5))}/>'
              f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{soft}" stroke-width="1" opacity=".6"{an(("fade", 8.6 + j * .1, .5))}/>')
        kf = f"rg{j}"
        s.css.append(f"@keyframes {kf}{{0%{{stroke-dasharray:0 100;opacity:0}}1%{{opacity:1}}"
                     f"30%,72%{{stroke-dasharray:{v1} 100}}100%{{stroke-dasharray:{v2} 100}}}}")
        s.add(f'<g transform="rotate(-90 {cx} {cy})"><circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{acc}" stroke-width="11"'
              f' stroke-linecap="round" pathLength="100" stroke-dasharray="{v2} 100" style="animation:{kf} 3.4s {SOFT} {8.8 + j * .08:.2f}s both"/></g>')
        s.add(f'<text x="{cx}" y="{cy + 7}" font-size="21" font-weight="700" fill="{gray}" text-anchor="middle" opacity="0"'
              f' style="animation:held 2.2s linear 9.2s both">{v1}%</text>')
        s.add(f'<g{an(("pop", 11.3 + j * .1, .55))}><text x="{cx}" y="{cy + 7}" font-size="21" font-weight="700" fill="{ink}" text-anchor="middle">{v2}%</text></g>')
        s.text(cx, 252, who, 14, 700, anchor="middle", a=an(("fade", 8.8 + j * .1, .5)))
    s.text(609, 286, "were cautious about", fill=gray, anchor="middle", a=an(("fade", 11.6, .6)))
    s.text(609, 304, "installing the app", fill=gray, anchor="middle", a=an(("fade", 11.65, .6)))
    return s


# ----------------------------------------------------------------------------
# [2] AAAI ICWSM 2027: Separating Clicks from Baits
# ----------------------------------------------------------------------------
def scene(t, kind, w, h):
    """An ordinary video frame, drawn in a w x h box at the origin."""
    acc, ink = t["accent"], t["ink"]
    sky = {"a": mix(t["bg"], acc, .18), "b": mix(t["bg"], t["gray"], .2), "c": mix(t["bg"], acc, .3)}[kind[1]]
    fig = mix(sky, ink, .42)
    out = f'<rect width="{w}" height="{h}" fill="{sky}"/>'
    if kind[0] == "talk":      # someone talking to the camera at a desk
        out += (f'<circle cx="{w * .42:.1f}" cy="{h * .36:.1f}" r="{h * .14:.1f}" fill="{fig}"/>'
                f'<path d="M{w * .22:.1f},{h * .82:.1f} a{w * .2:.1f},{h * .3:.1f} 0 0 1 {w * .4:.1f},0 z" fill="{fig}"/>'
                f'<rect x="0" y="{h * .78:.1f}" width="{w}" height="{h * .22:.1f}" fill="{mix(sky, ink, .25)}"/>')
    elif kind[0] == "room":    # a plain room with a window
        out += (f'<rect x="{w * .58:.1f}" y="{h * .16:.1f}" width="{w * .26:.1f}" height="{h * .34:.1f}" fill="{t["bg"]}" opacity=".7"/>'
                f'<rect x="{w * .12:.1f}" y="{h * .52:.1f}" width="{w * .36:.1f}" height="{h * .26:.1f}" rx="2" fill="{fig}"/>'
                f'<rect x="0" y="{h * .78:.1f}" width="{w}" height="{h * .22:.1f}" fill="{mix(sky, ink, .25)}"/>')
    else:                      # hands holding a small object
        out += (f'<path d="M0,{h * .9:.1f} C{w * .2:.1f},{h * .55:.1f} {w * .35:.1f},{h * .62:.1f} {w * .45:.1f},{h * .66:.1f} '
                f'L{w * .55:.1f},{h * .66:.1f} C{w * .65:.1f},{h * .62:.1f} {w * .8:.1f},{h * .55:.1f} {w},{h * .9:.1f} V{h} H0 Z" fill="{fig}"/>'
                f'<rect x="{w * .43:.1f}" y="{h * .5:.1f}" width="{w * .14:.1f}" height="{h * .14:.1f}" rx="1.5" fill="{mix(sky, ink, .7)}"/>')
    return out


def icwsm(t, sid):
    s = Fig(340, t)
    ink, gray, acc, al, soft, line = t["ink"], t["gray"], t["accent"], t["alert"], t["soft"], t["line"]
    s.add(f'<defs>'
          f'<linearGradient id="{sid}night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mix(t["bg"], acc, .62)}"/>'
          f'<stop offset="1" stop-color="{mix(t["bg"], acc, .2)}"/></linearGradient>'
          f'<radialGradient id="{sid}hot"><stop offset="0" stop-color="{al}" stop-opacity=".75"/><stop offset=".45" stop-color="{al}" stop-opacity=".28"/>'
          f'<stop offset="1" stop-color="{al}" stop-opacity="0"/></radialGradient>'
          f'<radialGradient id="{sid}cool"><stop offset="0" stop-color="{acc}" stop-opacity=".35"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></radialGradient>'
          f'<clipPath id="{sid}tn"><rect x="8" y="42" width="218" height="123" rx="8"/></clipPath>'
          f'<clipPath id="{sid}strip"><rect x="254" y="44" width="222" height="58"/></clipPath>'
          f'</defs>')

    # Act 1: the promise. One thumbnail builds up its bait ---------------------------------
    s.heading(8, 22, "The promise", 0.1)
    TX, TY = 8, 42
    s.add(f'<g{an(("rise", .3, .8))}><g clip-path="url(#{sid}tn)">'
          f'<rect x="{TX}" y="{TY}" width="218" height="123" fill="url(#{sid}night)"/>'
          f'<path d="M{TX},{TY + 100} C{TX + 50},{TY + 84} {TX + 100},{TY + 92} {TX + 140},{TY + 98} S{TX + 200},{TY + 86} {TX + 218},{TY + 92} V{TY + 123} H{TX} Z" '
          f'fill="{mix(acc, ink, .45)}"/></g></g>')
    bx, by = TX + 70, TY + 72          # the mystery object
    s.add(f'<g clip-path="url(#{sid}tn)"><circle cx="{bx}" cy="{by}" r="48" fill="url(#{sid}hot)"'
          f'{an(("fade", .8, .9), ("breathe", 3.0, 2.4, "ease-in-out", "infinite"))}/></g>')
    s.add(f'<g{an(("pop", .95, .6))}><rect x="{bx - 17}" y="{by - 15}" width="34" height="30" rx="4" fill="{ink}"/>'
          f'<text x="{bx}" y="{by + 7.5}" font-size="21" font-weight="700" fill="{t["bg"]}" text-anchor="middle">?</text></g>')
    s.add(f'<g transform="rotate(-100 {bx} {by})"><circle cx="{bx}" cy="{by}" r="30" fill="none" stroke="{al}" stroke-width="3.5" '
          f'pathLength="1" stroke-dasharray="1"{an(("draw", 1.45, .6, SOFT))}/></g>')
    s.arrow([(TX + 176, TY + 44), (TX + 140, TY + 56), (TX + 106, TY + 66)], 1.85, .45, al, 3.5)
    s.css.append("@keyframes slam{0%{opacity:0;transform:scale(1.9)}55%{opacity:1;transform:scale(.94)}100%{opacity:1;transform:scale(1)}}")
    s.add(f'<g transform="rotate(-6 {TX + 160} {TY + 20})"><g class="a" style="animation:slam .55s {EASE} 2.3s both">'
          f'<rect x="{TX + 112}" y="{TY + 8}" width="96" height="25" rx="3" fill="{al}"/>'
          f'<text x="{TX + 160}" y="{TY + 26}" font-size="15" font-weight="700" fill="{t["on"]}" text-anchor="middle">SHOCKING!</text></g></g>')
    fx, fy = TX + 178, TY + 86
    s.add(f'<g{an(("pop", 2.7, .55))}><circle cx="{fx}" cy="{fy}" r="17" fill="{t["bg"]}" stroke="{al}" stroke-width="2.4"/>'
          f'<circle cx="{fx - 6}" cy="{fy - 4}" r="2.2" fill="{ink}"/><circle cx="{fx + 6}" cy="{fy - 4}" r="2.2" fill="{ink}"/>'
          f'<ellipse cx="{fx}" cy="{fy + 6}" rx="4" ry="5.5" fill="{ink}"/></g>')
    s.add(f'<g{an(("fade", 2.9, .5))}><rect x="{TX + 6}" y="{TY + 99}" width="20" height="16" rx="3" fill="{ink}" opacity=".8"/>'
          f'<path d="M{TX + 13},{TY + 103} l7,4 l-7,4 z" fill="{t["bg"]}"/></g>')
    # below the thumbnail, the video's title and channel
    s.add(f'<g{an(("rise", 3.0, .6))}><circle cx="{TX + 11}" cy="{TY + 143}" r="10" fill="{soft}"/>'
          f'<rect x="{TX + 28}" y="{TY + 135}" width="170" height="7" rx="3.5" fill="{line}"/>'
          f'<rect x="{TX + 28}" y="{TY + 148}" width="104" height="7" rx="3.5" fill="{soft}"/></g>')
    # the verdict comes back here at the end: the promise is stamped
    s.add(f'<rect x="{TX}" y="{TY}" width="218" height="123" rx="8" fill="{t["bg"]}" opacity=".42"{an(("fade", 8.3, .6))}/>')
    s.add(f'<g transform="rotate(-8 {TX + 109} {TY + 62})"><g class="a" style="animation:slam .6s {EASE} 8.25s both">'
          f'<rect x="{TX + 43}" y="{TY + 46}" width="132" height="32" rx="5" fill="{t["bg"]}" stroke="{al}" stroke-width="3"/>'
          f'<text x="{TX + 109}" y="{TY + 68}" font-size="17" font-weight="700" fill="{al}" text-anchor="middle" letter-spacing="1.5">MISLEADING</text></g></g>')
    s.ring(f'<rect x="{TX}" y="{TY}" width="218" height="123" rx="8" fill="none" stroke="{al}" stroke-width="3"/>', 8.5)
    s.add(f'<rect x="{TX - 1.5}" y="{TY - 1.5}" width="221" height="126" rx="9" fill="none" stroke="{al}" stroke-width="3"{an(("fade", 8.4, .5))}/>')
    s.text(8, 232, "2,843 videos", 15, 700, a=an(("fade", 3.3, .6)))
    s.text(8, 252, "from 8 countries, half", fill=gray, a=an(("fade", 3.37, .6)))
    s.text(8, 270, "misleading and half not", fill=gray, a=an(("fade", 3.44, .6)))

    s.divider(240, 3.4)

    # Act 2: what the video holds, read by the LLM -------------------------------------------
    s.heading(254, 22, "What the video holds", 3.7)
    # a film strip of ordinary frames that keeps rolling
    s.add(f'<g{an(("rise", 3.95, .7))}><rect x="254" y="44" width="222" height="58" rx="4" fill="{mix(t["bg"], ink, .82)}"/></g>')
    frames = [("talk", "a"), ("room", "b"), ("hands", "c"), ("talk", "b"), ("room", "a"), ("hands", "b"), ("talk", "a"), ("room", "b")]
    FW, FH, FG = 64, 38, 8
    strip = "".join(f'<g transform="translate({258 + i * (FW + FG)},54)">{scene(t, f, FW, FH)}</g>' for i, f in enumerate(frames))
    holes = "".join(f'<rect x="{258 + i * 12}" y="47" width="6" height="4" rx="1" fill="{t["bg"]}" opacity=".55"/>'
                    f'<rect x="{258 + i * 12}" y="95" width="6" height="4" rx="1" fill="{t["bg"]}" opacity=".55"/>' for i in range(40))
    s.css.append(f"@keyframes roll{{from{{transform:translateX(0)}}to{{transform:translateX(-{3 * (FW + FG)}px)}}}}")
    s.add(f'<g clip-path="url(#{sid}strip)"><g{an(("fade", 4.1, .6))}>'
          f'<g style="animation:roll 6s linear 4.1s infinite">{strip}{holes}</g></g></g>')
    rows = [("subs", "Subtitles", 120), ("desc", "Description", 154), ("ex", "2 similar examples", 188)]
    for j, (k, label, y) in enumerate(rows):
        t0 = 4.5 + j * .22
        if k == "ex":
            s.add(f'<g{an(("slide", t0, .5))}><rect x="254" y="{y + 1}" width="22" height="14" rx="2.5" fill="{t["bg"]}" stroke="{acc}" stroke-width="1.4"/>'
                  f'<rect x="259" y="{y + 6}" width="22" height="14" rx="2.5" fill="{t["bg"]}" stroke="{acc}" stroke-width="1.4"/></g>')
        else:
            s.add(icon(k, 254 if k == "subs" else 256, y, line, an(("slide", t0, .5)), 1.5))
        s.text(290, y + 15, label, 14, 700, a=an(("slide", t0 + .05, .5)))
    for j, (y, w) in enumerate([(124, 52), (131, 34), (158, 44), (165, 28)]):
        s.add(f'<path d="M{410},{y + 4} h{w}" stroke="{soft}" stroke-width="3" stroke-linecap="round"'
              f'{an(("grow", 4.7 + j * .1, .5), origin="0 50%")}/>')
    # the LLM, as a lens, carries the question from the thumbnail into the video
    lens = (f"M{bx},{by} C{bx + 90},{by - 70} 240,74 292,73 L440,73 "
            f"C470,73 470,128 440,128 L320,128 C300,128 300,162 320,162 L440,162 C462,162 462,196 440,196 L322,196")
    s.css.append("@keyframes lens{0%{opacity:0}6%{opacity:1}94%{opacity:1}100%{opacity:0}}")
    s.add(f'<g opacity="0" style="animation:lens 3.1s linear 5.1s both">'
          f'<circle r="34" fill="url(#{sid}cool)"/>'
          f'<circle r="20" fill="{t["bg"]}" fill-opacity=".35" stroke="{acc}" stroke-width="3"/>'
          f'<path d="M14,14 l10,10" stroke="{acc}" stroke-width="5" stroke-linecap="round"/>'
          f'<path d="M-11,-6 a12,12 0 0 1 8,-8" fill="none" stroke="{t["bg"]}" stroke-width="2.2" stroke-linecap="round" opacity=".9"/>'
          f'<text y="5" font-size="14" font-weight="700" fill="{acc}" text-anchor="middle">LLM</text>'
          f'<animateMotion path="{lens}" begin="5.1s" dur="3.1s" fill="freeze" keyPoints="0;.2;1" keyTimes="0;.22;1" '
          f'calcMode="spline" keySplines=".45 0 .25 1;.45 0 .4 1"/></g>')
    for j, (_, _, y) in enumerate(rows):
        s.add(f'<circle cx="{466}" cy="{y + 9}" r="7" fill="{acc}"{an(("pop", 6.45 + j * .42, .4))}/>'
              f'<path d="M462.5,{y + 9} l2.5,2.7 l4.6,-5" fill="none" stroke="{t["on"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
              f'{an(("fade", 6.55 + j * .42, .3))}/>')
    s.add(f'<g{an(("pop", 7.85, .55))}><rect x="254" y="224" width="210" height="32" rx="16" fill="{t["atint"]}" stroke="{al}" stroke-width="2"/>'
          f'<text x="359" y="245" font-size="14" font-weight="700" fill="{al}" text-anchor="middle">The thumbnail oversells it</text></g>')
    s.text(254, 288, "The LLM checks the promise", fill=gray, a=an(("fade", 5.3, .6)))
    s.text(254, 306, "against what the video holds", fill=gray, a=an(("fade", 5.37, .6)))

    s.divider(490, 8.0)

    # Act 3: the same check at scale, and how often it is right ------------------------------
    s.heading(504, 22, "At scale", 8.3)
    SX, SY = 560, 104
    s.path(f"M504,{SY} H{SX - 22}", 8.5, .4, soft, 2)
    up = f"M504,{SY} H{SX} C{SX + 30},{SY} {SX + 28},62 {SX + 62},62 H700"
    dn = f"M504,{SY} H{SX} C{SX + 30},{SY} {SX + 28},146 {SX + 62},146 H700"
    s.path(f"M{SX + 22},{SY - 6} C{SX + 32},{SY - 14} {SX + 30},62 {SX + 62},62 H700", 8.65, .5, mix(t["bg"], al, .5), 2)
    s.path(f"M{SX + 22},{SY + 6} C{SX + 32},{SY + 14} {SX + 30},146 {SX + 62},146 H700", 8.7, .5, mix(t["bg"], acc, .5), 2)
    # a steady stream of thumbnails, each sorted as it passes the LLM
    period, travel = 4.2, 2.4
    f = travel / period
    for i in range(6):
        bad = i in (0, 2, 3)
        path = up if bad else dn
        start = 9.0 + i * .7
        kf = f"st{i}"
        hit = f * 100 * .42
        s.css.append(f"@keyframes {kf}{{0%{{opacity:0}}{f * 8:.2f}%{{opacity:1}}{f * 88:.2f}%{{opacity:1}}{f * 100:.2f}%,100%{{opacity:0}}}}")
        s.css.append(f"@keyframes {kf}b{{0%,{hit:.2f}%{{opacity:0}}{hit + 2:.2f}%,100%{{opacity:1}}}}")
        col = al if bad else acc
        s.add(f'<g opacity="0" style="animation:{kf} {period}s linear {start:.2f}s infinite">'
              f'<g transform="translate(-16,-9)"><rect width="32" height="18" rx="3" fill="{mix(t["bg"], acc, .3 if i % 2 else .18)}"/>'
              f'<path d="M0,13 C8,9 16,11 22,12 S30,10 32,11 V15 Q32,18 29,18 H3 Q0,18 0,15 Z" fill="{mix(acc, ink, .4)}"/>'
              + (f'<rect x="5" y="4" width="8" height="7" rx="1" fill="{ink}"/>' if bad else '')
              + f'<rect x="-1.5" y="-1.5" width="35" height="21" rx="4" fill="none" stroke="{col}" stroke-width="2.4" opacity="0"'
              f' style="animation:{kf}b {period}s linear {start:.2f}s infinite"/></g>'
              f'<animateMotion path="{path}" begin="{start:.2f}s" dur="{period}s" repeatCount="indefinite" '
              f'keyPoints="0;1;1" keyTimes="0;{f:.4f};1" calcMode="spline" keySplines=".35 0 .45 1;0 0 1 1"/></g>')
    s.add(f'<circle cx="{SX}" cy="{SY}" r="40" fill="url(#{sid}cool)"{an(("fade", 8.8, .6), ("breathe", 9.6, 2.1, "ease-in-out", "infinite"))}/>')
    s.add(f'<g{an(("pop", 8.6, .55))}><circle cx="{SX}" cy="{SY}" r="22" fill="{t["tint"]}" stroke="{acc}" stroke-width="2.5"/>'
          f'<text x="{SX}" y="{SY + 5}" font-size="14" font-weight="700" fill="{acc}" text-anchor="middle">LLM</text></g>')
    s.text(SX + 40, 50, "Misleading", 14, 700, al, a=an(("fade", 8.9, .5)))
    s.text(SX + 40, 174, "Not misleading", 14, 700, acc, a=an(("fade", 8.95, .5)))
    s.text(504, 214, "Tested on 4 proprietary and", fill=gray, a=an(("fade", 9.2, .6)))
    s.text(504, 232, "2 open-weight LLMs", fill=gray, a=an(("fade", 9.27, .6)))
    # the payoff: accuracy, as a dial that fills
    GX, GY = 534, 288
    s.add(f'<circle cx="{GX}" cy="{GY}" r="40" fill="url(#{sid}cool)"{an(("fade", 10.4, .8))}/>')
    s.add(f'<circle cx="{GX}" cy="{GY}" r="27" fill="none" stroke="{t["panel"]}" stroke-width="8"{an(("fade", 9.6, .5))}/>')
    s.add(f'<g transform="rotate(-90 {GX} {GY})"><circle cx="{GX}" cy="{GY}" r="27" fill="none" stroke="{acc}" stroke-width="8" stroke-linecap="round" '
          f'pathLength="100" stroke-dasharray="93.8 100"'
          f' style="animation:dial 1.6s {SOFT} 9.8s both"/></g>')
    s.css.append("@keyframes dial{0%{stroke-dasharray:0 100;opacity:0}1%{opacity:1}}")
    s.add(f'<path d="M{GX - 9},{GY} l6,6.5 l12,-13" fill="none" stroke="{acc}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"'
          f' pathLength="1" stroke-dasharray="1"{an(("draw", 11.2, .45, SOFT))}/>')
    s.big(574, 292, "93.8%", acc, 11.0)
    s.text(574, 314, "accuracy for the best", fill=gray, a=an(("fade", 11.2, .6)))
    s.text(574, 332, "configuration", fill=gray, a=an(("fade", 11.27, .6)))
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
