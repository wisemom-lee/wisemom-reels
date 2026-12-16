"""Newsletter-style reel for @26year_nurse_life (matches the account's earlier posts):
masthead (NO.x · NEWSLETTER · date) / question headline / ✕ 오해 · ○ 진실 / easy explanation / checklist / outro.
Usage: python3 make_newsletter_reel.py news.json out.mp4 [bgm.wav]
news.json: {"no":3, "date":"2026.12", "headline":["line","line"], "myth":"...", "truth":"...",
            "explain":["line",...(max 4)], "checklist_title":"...", "checklist":["...",...(max 5)],
            "outro":["line","line"], "illustration":"(선택) 그림 파일", "photo":"(선택) 내 사진", "photo_focus":[0.5,0.35], "character":"(선택) 배경 없는 캐릭터 png", "bubble":"말풍선 문구", "warning":false}
"""
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
cfg = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
bgm = sys.argv[3] if len(sys.argv) > 3 else None
NB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"; NM = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
SB = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"; SR = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
def F(s, kind="b"): return ImageFont.truetype({"b": NB, "m": NM, "sb": SB, "sr": SR}[kind], s, index=1)
INK = (0x1E, 0x1E, 0x1E); GREY = (0x77, 0x77, 0x77); RED = (0xD9, 0x3A, 0x3A); RULE = (0x22, 0x22, 0x22)
PAPER = (0xFD, 0xFD, 0xFB)

def fit(text, size, maxw, kind="b"):
    while size > 26 and F(size, kind).getlength(text) > maxw: size -= 2
    return size

def mk(draw_fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(im))
    a = np.asarray(im).astype(np.float32); return a[..., :3][..., ::-1], a[..., 3:4] / 255

