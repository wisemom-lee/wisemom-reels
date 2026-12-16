"""True sketchnote (/sketchnote) of a book for @nurse_bookpage: a winding path of ideas with doodles,
highlighter titles, a sticky note and a speech bubble. Same content.json as make_page.py.
Usage: python3 make_sketchnote.py content.json out.png
"""
import sys, json, math, random
import numpy as np, cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
C = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
import os
FD = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fonts")
random.seed(C.get("seed", 1))

INK = (0x3B/255, 0x30/255, 0x2A/255)
PAL = [(0xF6, 0xC9, 0xB5), (0xCF, 0xE3, 0xC4), (0xF8, 0xE3, 0xA8), (0xC9, 0xDC, 0xEE), (0xE8, 0xCF, 0xE6), (0xF3, 0xD2, 0xA9)]
PAL = [tuple(v/255 for v in p) for p in PAL]

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
ctx = cairo.Context(surf)
ctx.set_source_rgb(0xFB/255, 0xF6/255, 0xEC/255); ctx.paint()
ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)

def jit(a=2.2): return random.uniform(-a, a)

def wobbly_path(pts, closed=False, amp=2.0):
    # pts: list of (x,y); draws a hand-drawn spline through jittered midpoints
    p = [(x + jit(amp), y + jit(amp)) for x, y in pts]
    ctx.move_to(*p[0])
    for i in range(1, len(p)):
        x0, y0 = p[i-1]; x1, y1 = p[i]
        mx, my = (x0 + x1) / 2 + jit(amp), (y0 + y1) / 2 + jit(amp)
        ctx.curve_to(x0 + (mx-x0)*0.6, y0 + (my-y0)*0.6, mx, my, x1, y1)
    if closed: ctx.close_path()

def seg(x0, y0, x1, y1, n=None):
    n = n or max(2, int(math.hypot(x1-x0, y1-y0) / 60) + 1)
    return [(x0 + (x1-x0)*t/n, y0 + (y1-y0)*t/n) for t in range(n+1)]

def rough_rect(x, y, w, h, fill=None, lw=3.2, r=18):
    pts = seg(x+r, y, x+w-r, y) + seg(x+w, y+r, x+w, y+h-r) + seg(x+w-r, y+h, x+r, y+h) + seg(x, y+h-r, x, y+r)
    if fill:
        ctx.save(); wobbly_path(pts, True, 1.5); ctx.set_source_rgb(*fill); ctx.fill(); ctx.restore()
    for k in range(2 if lw > 2 else 1):
        wobbly_path(pts, True, 1.8); ctx.set_source_rgb(*INK); ctx.set_line_width(lw if k == 0 else lw*0.45); ctx.stroke()

def rough_circle(cx, cy, r, fill=None, lw=3.0):
    pts = [(cx + r*math.cos(a), cy + r*math.sin(a)) for a in np.linspace(0, 2*math.pi, 14)[:-1]]
    if fill:
        ctx.save(); wobbly_path(pts, True, 1.2); ctx.set_source_rgb(*fill); ctx.fill(); ctx.restore()
    wobbly_path(pts, True, 1.4); ctx.set_source_rgb(*INK); ctx.set_line_width(lw); ctx.stroke()

def line(x0, y0, x1, y1, lw=3):
    wobbly_path(seg(x0, y0, x1, y1), False, 1.6); ctx.set_source_rgb(*INK); ctx.set_line_width(lw); ctx.stroke()

def arrow(x0, y0, x1, y1, lw=3):
    line(x0, y0, x1, y1, lw); a = math.atan2(y1-y0, x1-x0)
    for s in (-1, 1):
        line(x1, y1, x1 - 18*math.cos(a + s*0.5), y1 - 18*math.sin(a + s*0.5), lw)

# ---------- icons (simple doodles, 90px box centred at cx,cy) ----------
def ic_compass(cx, cy, col):
    rough_circle(cx, cy, 40, col); ctx.move_to(cx, cy-30); ctx.line_to(cx+10, cy); ctx.line_to(cx, cy+30); ctx.line_to(cx-10, cy); ctx.close_path()
    ctx.set_source_rgb(*INK); ctx.fill()
