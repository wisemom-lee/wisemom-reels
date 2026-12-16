"""Health-tip reel for @26year_nurse_life ("26년차 간호사 언니의 건강 노트").
Usage: python3 make_tip_reel.py tip.json out.mp4 [bgm.wav]
tip.json: {"bg":"(선택) 배경 이미지 경로", "bg_soften":0.15, "hook":["line","line"], "kind":"warning"|"compare"|"tips",
           "items":[{"title":"...", "body":["line","line"]}, ...],   # 3~6 items
           "outro":["line","line"], "note":"작은 안내문(선택)"}
"""
import sys, os, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
cfg = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
bgm = sys.argv[3] if len(sys.argv) > 3 else None
NB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"; NM = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
F = lambda s, b=True: ImageFont.truetype(NB if b else NM, s, index=1)
BG = (0xF3, 0xF8, 0xF6); INK = (0x22, 0x33, 0x33); MINT = (0x2E, 0x9C, 0x8A); SUB = (0x5E, 0x76, 0x72)
ACC = (0xE3, 0x5D, 0x5B) if cfg.get("kind") == "warning" else MINT
CARD = (0xFF, 0xFF, 0xFF)

def base():
    rng = np.random.default_rng(7)
    # soft vertical gradient: mint at the top -> warm cream at the bottom
    t = np.linspace(0, 1, H)[:, None, None]
    top = np.array([0xE3, 0xF4, 0xEF], np.float32); bot = np.array([0xFF, 0xF3, 0xEA], np.float32)
    g = (top * (1 - t) + bot * t) * np.ones((1, W, 1), np.float32)
    # big pastel blobs (blurred)
    blobs = np.zeros((H // 4, W // 4, 3), np.float32); wgt = np.zeros((H // 4, W // 4, 1), np.float32)
    for (cx, cy, r, col) in ((80, 380, 300, (0xBF, 0xE8, 0xDD)), (1020, 520, 260, (0xFF, 0xD9, 0xC7)),
                              (980, 1500, 320, (0xE4, 0xDA, 0xF5)), (60, 1650, 280, (0xFF, 0xE9, 0xB8))):
        m = np.zeros((H // 4, W // 4), np.float32); cv2.circle(m, (cx // 4, cy // 4), r // 4, 1.0, -1)
        m = cv2.GaussianBlur(m, (0, 0), 18)[..., None]
        blobs += m * np.array(col, np.float32); wgt += m
    a = np.clip(wgt, 0, 1) * 0.75
    blobs = blobs / np.maximum(wgt, 1e-3)
    a = cv2.resize(a, (W, H))[..., None]; blobs = cv2.resize(blobs, (W, H))
    g = g * (1 - a) + blobs * a
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    custom = cfg.get("bg")
    if custom:  # user's own background image: cover-fit to 1080x1920, slightly softened so text stays readable
        src = Image.open(custom if os.path.isabs(custom) else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), custom)).convert("RGB")
        sc = max(W / src.width, H / src.height)
        src = src.resize((int(src.width * sc + 1), int(src.height * sc + 1)), Image.LANCZOS)
        l, t = (src.width - W) // 2, (src.height - H) // 2
        im = src.crop((l, t, l + W, t + H))
        im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), cfg.get("bg_soften", 0.15))
    d = ImageDraw.Draw(im, "RGBA")
    # scattered tiny crosses, hearts-ish dots and sparkles
    for _ in range(0 if custom else 34):
        x, y = rng.integers(30, W - 30), rng.integers(300, H - 200)
        if 90 < x < W - 90 and 520 < y < 1300: continue
        k = rng.integers(0, 3); c = [(0x2E, 0x9C, 0x8A, 70), (0xF2, 0x8C, 0x7A, 80), (0xB0, 0x9C, 0xE0, 80)][k]
        s = int(rng.integers(8, 16))
        if k == 0:
            d.rectangle((x - s // 3, y - s, x + s // 3, y + s), fill=c); d.rectangle((x - s, y - s // 3, x + s, y + s // 3), fill=c)
        elif k == 1:
            d.ellipse((x - s, y - s, x + s, y + s), fill=c)
        else:
            d.line((x - s, y, x + s, y), fill=c, width=3); d.line((x, y - s, x, y + s), fill=c, width=3)
    # wavy ribbon near the bottom
    if custom: pts = None
    if not custom:
      pts = [(x, 1700 + 18 * np.sin(x / 70)) for x in range(0, W + 10, 10)]
      d.line(pts, fill=(0x2E, 0x9C, 0x8A, 90), width=6)
      pts2 = [(x, 1730 + 14 * np.sin(x / 55 + 1)) for x in range(0, W + 10, 10)]
      d.line(pts2, fill=(0xF2, 0x8C, 0x7A, 90), width=5)
    # top brand pill
    d.rounded_rectangle((60, 150, W - 60, 250), 50, fill=(255, 255, 255, 235), outline=(0xC9, 0xE4, 0xDC, 255), width=3)
    d.ellipse((90, 165, 160, 235), fill=MINT)
    d.rectangle((118, 180, 132, 220), fill=CARD); d.rectangle((105, 193, 145, 207), fill=CARD)
    d.text((180, 200), "26년차 간호사 언니의 건강 노트", font=F(40), fill=INK, anchor="lm")
    d.text((W / 2, H - 120), "@26year_nurse_life", font=F(34, False), fill=SUB, anchor="mm")
    if cfg.get("note"):
        d.text((W / 2, H - 70), cfg["note"], font=F(26, False), fill=SUB, anchor="mm")
    return np.array(im.convert("RGB"))[..., ::-1].copy()
BASE = base()

def fit(text, size, maxw, bold=True):
    while size > 28 and F(size, bold).getlength(text) > maxw: size -= 2
    return size

def layer(draw_fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im, "RGBA"))
    a = np.array(im); return a[..., :3][..., ::-1].astype(np.float32), a[..., 3:4].astype(np.float32) / 255

def text_block(lines, size, y_center, color, gap=1.3, bold=True, maxw=920):
    def fn(d):
        n = len(lines); top = y_center - (n - 1) * size * gap / 2
        for i, l in enumerate(lines):
            d.text((W / 2, top + i * size * gap), l, font=F(fit(l, size, maxw, bold), bold), fill=color, anchor="mm")
    return fn

def item_card(i, n, it):
    def fn(d):
        d.rounded_rectangle((82, 656, W - 58, 1276), 44, fill=(0x2E, 0x5C, 0x55, 40))
        d.rounded_rectangle((70, 640, W - 70, 1260), 44, fill=CARD, outline=(0xD5, 0xE7, 0xE2), width=4)
        d.rounded_rectangle((70, 640, W - 70, 700), 44, fill=ACC + (60,))
        d.ellipse((W / 2 - 70, 560, W / 2 + 70, 700), fill=ACC)
        d.text((W / 2, 630), str(i + 1), font=F(84), fill=CARD, anchor="mm")
        d.text((W - 110, 700), f"{i + 1}/{n}", font=F(32, False), fill=SUB, anchor="rm")
        t = it["title"]; ts = fit(t, 74, 860)
        tl = [t] if ts >= 60 or " " not in t else None
        if tl is None:
            ws = t.split(" "); k = (len(ws) + 1) // 2; tl = [" ".join(ws[:k]), " ".join(ws[k:])]
        ts = min(fit(l, 70, 860) for l in tl)
        y = 830 if len(tl) == 1 else 800
        for j, l in enumerate(tl):
            d.text((W / 2, y + j * (ts + 18)), l, font=F(ts), fill=INK, anchor="mm")
        by = y + len(tl) * (ts + 18) + 40
        d.line((W / 2 - 60, by - 10, W / 2 + 60, by - 10), fill=ACC, width=6)
        for j, b in enumerate(it.get("body", [])):
            d.text((W / 2, by + 50 + j * 66), b, font=F(fit(b, 50, 860, False), False), fill=SUB, anchor="mm")
    return fn

ease = lambda u: 1 - (1 - u) ** 3
scenes = []  # (duration, [(layer, start, rise)])
hk = cfg["hook"]
scenes.append((3.2, [(layer(text_block(hk, 92, 960, INK)), 0.05, 0)]))
n = len(cfg["items"])
for i, it in enumerate(cfg["items"]):
    dur = 3.6 + 0.25 * len(it.get("body", []))
    scenes.append((dur, [(layer(item_card(i, n, it)), 0.0, 40)]))
scenes.append((4.5, [(layer(text_block(cfg["outro"], 80, 900, ACC)), 0.1, 30),
                     (layer(text_block(["📌 저장해 두고 가족에게도 공유해 주세요".replace("📌 ", "")], 44, 1180, SUB, bold=False)), 1.2, 20)]))

vid = out + ".v.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
     "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
basef = BASE.astype(np.float32)
for dur, els in scenes:
    for f in range(int(dur * FPS)):
        t = f / FPS; fr = basef.copy()
        fade_out = min(1.0, max(0.0, (dur - t) / 0.35))
        for (col, a), s, rise in els:
            u = (t - s) / 0.45
            if u <= 0: continue
            u = ease(min(1, u)); dy = int(rise * (1 - u))
            al = a * (u * fade_out)
            if dy:
                col_s = np.roll(col, dy, axis=0); al = np.roll(al, dy, axis=0)
            else:
                col_s = col
            fr = fr * (1 - al) + col_s * al
        p.stdin.write(fr.astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
if bgm:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", bgm, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
else:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-c", "copy", "-movflags", "+faststart", out], check=True)
os.remove(vid)
print("reel", out, round(sum(s[0] for s in scenes), 1))