# ---- static page: paper + masthead + footer ----
page = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(page)
rng = np.random.default_rng(1)
noise = (rng.normal(0, 1.6, (H, W, 1))).astype(np.float32)
d.line((90, 300, W - 90, 300), fill=RULE, width=7)
d.text((96, 345), f"NO.{cfg.get('no', 1)}", font=F(36, "sr"), fill=INK, anchor="lm")
d.text((W / 2, 345), "NEWSLETTER", font=F(40, "sb"), fill=INK, anchor="mm")
d.text((W - 96, 345), cfg.get("date", ""), font=F(36, "sr"), fill=INK, anchor="rm")
d.line((90, 390, W - 90, 390), fill=(0x88, 0x88, 0x88), width=3)
d.line((90, 1760, W - 90, 1760), fill=(0xBB, 0xBB, 0xBB), width=2)
bx = 96
if cfg.get("photo"):  # round byline photo, like a newspaper columnist
    pth = cfg["photo"]; pth = pth if os.path.isabs(pth) else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), pth)
    ph0 = Image.open(pth).convert("RGBA"); ph = Image.new("RGB", ph0.size, (0xE6, 0xF4, 0xF0)); ph.paste(ph0, (0, 0), ph0); fx, fy = cfg.get("photo_focus", [0.5, 0.35])
    side = min(ph.width, ph.height); cx, cy = int(ph.width * fx), int(ph.height * fy)
    l = min(max(cx - side // 2, 0), ph.width - side); t = min(max(cy - side // 2, 0), ph.height - side)
    ph = ph.crop((l, t, l + side, t + side)).resize((96, 96), Image.LANCZOS)
    m = Image.new("L", (96, 96), 0); ImageDraw.Draw(m).ellipse((0, 0, 95, 95), fill=255)
    d.ellipse((90, 1776, 198, 1884), fill=(0xFF, 0xFF, 0xFF), outline=(0x2E, 0x9C, 0x8A), width=4)
    page.paste(ph, (96, 1782), m); bx = 220
import datetime
_years = datetime.date.today().year - int(cfg.get("start_year", 2001)) + 1   # 2026 -> 26년차, 2027 -> 27년차 (자동)
d.text((bx, 1830), cfg.get("byline", f"{_years}년차 간호사 언니"), font=F(34, "b"), fill=INK, anchor="lm")
d.text((W - 96, 1830), "@26year_nurse_life", font=F(32, "m"), fill=GREY, anchor="rm")
base = np.clip(np.asarray(page).astype(np.float32)[..., ::-1] + noise, 0, 255)

# ---- layers ----
hl = cfg["headline"]
def headline(dd):
    hs = min(fit(l, 76, 880) for l in hl)
    top = 500 - (len(hl) - 1) * (hs + 16) / 2
    for i, l in enumerate(hl):
        dd.text((W / 2, top + i * (hs + 16)), l, font=F(hs), fill=INK, anchor="mm")
    dd.line((90, 640, W - 90, 640), fill=(0xBB, 0xBB, 0xBB), width=3)
L_head = mk(headline)

def mark_line(y, kind, text):
    def fn(dd):
        x = 110
        if kind == "x":
            dd.line((x, y - 26, x + 52, y + 26), fill=RED, width=11); dd.line((x, y + 26, x + 52, y - 26), fill=RED, width=11)
            label = "오해: "
        else:
            dd.ellipse((x - 2, y - 28, x + 54, y + 28), outline=RED, width=10); label = "진실: "
        s = fit(label + text, 52, 820, "m")
        dd.text((x + 80, y), label, font=F(s, "b"), fill=INK, anchor="lm")
        dd.text((x + 80 + F(s, "b").getlength(label), y), text, font=F(s, "m"), fill=INK, anchor="lm")
    return mk(fn)
L_myth = mark_line(760, "x", cfg["myth"]); L_truth = mark_line(880, "o", cfg["truth"])

def explain(dd):
    ex = cfg.get("explain", [])
    es = min([fit(l, 56, 860, "m") for l in ex] or [56])
    for i, l in enumerate(ex):
        dd.text((W / 2, 1010 + i * (es + 22)), l, font=F(es, "m"), fill=(0x33, 0x33, 0x33), anchor="mm")
L_exp = mk(explain)

ill = None
if cfg.get("illustration"):
    pth = cfg["illustration"]; pth = pth if os.path.isabs(pth) else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), pth)
    im = Image.open(pth).convert("RGB"); bw, bh = 900, 380
    sc = max(bw / im.width, bh / im.height); im = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS)
    l, t = (im.width - bw) // 2, (im.height - bh) // 2; im = im.crop((l, t, l + bw, t + bh))
    def ill_fn(dd):
        pass
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0)); canvas.paste(im, (90, 1360))
    ImageDraw.Draw(canvas).line((90, 1742, W - 90, 1742), fill=(0x88, 0x88, 0x88, 255), width=3)
    a = np.asarray(canvas).astype(np.float32); ill = (a[..., :3][..., ::-1], a[..., 3:4] / 255)

L_char = None
if cfg.get("character"):
    pth = cfg["character"]; pth = pth if os.path.isabs(pth) else os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), pth)
    ch_ = Image.open(pth).convert("RGBA"); hh = 500; ch_ = ch_.resize((int(ch_.width * hh / ch_.height), hh), Image.LANCZOS)
    cv_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cv_.paste(ch_, (W - 90 - ch_.width, 1752 - hh), ch_)
    # little speech bubble
    bd = ImageDraw.Draw(cv_); bt = cfg.get("bubble", "간호사 언니가 알려줄게요!")
    bw_ = F(34, "b").getlength(bt) + 60; bx1 = W - 90 - ch_.width - 20; bx0 = bx1 - bw_; by0 = 1752 - hh + 40
    bd.rounded_rectangle((bx0, by0, bx1, by0 + 80), 40, fill=(255, 255, 255, 255), outline=(0x2E, 0x9C, 0x8A, 255), width=4)
    bd.polygon([(bx1 - 6, by0 + 30), (bx1 + 26, by0 + 52), (bx1 - 6, by0 + 58)], fill=(255, 255, 255, 255))
    bd.text(((bx0 + bx1) / 2, by0 + 40), bt, font=F(34, "b"), fill=(0x2E, 0x9C, 0x8A), anchor="mm")
    a_ = np.asarray(cv_).astype(np.float32); L_char = (a_[..., :3][..., ::-1], a_[..., 3:4] / 255)