def ic_people(cx, cy, col):
    for dx in (-22, 22):
        rough_circle(cx+dx, cy-16, 15, col);
        wobbly_path([(cx+dx-24, cy+34), (cx+dx-20, cy+8), (cx+dx, cy+2), (cx+dx+20, cy+8), (cx+dx+24, cy+34)], False, 1); ctx.set_line_width(3); ctx.stroke()
def ic_split(cx, cy, col):
    rough_rect(cx-42, cy-30, 36, 60, col, 2.6, 8); rough_rect(cx+6, cy-30, 36, 60, PAL[3], 2.6, 8)
    ctx.set_dash([6, 6]); line(cx, cy-42, cx, cy+42, 2.4); ctx.set_dash([])
def ic_heart(cx, cy, col):
    s = 30; ctx.move_to(cx, cy+s); ctx.curve_to(cx-s*1.7, cy-s*0.2, cx-s*0.8, cy-s*1.4, cx, cy-s*0.4)
    ctx.curve_to(cx+s*0.8, cy-s*1.4, cx+s*1.7, cy-s*0.2, cx, cy+s); ctx.close_path()
    ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
    line(cx-34, cy+30, cx+34, cy-30, 3.4)
def ic_hands(cx, cy, col):
    rough_circle(cx, cy-6, 20, PAL[2], 2.6)
    wobbly_path([(cx-46, cy+10), (cx-30, cy+34), (cx, cy+40), (cx+30, cy+34), (cx+46, cy+10)], False, 1.2)
    ctx.set_source_rgb(*INK); ctx.set_line_width(3.2); ctx.stroke()
    for a in range(8):
        ang = a * math.pi / 4; line(cx + 28*math.cos(ang), cy-6 + 28*math.sin(ang), cx + 36*math.cos(ang), cy-6 + 36*math.sin(ang), 2.2)
def ic_dots(cx, cy, col):
    for i, dx in enumerate((-36, -12, 12, 36)):
        rough_circle(cx+dx, cy, 9 if i < 3 else 14, col if i == 3 else None, 2.6)
    arrow(cx-44, cy+30, cx+44, cy+30, 2.6)
def ic_book(cx, cy, col):
    wobbly_path([(cx, cy-26), (cx-44, cy-34), (cx-44, cy+30), (cx, cy+38), (cx+44, cy+30), (cx+44, cy-34)], True, 1)
    ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke(); line(cx, cy-26, cx, cy+38, 2.6)
def ic_bulb(cx, cy, col):
    rough_circle(cx, cy-10, 28, col); rough_rect(cx-14, cy+18, 28, 20, None, 2.6, 4)
    for a in (-2.4, -1.57, -0.7): line(cx + 40*math.cos(a), cy-10 + 40*math.sin(a), cx + 52*math.cos(a), cy-10 + 52*math.sin(a), 2.4)
ICONS = {"compass": ic_compass, "people": ic_people, "split": ic_split, "heart": ic_heart, "hands": ic_hands,
         "dots": ic_dots, "book": ic_book, "bulb": ic_bulb}


# ---------------- sketchnote layout ----------------
HL = [(0xFF, 0xE0, 0x8A), (0xBF, 0xE3, 0xB4), (0xFF, 0xC4, 0xB0), (0xB9, 0xD7, 0xF0), (0xE2, 0xC6, 0xEC), (0xFF, 0xD6, 0x9E)]
ROWS = [440, 654, 868, 1082, 1296, 1510]
nodes = [(200 if i % 2 == 0 else 880, y) for i, y in enumerate(ROWS)]

# title doodles: open book + sparkles
ic_book(130, 95, PAL[2])
for sx, sy, s in ((960, 120, 16), (1000, 175, 10), (70, 290, 10)):
    for a in range(4):
        ang = a * math.pi / 2; line(sx, sy, sx + s * math.cos(ang), sy + s * math.sin(ang), 2.6)

