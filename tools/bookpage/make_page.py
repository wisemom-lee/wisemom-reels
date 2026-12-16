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
def ic_sprout(cx, cy, col):
    line(cx - 40, cy + 34, cx + 40, cy + 34, 3); line(cx, cy + 34, cx, cy - 6, 3)
    for sgn in (-1, 1):
        wobbly_path([(cx, cy - 4), (cx + sgn*20, cy - 30), (cx + sgn*44, cy - 26), (cx + sgn*26, cy - 4), (cx, cy - 4)], True, 0.8)
        ctx.set_source_rgb(*PAL[1]); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
def ic_mountain(cx, cy, col):
    wobbly_path([(cx - 48, cy + 34), (cx - 10, cy - 26), (cx + 8, cy), (cx + 22, cy - 14), (cx + 48, cy + 34)], True, 1)
    ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
    line(cx - 10, cy - 26, cx - 10, cy - 50, 2.6); wobbly_path([(cx - 10, cy - 50), (cx + 14, cy - 44), (cx - 10, cy - 38)], True, 0.5)
    ctx.set_source_rgb(*PAL[0]); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(2.4); ctx.stroke()
def ic_clock(cx, cy, col):
    rough_circle(cx, cy, 40, col); line(cx, cy, cx, cy - 26, 3.2); line(cx, cy, cx + 18, cy + 8, 3.2)
def ic_moon(cx, cy, col):
    ctx.arc(cx, cy, 36, 0, 2 * math.pi); ctx.set_source_rgb(*PAL[2]); ctx.fill()
    ctx.arc(cx + 18, cy - 10, 30, 0, 2 * math.pi); ctx.set_source_rgb(0xFF/255, 0xFE/255, 0xFA/255); ctx.fill()
    ctx.arc_negative(cx, cy, 36, -0.35, -2.2) if False else None
    for sx, sy in ((cx + 30, cy + 22), (cx + 40, cy - 30)): line(sx - 6, sy, sx + 6, sy, 2.2); line(sx, sy - 6, sx, sy + 6, 2.2)
    rough_circle(cx, cy, 36, None, 2.6)
def ic_house(cx, cy, col):
    rough_rect(cx - 34, cy - 6, 68, 46, col, 3, 6)
    wobbly_path([(cx - 44, cy - 4), (cx, cy - 42), (cx + 44, cy - 4)], False, 0.8); ctx.set_source_rgb(*INK); ctx.set_line_width(3.2); ctx.stroke()
    rough_rect(cx - 10, cy + 12, 20, 28, PAL[0], 2.4, 3)
def ic_star(cx, cy, col):
    pts = []
    for k in range(10):
        r = 40 if k % 2 == 0 else 17; a = -math.pi/2 + k * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    wobbly_path(pts, True, 0.8); ctx.set_source_rgb(*PAL[2]); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
def ic_cup(cx, cy, col):
    rough_rect(cx - 30, cy - 14, 50, 50, col, 3, 10)
    ctx.arc(cx + 24, cy + 10, 12, -1.4, 1.4); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
    for dx in (-14, 2): wobbly_path([(cx + dx, cy - 22), (cx + dx + 6, cy - 34), (cx + dx, cy - 46)], False, 0.6); ctx.set_line_width(2.4); ctx.stroke()
def ic_steps(cx, cy, col):
    for k, (dx, dy) in enumerate(((-30, 26), (-6, 4), (18, -18), (40, -38))):
        rough_circle(cx + dx, cy + dy, 9, col if k == 3 else PAL[1], 2.4)
    arrow(cx - 44, cy + 44, cx + 46, cy - 6, 2.4)
def ic_ear(cx, cy, col):
    wobbly_path([(cx + 10, cy + 36), (cx - 20, cy + 30), (cx - 24, cy - 6), (cx - 10, cy - 34), (cx + 18, cy - 34), (cx + 28, cy - 10), (cx + 12, cy + 8), (cx + 10, cy + 36)], True, 0.8)
    ctx.set_source_rgb(*PAL[0]); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(3); ctx.stroke()
    for k in range(3): ctx.arc(cx + 30, cy - 8, 12 + k * 10, -0.7, 0.7); ctx.set_line_width(2.2); ctx.stroke()
