"""Turn a finished one-page illustrated summary (any size, e.g. made in ChatGPT) into a 9:16 reel:
the whole page, then the title, then each panel in turn, then the whole page again.
Usage: python3 image_to_reel.py page.png out.mp4 bgm.wav panels.json
panels.json: {"title_box":[x0,y0,x1,y1], "panels":[[x0,y0,x1,y1],...], "top":"text", "bottom":"text"}
(boxes in source-image pixels)
Optional "outro": {title, author, memo, quote} adds a 6s 간호사의 메모 + 오늘의 한 문장 end card (see make_memo_card.py)."""
import sys, os, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
src_p, out, bgm, cfg_p = sys.argv[1:5]
cfg = json.load(open(cfg_p, encoding="utf-8"))
HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, "..", "..", "fonts")
S = 2; W, H = 1080, 1920; CW, CH = W * S, H * S
src = Image.open(src_p).convert("RGB"); sw, sh = src.size
# background colour sampled from the page border
arr = np.asarray(src); bgc = tuple(int(v) for v in np.median(np.concatenate([arr[:8].reshape(-1, 3), arr[-8:].reshape(-1, 3)]), axis=0))
canvas = Image.new("RGB", (CW, CH), bgc)
iw = CW - 40 * S; sc = iw / sw; ih = int(sh * sc)
ox, oy = (CW - iw) // 2, (CH - ih) // 2 + 20 * S
canvas.paste(src.resize((iw, ih), Image.LANCZOS), (ox, oy))
d = ImageDraw.Draw(canvas)
ink = (0x4A, 0x55, 0x3A); sub = (0x8A, 0x7A, 0x62)
F = lambda s, b=True: ImageFont.truetype(os.path.join(FD, f"Gaegu-{'700' if b else '400'}.ttf"), s * S)
if cfg.get("top"): d.text((CW / 2, oy / 2 - 10 * S), cfg["top"], font=F(56), fill=ink, anchor="mm")
if cfg.get("top2"): d.text((CW / 2, oy / 2 + 60 * S), cfg["top2"], font=F(38, False), fill=sub, anchor="mm")
by = oy + ih + (CH - oy - ih) / 2
if cfg.get("bottom"): d.text((CW / 2, by - 24 * S), cfg["bottom"], font=F(46), fill=ink, anchor="mm")
d.text((CW / 2, by + 44 * S), "@nurse_bookpage", font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc", 28 * S, index=1), fill=sub, anchor="mm")
big = cv2.cvtColor(np.asarray(canvas), cv2.COLOR_RGB2BGR)
def box2view(b, pad=0.06):
    x0, y0, x1, y1 = [ox + b[0] * sc, oy + b[1] * sc, ox + b[2] * sc, oy + b[3] * sc]
    w, h = (x1 - x0) * (1 + pad), (y1 - y0) * (1 + pad)
    z = min(CW / w, CH / h)
    return ((x0 + x1) / 2, (y0 + y1) / 2, z)
full = (CW / 2, CH / 2, 1.0)
keys = [(0.0, full), (2.4, full)]; t = 2.4
seq = ([cfg["title_box"]] if cfg.get("title_box") else []) + cfg["panels"]
for b in seq:
    v = box2view(b); keys += [(t + 0.8, v), (t + 2.7, v)]; t += 2.7
keys += [(t + 0.9, full), (t + (2.0 if cfg.get("outro") else 3.2), full)]
dur = keys[-1][0]
FADE, HOLD = 0.7, 6.0; card = None; main_dur = dur
if cfg.get("outro"):
    sys.path.insert(0, HERE)
    from make_memo_card import make_card
    card = cv2.cvtColor(np.asarray(make_card(cfg["outro"], bgc)), cv2.COLOR_RGB2BGR); dur += HOLD
ease = lambda u: u * u * (3 - 2 * u)
def cam(tt):
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if tt <= t1:
            u = ease((tt - t0) / (t1 - t0)) if t1 > t0 else 1
            # interpolate zoom in log space for smooth motion
            z = np.exp(np.log(a[2]) + (np.log(b[2]) - np.log(a[2])) * u)
            return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, z
    return keys[-1][1]
FPS = 30; vid = out + ".v.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
     "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
for i in range(int(dur * FPS)):
    a = 0 if card is None else min(max((i / FPS - main_dur) / FADE, 0), 1)
    if a >= 1: p.stdin.write(card.tobytes()); continue
    cx, cy, z = cam(i / FPS)
    hw, hh = CW / 2 / z, CH / 2 / z
    cx = min(max(cx, hw), CW - hw); cy = min(max(cy, hh), CH - hh)
    k = z / S
    M = np.float32([[k, 0, W / 2 - k * cx], [0, k, H / 2 - k * cy]])
    fr = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderValue=bgc[::-1])
    if a > 0: fr = cv2.addWeighted(card, a, fr, 1 - a, 0)
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", bgm, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
os.remove(vid); print("reel", out, round(dur, 1))
