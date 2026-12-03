"""Drawing helpers for the explainer cards: dark rounded panel, boxes, arrows, a database icon. Import it from your own script.

    import sys; sys.path.insert(0, '<skill>/scripts'); import gfxlib as g
    im, d = g.new(h=300); g.panel(d)
    g.box(d, 140, 110, 170, 62, 'Page A', g.BLU, g.F(28, 10)); g.arrow(d, 226, 110, 380, 110, g.MUT, 3)
    g.save(im, 'out/g1.png', h=300)
Canvas is 1000 px wide, h px tall (default 520, at most 560). Coordinates are in those pixels; everything is drawn at 2x and scaled down.
Fonts: g.F(size, index) with index 1 bold, 10 medium, 2 italic, 9 condensed black; g.MONO(size) for code.
"""
from PIL import Image, ImageDraw, ImageFont
import math
S = 2; W = 1000
FP = '/System/Library/Fonts/HelveticaNeue.ttc'
F = lambda sz, i=1: ImageFont.truetype(FP, int(sz * S), index=i)
MONO = lambda sz: ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', int(sz * S), index=1)
RED = (255, 107, 91); GRN = (61, 220, 151); BLU = (90, 169, 255); WHT = (245, 247, 250); MUT = (160, 170, 190); DIM = (85, 93, 112)
PAN = (14, 17, 26, 232); CHIP = (30, 36, 52, 255)
def new(h=520): im = Image.new('RGBA', (W * S, h * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def rr(d, x, y, w, h, r, fill=None, outline=None, wd=2): d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S, fill=fill, outline=outline, width=int(wd * S))
def txt(d, x, y, s, font, fill=WHT, anchor='mm'): d.text((x * S, y * S), s, font=font, fill=fill, anchor=anchor)
def panel(d, h=520): rr(d, 0, 0, W, h, 34, fill=PAN)
def arrow(d, x1, y1, x2, y2, col, wd=4):
    d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=col, width=int(wd * S)); a = math.atan2(y2 - y1, x2 - x1)
    for s in (-0.45, 0.45): d.line([x2 * S, y2 * S, (x2 - 16 * math.cos(a + s)) * S, (y2 - 16 * math.sin(a + s)) * S], fill=col, width=int(wd * S))
def box(d, cx, cy, w, h, label, col, font, fill=None, tc=WHT):
    rr(d, cx - w / 2, cy - h / 2, w, h, 16, fill=fill or (col[0] // 6, col[1] // 6, col[2] // 6, 255), outline=col, wd=3); txt(d, cx, cy, label, font, tc)
def dim_chip(d, cx, cy, w, h, label): rr(d, cx - w / 2, cy - h / 2, w, h, 16, fill=(22, 26, 38, 255), outline=DIM, wd=2); txt(d, cx, cy, label, F(24, 10), DIM)
def db(d, cx, cy, w, h, col):
    x0, y0 = cx - w / 2, cy - h / 2; eh = h * 0.28
    d.rectangle([x0 * S, (y0 + eh / 2) * S, (x0 + w) * S, (y0 + h - eh / 2) * S], fill=(col[0] // 5, col[1] // 5, col[2] // 5, 255))
    for x in (x0, x0 + w): d.line([x * S, (y0 + eh / 2) * S, x * S, (y0 + h - eh / 2) * S], fill=col, width=3 * S)
    d.arc([x0 * S, (y0 + h - eh) * S, (x0 + w) * S, (y0 + h) * S], 0, 180, fill=col, width=3 * S)
    d.ellipse([x0 * S, y0 * S, (x0 + w) * S, (y0 + eh) * S], fill=(col[0] // 3, col[1] // 3, col[2] // 3, 255), outline=col, width=3 * S)
def icon(d, cx, cy, ok):
    col = GRN if ok else RED; d.ellipse([(cx - 22) * S, (cy - 22) * S, (cx + 22) * S, (cy + 22) * S], outline=col, width=4 * S)
    if ok: d.line([(cx - 10) * S, cy * S, (cx - 2) * S, (cy + 9) * S, (cx + 12) * S, (cy - 9) * S], fill=col, width=5 * S, joint='curve')
    else:
        d.line([(cx - 9) * S, (cy - 9) * S, (cx + 9) * S, (cy + 9) * S], fill=col, width=5 * S); d.line([(cx + 9) * S, (cy - 9) * S, (cx - 9) * S, (cy + 9) * S], fill=col, width=5 * S)
def save(im, path, h=520): im.resize((W, h), Image.LANCZOS).save(path)
