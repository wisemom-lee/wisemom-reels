"""One-page sketchnote book summary for @nurse_bookpage.
Usage: python3 make_page.py content.json out.png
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

# ---------- layout (cairo shapes) ----------
# paper noise later; title banner
rough_rect(70, 150, 940, 250, PAL[2], 3.6, 26)
# sprout + stethoscope-ish doodle at top-left
rough_circle(150, 110, 34, PAL[1], 3)
line(150, 76, 150, 50, 3); line(150, 58, 132, 46, 3); line(150, 58, 168, 46, 3)

cards = C["points"]  # 6 items: {title, body:[2 lines], icon}
cw, ch, gx, gy, x0, y0 = 450, 300, 40, 30, 70, 460
pos = []
for i, pt in enumerate(cards):
    r, c = divmod(i, 2)
    x, y = x0 + c * (cw + gx), y0 + r * (ch + gy)
    pos.append((x, y))
    rough_rect(x, y, cw, ch, (1, 1, 1), 3.0, 20)
    rough_circle(x + 42, y + 44, 26, PAL[i % len(PAL)], 2.8)
    ICONS.get(pt.get("icon"), ic_bulb)(x + cw - 70, y + 72, PAL[(i + 2) % len(PAL)])
# flow arrows between rows
for r in range(2):
    arrow(x0 + cw + gx/2, y0 + r*(ch+gy) + ch - 20, x0 + cw + gx/2, y0 + (r+1)*(ch+gy) + 20, 2.6)

memo_y = y0 + 3 * (ch + gy) + 6
rough_rect(70, memo_y, 940, 170, PAL[3], 3.0, 20)
quote_y = memo_y + 200
rough_rect(110, quote_y, 860, 150, PAL[0], 3.2, 30)

img = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4)[..., :3][..., ::-1].copy()  # BGRX -> RGB
rng = np.random.default_rng(3)
img = np.clip(img.astype(np.int16) + rng.normal(0, 2.5, (H, W, 1)).astype(np.int16), 0, 255).astype(np.uint8)
pil = Image.fromarray(img); d = ImageDraw.Draw(pil)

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

htext((205, 108), "책 한 권을 한 장으로", 48, True, sub)
htext((W/2, 240), C["title"], fit_size(C["title"], C.get("title_size", 104), 860, True), True, ink, "mm")
htext((W/2, 335), C["author"], 46, False, sub, "mm")
for i, ((x, y), pt) in enumerate(zip(pos, cards)):
    htext((x + 42, y + 46), str(i + 1), 42, True, ink, "mm")
    htext((x + 82, y + 46), pt["title"], fit_size(pt["title"], 50, cw - 215, True), True, ink, "lm")
    for j, b in enumerate(pt["body"]):
        htext((x + 34, y + 168 + j * 58), b, fit_size(b, 44, cw - 60), False, ink, "lm")
htext((110, memo_y + 44), "간호사의 메모", 46, True, ink, "lm")
for j, m in enumerate(C["memo"]):
    htext((110, memo_y + 98 + j * 46), m, fit_size(m, 40, 860), False, ink, "lm")
htext((W/2, quote_y + 46), "오늘의 한 문장", 40, True, sub, "mm")
htext((W/2, quote_y + 102), C["quote"], fit_size(C["quote"], 58, 800, True), True, ink, "mm")
d.text((W/2, H - 50), "간호사의 독서 · @nurse_bookpage", font=SANS(30), fill=sub, anchor="mm")
pil.save(OUT)
print("saved", OUT)