ICONS = {"compass": ic_compass, "people": ic_people, "split": ic_split, "heart": ic_heart, "hands": ic_hands,
         "dots": ic_dots, "book": ic_book, "bulb": ic_bulb, "sprout": ic_sprout, "mountain": ic_mountain,
         "clock": ic_clock, "moon": ic_moon, "house": ic_house, "star": ic_star, "cup": ic_cup, "steps": ic_steps, "ear": ic_ear}
def draw_icon(name, cx, cy, col, scale=1.0):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(scale, scale)
    ICONS.get(name, ic_bulb)(0, 0, col); ctx.restore()

# ---------- layout (cairo shapes) ----------
rough_rect(45, 120, 990, 230, PAL[2], 3.6, 26)          # title banner
draw_icon("book", 120, 62, PAL[0], 0.8)                 # small book doodle
draw_icon("sprout", 960, 230, PAL[1], 0.9)              # sprout in the banner corner

cards = C["points"]  # 6 items: {title, body:[2 lines], icon}
cw, ch, gx, gy, x0, y0 = 475, 340, 40, 22, 45, 380
pos = []
for i, pt in enumerate(cards):
    r, c = divmod(i, 2)
    x, y = x0 + c * (cw + gx), y0 + r * (ch + gy)
    pos.append((x, y))
    rough_rect(x, y, cw, ch, (1, 1, 1), 3.0, 22)
    rough_circle(x + 40, y + 42, 26, PAL[i % len(PAL)], 2.8)
    soft = tuple(0.55 * v + 0.45 for v in PAL[(i + 3) % len(PAL)])
    rough_circle(x + cw - 90, y + 110, 72, soft, 2.4)   # soft disc behind the picture
    draw_icon(pt.get("icon"), x + cw - 90, y + 112, PAL[(i + 2) % len(PAL)], 1.2)
for r in range(2):
    arrow(x0 + cw + gx/2, y0 + r*(ch+gy) + ch - 24, x0 + cw + gx/2, y0 + (r+1)*(ch+gy) + 24, 2.6)

memo_y = y0 + 3 * (ch + gy) + 4
rough_rect(45, memo_y, 990, 190, PAL[3], 3.0, 22)
draw_icon("heart", 960, memo_y + 60, PAL[0], 0.7)
quote_y = memo_y + 210
rough_rect(80, quote_y, 920, 168, PAL[0], 3.2, 30)
draw_icon("star", 140, quote_y + 84, PAL[2], 0.75)
draw_icon("star", 940, quote_y + 84, PAL[2], 0.6)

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

htext((175, 64), "책 한 권을 한 장으로", 46, True, sub)
d.text((W - 40, 64), "@nurse_bookpage", font=SANS(28), fill=sub, anchor="rm")
htext((W/2, 212), C["title"], fit_size(C["title"], C.get("title_size", 108), 800, True), True, ink, "mm")
htext((W/2, 302), C["author"], 46, True, sub, "mm")
for i, ((x, y), pt) in enumerate(zip(pos, cards)):
    htext((x + 40, y + 44), str(i + 1), 40, True, ink, "mm")
    tl = pt["title"]
    ts = fit_size(tl, 54, cw - 250, True)
    if ts < 46 and " " in tl:  # long title: two lines beside the picture
        parts = tl.split(" "); k = len(parts) // 2 + (len(parts) % 2)
        for j, part in enumerate((" ".join(parts[:k]), " ".join(parts[k:]))):
            htext((x + 76, y + 44 + j * 56), part, fit_size(part, 52, cw - 250, True), True, ink, "lm")
    else:
        htext((x + 76, y + 44), tl, ts, True, ink, "lm")
    for j, b in enumerate(pt["body"]):
        htext((x + 28, y + 228 + j * 60), b, fit_size(b, 48, cw - 48, True), True, ink, "lm")
htext((85, memo_y + 46), "간호사의 메모", 48, True, ink, "lm")
for j, m in enumerate(C["memo"]):
    htext((85, memo_y + 106 + j * 52), m, fit_size(m, 42, 900, True), True, ink, "lm")
htext((W/2, quote_y + 44), "오늘의 한 문장", 40, True, sub, "mm")
htext((W/2, quote_y + 108), C["quote"], fit_size(C["quote"], 60, 700, True), True, ink, "mm")
pil.save(OUT)
print("saved", OUT)