# winding dashed path through the nodes
ctx.set_dash([14, 12]); ctx.set_line_width(3.2); ctx.set_source_rgb(*INK)
for (x0, y0), (x1, y1) in zip(nodes, nodes[1:]):
    ctx.move_to(x0, y0 + 66); ctx.curve_to(x0, y0 + 160, x1, y1 - 160, x1, y1 - 66)
x6, y6 = nodes[-1]
ctx.move_to(x6, y6 + 66); ctx.curve_to(x6, y6 + 100, 540, 1560, 540, 1598)
ctx.stroke(); ctx.set_dash([])
arrow(540, 1580, 540, 1612, 3)

# node bubbles + doodles
for i, ((x, y), pt) in enumerate(zip(nodes, C["points"])):
    rough_circle(x, y, 64, (1, 1, 1), 3.4)
    ICONS.get(pt.get("icon"), ic_bulb)(x, y + 4, PAL[i % len(PAL)])
    nx = x + 46 if i % 2 == 0 else x - 46
    rough_circle(nx, y - 50, 22, PAL[(i + 1) % len(PAL)], 2.6)

# sticky note (memo) + speech bubble (quote)
SN = (34, 1636, 530, 252)
ctx.save(); ctx.translate(SN[0] + SN[2] / 2, SN[1] + SN[3] / 2); ctx.rotate(-0.035)
ctx.rectangle(-SN[2] / 2 + 8, -SN[3] / 2 + 10, SN[2], SN[3]); ctx.set_source_rgba(0, 0, 0, 0.10); ctx.fill()
ctx.rectangle(-SN[2] / 2, -SN[3] / 2, SN[2], SN[3]); ctx.set_source_rgb(1.0, 0.93, 0.62); ctx.fill()
ctx.rectangle(-60, -SN[3] / 2 - 16, 120, 34); ctx.set_source_rgba(0.85, 0.80, 0.70, 0.75); ctx.fill()  # tape
ctx.restore()
QB = (590, 1630, 456, 222)
rough_rect(QB[0], QB[1], QB[2], QB[3], (0xF8/255, 0xD5/255, 0xC6/255), 3.4, 60)
wobbly_path([(QB[0] + 120, QB[1] + QB[3] - 4), (QB[0] + 90, QB[1] + QB[3] + 22), (QB[0] + 175, QB[1] + QB[3] - 4)], False, 1)
ctx.set_source_rgb(0xF8/255, 0xD5/255, 0xC6/255); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3.2); ctx.stroke()

img = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)[..., :3][..., ::-1].copy()
rng = np.random.default_rng(3)
img = np.clip(img.astype(np.int16) + rng.normal(0, 2.5, (H, W, 1)).astype(np.int16), 0, 255).astype(np.uint8)
pil = Image.fromarray(img); d = ImageDraw.Draw(pil, "RGBA")
def F(size, bold=False): return ImageFont.truetype(f"{FD}/Gaegu-{'700' if bold else '400'}.ttf", size)
SANS = lambda s: ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc", s, index=1)
ink = (0x3B, 0x30, 0x2A); sub = (0x8A, 0x74, 0x62)

from fontTools.ttLib import TTFont as _TT
_CMAP = {w: set(_TT(f"{FD}/Gaegu-{w}.ttf")["cmap"].getBestCmap()) for w in ("400", "700")}
TRACK = 0.80
def _fonts(size, bold):
    return F(size, bold), ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc", int(size*0.8), index=1)
def _adv(ch, g, fb, cm):
    if ch == " ": return g.getlength(" ") * 1.0, None
    f = g if ord(ch) in cm else fb
    return f.getlength(ch) * (TRACK if f is g else 1), f
def tlen(text, size, bold=False):
    g, fb = _fonts(size, bold); cm = _CMAP["700" if bold else "400"]
    return sum(_adv(ch, g, fb, cm)[0] for ch in text)
