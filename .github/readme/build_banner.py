"""Builds the README banner (banner-light.svg and banner-dark.svg).

Run from anywhere, after `npm install`: python3 .github/readme/build_banner.py
Needs fonttools and brotli. The logo is read from index.html and the letters are drawn as
outlines from the site's own font, because an image on GitHub cannot load web fonts.
"""
import os
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
FONT = os.path.join(ROOT, "node_modules/@fontsource-variable/lora/files/lora-latin-wght-normal.woff2")

# The same palette as src/style.css
THEMES = {
    "light": dict(ink="#15171c", muted="#5f6672", rule="#dde0e6", accent="#1d3f8f", alert="#e0412f", cyan="#13a8bb"),
    "dark": dict(ink="#e9ebef", muted="#a0a7b3", rule="#2b2f38", accent="#8eaaf2", alert="#ff6b5a", cyan="#3fd6e6"),
}
W, H = 880, 210


def kerning(font):
    """Pair kerning from the font's GPOS table, as a lookup function."""
    gpos, tables = font["GPOS"].table, []
    wanted = {i for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex}
    for i in sorted(wanted):
        for sub in gpos.LookupList.Lookup[i].SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if sub.LookupType == 2:
                tables.append(sub)

    def kern(a, b):
        for sub in tables:
            if a not in sub.Coverage.glyphs:
                continue
            if sub.Format == 1:
                for rec in sub.PairSet[sub.Coverage.glyphs.index(a)].PairValueRecord:
                    if rec.SecondGlyph == b:
                        return getattr(rec.Value1, "XAdvance", 0) or 0
            else:
                rec = sub.Class1Record[sub.ClassDef1.classDefs.get(a, 0)].Class2Record[sub.ClassDef2.classDefs.get(b, 0)]
                return getattr(rec.Value1, "XAdvance", 0) or 0
        return 0

    return kern


def outline(text, size, weight, spacing=0.0):
    """The text as one SVG path starting at x = 0 on the baseline, and its width."""
    font = instantiateVariableFont(TTFont(FONT), {"wght": weight})
    glyphs, cmap, kern = font.getGlyphSet(), font.getBestCmap(), kerning(font)
    k, x, prev = size / font["head"].unitsPerEm, 0.0, None
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for ch in text:
        name = cmap[ord(ch)]
        if prev:
            x += kern(prev, name) * k + spacing * size
        glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, 0)))
        x += glyphs[name].width * k
        prev = name
    return pen.getCommands(), x


def logo():
    with open(os.path.join(ROOT, "index.html")) as f:
        inner = re.search(r'<svg class="logo-mark"[^>]*>(.*?)</svg>', f.read(), re.S).group(1)
    return re.sub(r'<rect class="scan"[^>]*/>', "", inner)


# One glitch every 7 seconds, in the first tenth of the loop; still the rest of the time.
CSS = """
.g-a{fill:%(accent)s}.g-r{fill:%(alert)s;opacity:.85}.g-c{fill:%(cyan)s;opacity:.85}
.g-ln{fill:none;stroke:%(accent)s;stroke-width:.75}
.n{fill:%(ink)s}.nr{fill:%(alert)s;opacity:0}.nc{fill:%(cyan)s;opacity:0}.s{fill:%(muted)s}
@media (prefers-reduced-motion:no-preference){
.row,.n,.nr,.nc{animation:7s steps(1,end) 1.2s infinite}
.row-0,.row-3{animation-name:ta}.row-1,.row-4{animation-name:tb}.row-2,.row-5{animation-name:tc}
.n1{animation-name:na}.n2{animation-name:nb}.n3{animation-name:nc}
.nr{animation-name:sr}.nc{animation-name:sc}}
@keyframes ta{0%%{transform:translate(5px)}2%%{transform:translate(-3px)}4%%{transform:none}6%%{transform:translate(-6px)}8%%,100%%{transform:none}}
@keyframes tb{0%%{transform:translate(-4px)}3%%{transform:translate(7px)}5%%{transform:none}7%%{transform:translate(3px)}9%%,100%%{transform:none}}
@keyframes tc{0%%{transform:none}1%%{transform:translate(8px)}3%%{transform:translate(-4px)}6%%,100%%{transform:none}}
@keyframes na{0%%{transform:translate(-7px)}2%%{transform:translate(4px)}4%%{transform:none}7%%{transform:translate(9px)}8%%,100%%{transform:none}}
@keyframes nb{0%%{transform:translate(10px)}2%%{transform:translate(-5px)}5%%,100%%{transform:none}}
@keyframes nc{0%%{transform:none}1%%{transform:translate(-9px)}4%%{transform:translate(6px)}6%%,100%%{transform:none}}
@keyframes sr{0%%{opacity:.85;transform:translate(-6px)}3%%{opacity:.85;transform:translate(-3px,1px)}6%%{opacity:.85;transform:translate(-8px)}9%%,100%%{opacity:0;transform:none}}
@keyframes sc{0%%{opacity:.85;transform:translate(6px)}3%%{opacity:.85;transform:translate(3px,-1px)}6%%{opacity:.85;transform:translate(8px)}9%%,100%%{opacity:0;transform:none}}
"""


def build(theme):
    name, name_w = outline("Muneeb Pervez", 68, 480, -0.025)
    sub, sub_w = outline("Security, privacy, and measurements", 23, 400)
    mark, gap = 104, 40
    left = (W - (mark + gap + max(name_w, sub_w))) / 2
    tx, ty = left + mark + gap, 108
    # The name is cut into three bands that shift separately when it glitches.
    bands = [(ty - 62, 30), (ty - 32, 16), (ty - 16, 40)]
    clips = "".join(f'<clipPath id="b{i}"><rect x="0" y="{y}" width="{W}" height="{h}"/></clipPath>'
                    for i, (y, h) in enumerate(bands, 1))
    path = '<use href="#name"/>'
    cut = "".join(f'<g class="n n{i}"><g clip-path="url(#b{i})">{path}</g></g>' for i in (1, 2, 3))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"'
        f' aria-label="Muneeb Pervez. Security, privacy, and measurements.">'
        f'<style>{CSS % THEMES[theme]}</style><defs>{clips}<path id="name" transform="translate({tx:.1f},{ty})" d="{name}"/></defs>'
        f'<g transform="translate({left:.1f},50) scale({mark / 64})">{logo()}</g>'
        f'<g class="nr">{path}</g><g class="nc">{path}</g>{cut}'
        f'<path class="s" transform="translate({tx + 2:.1f},{ty + 42})" d="{sub}"/></svg>\n'
    )


for theme in THEMES:
    with open(os.path.join(HERE, f"banner-{theme}.svg"), "w") as f:
        f.write(build(theme))
    print(f"wrote banner-{theme}.svg")