ck = cfg.get("checklist", [])
def ck_title(dd):
    t = cfg.get("checklist_title", "이럴 땐 꼭 확인하세요")
    dd.rounded_rectangle((90, 1000, W - 90, 1730), 30, fill=(0xFF, 0xF4, 0xF2) if cfg.get("warning") else (0xF3, 0xF7, 0xF6),
                         outline=(0xE6, 0xC9, 0xC4) if cfg.get("warning") else (0xCF, 0xE0, 0xDC), width=3)
    dd.text((W / 2, 1070), t, font=F(fit(t, 52, 820)), fill=RED if cfg.get("warning") else INK, anchor="mm")
L_ckt = mk(ck_title)
L_items = []
for i, it in enumerate(ck):
    def fn(dd, i=i, it=it):
        y = 1180 + i * 108
        dd.rounded_rectangle((130, y - 26, 182, y + 26), 10, outline=INK, width=5)
        dd.line((140, y, 154, y + 15), fill=RED, width=8); dd.line((154, y + 15, 178, y - 20), fill=RED, width=8)
        dd.text((210, y), it, font=F(fit(it, 48, 740, "m"), "m"), fill=INK, anchor="lm")
    L_items.append(mk(fn))
oc = cfg.get("outro", ["저장해 두고", "가족에게도 공유해 주세요"])
def outro(dd):
    os_ = min(fit(l, 64, 860) for l in oc)
    for i, l in enumerate(oc):
        dd.text((W / 2, 980 + i * (os_ + 20)), l, font=F(os_), fill=RED if cfg.get("warning") else INK, anchor="mm")
    dd.text((W / 2, 980 + len(oc) * (os_ + 20) + 30), "일반 건강 정보예요. 개인 증상은 의료진과 상의하세요.", font=F(30, "m"), fill=GREY, anchor="mm")
L_out = mk(outro)

# ---- timeline: (layer, t_in, t_out) ----
T = [(L_head, 0.05, None), (L_myth, 1.6, None), (L_truth, 3.4, None)]
t_exp = 5.4; t_exp_end = t_exp + 4.8
T.append((L_exp, t_exp, t_exp_end if ck else t_exp_end))
if ill: T.append((ill, t_exp + 0.6, t_exp_end))
t = t_exp_end
if ck:
    t_ck_end = t + 1.0 + len(ck) * 1.3 + 2.4
    T.append((L_ckt, t + 0.2, t_ck_end))
    for i, L in enumerate(L_items): T.append((L, t + 1.0 + i * 1.3, t_ck_end))
    t = t_ck_end
T.append((L_out, t + 0.3, None))
if L_char is not None:
    T.append((L_char, 0.5, t_exp_end if ck else None))
    if ck: T.append((L_char, t + 0.5, None))
t += 4.6
dur = t

ease = lambda u: 1 - (1 - u) ** 3
vid = out + ".v.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
     "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
for f in range(int(dur * FPS)):
    tt = f / FPS; fr = base.copy()
    for (col, a), t0, t1 in T:
        u = (tt - t0) / 0.45
        if u <= 0: continue
        al = ease(min(1, u))
        if t1 is not None: al *= min(1, max(0, (t1 - tt) / 0.4))
        if al <= 0: continue
        dy = int(22 * (1 - ease(min(1, u))))
        if dy: col = np.roll(col, dy, 0); a = np.roll(a, dy, 0)
        fr = fr * (1 - a * al) + col * (a * al)
    p.stdin.write(fr.astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
args = ["-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"] if bgm else ["-c", "copy"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid] + (["-i", bgm] if bgm else []) + args + ["-movflags", "+faststart", out], check=True)
os.remove(vid); print("reel", out, round(dur, 1))