def htext(xy, text, size, bold=False, fill=(0,0,0), anchor="lm"):
    g, fb = _fonts(size, bold); cm = _CMAP["700" if bold else "400"]
    x, y = xy
    if anchor[0] == "m": x -= tlen(text, size, bold) / 2
    for ch in text:
        a, f = _adv(ch, g, fb, cm)
        if f is not None: d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += a
def fit_size(text, size, maxw, bold=False):
    while size > 20 and tlen(text, size, bold) > maxw: size -= 2
    return size

def highlight(x, y, w, h, col):
    pts = [(x - 6, y - h/2 + 6), (x + w + 8, y - h/2 + 2), (x + w + 4, y + h/2 + 2), (x - 4, y + h/2 + 6)]
    d.polygon(pts, fill=col + (170,))

def wrap2(text, size, maxw, bold=False):
    if tlen(text, size, bold) <= maxw: return [text]
    words = text.split(" "); best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        m = max(tlen(a, size, bold), tlen(b, size, bold))
        if best is None or m < best[0]: best = (m, [a, b])
    return best[1]

htext((190, 92), "책 한 권을 스케치노트로", 46, True, sub)
ts = fit_size(C["title"], C.get("title_size", 108), 900, True)
tw = tlen(C["title"], ts, True)
highlight(W/2 - tw/2, 210, tw, ts * 0.55, HL[0])
htext((W/2, 192), C["title"], ts, True, ink, "mm")
htext((W/2, 290), C["author"], 46, True, sub, "mm")

for i, ((x, y), pt) in enumerate(zip(nodes, C["points"])):
    nx = x + 46 if i % 2 == 0 else x - 46
    htext((nx, y - 50), str(i + 1), 34, True, ink, "mm")
    tx = 285 if i % 2 == 0 else 60
    maxw = 730
    s = fit_size(pt["title"], 64, maxw, True); w = tlen(pt["title"], s, True)
    highlight(tx, y - 46, w, s * 0.62, HL[i % len(HL)])
    htext((tx, y - 50), pt["title"], s, True, ink, "lm")
    for j, b in enumerate(pt["body"]):
        htext((tx + 6, y + 18 + j * 54), b, fit_size(b, 52, maxw, True), True, ink, "lm")

# sticky note text (drawn on its own layer, rotated with the note)
note = Image.new("RGBA", (SN[2], SN[3]), (0, 0, 0, 0)); nd = ImageDraw.Draw(note)
_d = d; d = nd
htext((30, 44), "간호사의 메모", 48, True, ink, "lm")
for j, m in enumerate(C["memo"]):
    lines = wrap2(m, 36, SN[2] - 60)
    pass
mlines = []
for m in C["memo"]: mlines += wrap2(m, 40, SN[2] - 56, True)
ms = 38 if len(mlines) <= 3 else 35
for j, m in enumerate(mlines[:4]):
    htext((30, 98 + j * (ms + 8)), m, fit_size(m, ms, SN[2] - 50, True), True, ink, "lm")
d = _d
note = note.rotate(2.0, resample=Image.BICUBIC, expand=True)
pil.alpha_composite if False else None
pil.paste(note, (int(SN[0] + SN[2]/2 - note.width/2), int(SN[1] + SN[3]/2 - note.height/2)), note)
d = ImageDraw.Draw(pil, "RGBA")

htext((QB[0] + QB[2]/2, QB[1] + 42), "오늘의 한 문장", 40, True, sub, "mm")
ql = wrap2(C["quote"], 58, QB[2] - 60, True)
qs = min(fit_size(l, 58, QB[2] - 50, True) for l in ql)
for j, l in enumerate(ql):
    htext((QB[0] + QB[2]/2, QB[1] + 112 + j * (qs + 12) - (len(ql) - 1) * (qs + 12) / 2 + 12), l, qs, True, ink, "mm")
d.text((W - 36, 40), "간호사의 독서 · @nurse_bookpage", font=SANS(26), fill=sub, anchor="rm")
pil.save(OUT)
print("saved", OUT)
