import re, sys
sys.path.insert(0, '.')
from text2path import load, text_path
TEAL, BROWN = "#1B4F5F", "#8B5E3C"
sym = ''.join(re.findall(r'<path[^>]*/>', open('sym-traced.svg').read()))
# trim: the symbol's ink sits roughly in x 250..3000, y 80..1500 of the 3180x1590 trace
SX0, SY0, SW, SH = 240, 70, 2780, 1440
f = load('figtree.woff2', 700)
def words(width, x0, baseline):
    size = width / text_path(f, "BridgeDay", 1)[1]
    ps, w = text_path(f, "BridgeDay", size, x0, baseline)
    return ''.join(f'<path d="{p}" fill="{TEAL if i < 6 else BROWN}"/>' for i, p in enumerate(ps)), size
def svg(vb, body, w, h):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w}" height="{h}" role="img" aria-label="BridgeDay"><title>BridgeDay</title>{body}</svg>\n'
# Full: symbol over wordmark, gap of a quarter letter height
size0 = SW * 1.0 / text_path(f, "BridgeDay", 1)[1]
baseline = SY0 + SH + 0.22 * size0 + 0.72 * size0
wm, size = words(SW * 1.0, SX0, baseline)
H = baseline + 0.26 * size
open('bridgeday-logo.svg', 'w').write(svg(f"{SX0-80} {SY0-60} {SW+160:.0f} {H-SY0+120:.0f}", sym + wm, 600, round(600*(H-SY0+120)/(SW+160))))
open('bridgeday-symbol.svg', 'w').write(svg(f"{SX0-40} {SY0-40} {SW+80} {SH+80}", sym, 400, round(400*(SH+80)/(SW+80))))
# Horizontal: symbol left, words right, words cap height ~ 45% of symbol height
hw, hs = words(SW * 1.25, SX0 + SW + 160, SY0 + SH * 0.80)
open('bridgeday-logo-horizontal.svg', 'w').write(svg(f"{SX0-40} {SY0-40} {SW + 160 + SW*1.25 + 120:.0f} {SH+80}", sym + hw, None or 520, round(520*(SH+80)/(SW+160+SW*1.25+120))))
# App icon: 1024 square, off-white, symbol 72% wide
def icon(pad, name):
    inner = 1024 * (1 - 2 * pad); s = inner / SW; ty = (1024 - SH * s) / 2
    body = f'<rect width="1024" height="1024" fill="#F7F5F0"/><g transform="translate({1024*pad:.1f} {ty:.1f}) scale({s:.5f}) translate({-SX0} {-SY0})">{sym}</g>'
    open(name, 'w').write(svg("0 0 1024 1024", body, 1024, 1024))
icon(0.06, 'bridgeday-app-icon.svg'); icon(0.15, 'bridgeday-maskable.svg')
side = SW + 200
open('favicon.svg', 'w').write(svg(f"{SX0-100} {SY0 + SH/2 - side/2:.0f} {side} {side}", sym, 64, 64))
print('ok')
