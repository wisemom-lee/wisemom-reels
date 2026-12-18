#!/usr/bin/env python3
"""오늘도 사우나 - 목욕 꿀팁 쇼츠 (1080x1920, 30fps, 무음)

usage: make_tips_short.py tips.json out.mp4
tips.json: {"no": 1, "hook": [줄, 줄], "steps": [{"t": 제목, "d": 설명}, ...], "outro": [줄, 줄]}
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wisemom"))
from make_char_reel import blend, text_tile, rounded_card, font, ease, F_REG, F_SEMI, W, H, FPS  # noqa

F_SANS_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F_SANS_M = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
INK = (52, 44, 38)
SUB = (128, 112, 98)
# 색동 (saekdong) palette
SAEK = [(214, 69, 65), (242, 186, 62), (88, 160, 96), (62, 110, 178), (226, 132, 160), (255, 255, 255)]


def saekdong_band(w, h, stripe=None):
    stripe = stripe or max(6, h // 6)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = [c for c in SAEK if c != (255, 255, 255)]
    y = 0
    i = 0
    while y < h:
        d.rectangle((0, y, w, y + stripe - 1), fill=cols[i % len(cols)] + (255,))
        y += stripe
        i += 1
    return np.array(im)


def circle_num(n, size, color):
    s = 4
    im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, size * s - 1, size * s - 1), fill=color + (255,))
    im = im.resize((size, size), Image.LANCZOS)
    t = text_tile(str(n), font(F_SANS_B, int(size * 0.55)), (255, 255, 255))
    arr = np.array(im)
    blend_rgba(arr, t, size // 2 - t.shape[1] // 2, size // 2 - t.shape[0] // 2 - 2)
    return arr


def blend_rgba(dst, src, x, y):
    h, w = src.shape[:2]
    reg = dst[y:y + h, x:x + w]
    a = src[..., 3:4].astype(np.float32) / 255
    reg[..., :3] = (src[..., :3] * a + reg[..., :3] * (1 - a)).astype(np.uint8)
    reg[..., 3:4] = np.maximum(reg[..., 3:4], src[..., 3:4])


def background():
    bg = np.zeros((H, W, 3), np.float32)
    bg[:] = (251, 247, 240)
    yy, xx = np.mgrid[0:H, 0:W]
    g = np.exp(-(((xx - 900) / 600) ** 2 + ((yy - 400) / 500) ** 2))[..., None]
    bg = bg * (1 - 0.25 * g) + np.array([255, 236, 214]) * 0.25 * g
    # faint tile grid (bathhouse tiles)
    tile = 120
    grid = ((xx % tile < 2) | (yy % tile < 2))[..., None]
    bg = np.where(grid, bg * 0.975, bg)
    bg += np.random.default_rng(5).normal(0, 1.8, (H, W, 1))
    return np.clip(bg, 0, 255).astype(np.uint8)


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    bg = background()
    band = saekdong_band(W, 36)
    blend(bg, band, 0, 0)
    blend(bg, band, 0, H - 36)
    # brand header
    brand = text_tile("오늘도 사우나", font(F_SANS_B, 40), INK)
    sub = text_tile("TODAY'S SAUNA", font(F_SANS_M, 26), SUB)
    blend(bg, brand, W // 2 - brand.shape[1] // 2, 110)
    blend(bg, sub, W // 2 - sub.shape[1] // 2, 170)
    no = data.get("no")
    if no:
        tag = text_tile(f"목욕 꿀팁 NO.{no}", font(F_SANS_M, 30), (255, 255, 255))
        pill = Image.new("RGBA", (tag.shape[1] + 60, 60), (0, 0, 0, 0))
        ImageDraw.Draw(pill).rounded_rectangle((0, 0, pill.width - 1, 59), 30, fill=SAEK[0] + (255,))
        pill = np.array(pill)
        blend_rgba(pill, tag, 30, 30 - tag.shape[0] // 2)
        tag_tile = pill
    else:
        tag_tile = None

    hook_f = font(F_SANS_B, 86)
    hook = [text_tile(s, hook_f, INK) for s in data["hook"]]
    st_t = font(F_SANS_B, 62)
    st_d = font(F_REG, 46)
    steps = []
    for i, s in enumerate(data["steps"]):
        steps.append((circle_num(i + 1, 92, SAEK[[0, 1, 2, 3, 4][i % 5]]), text_tile(s["t"], st_t, INK), text_tile(s["d"], st_d, SUB)))
    outro_f = font(F_SANS_B, 84)
    outro = [text_tile(s, outro_f, INK) for s in data["outro"]]
    slogan = text_tile("오늘도 나를 위한 목욕", font(F_SANS_M, 48), SUB)

    T_HOOK = 3.2
    T_STEP = 1.6
    t_steps_end = T_HOOK + 0.4 + T_STEP * len(steps) + 2.6
    T_OUT = 4.5
    total = t_steps_end + T_OUT
    card_w = 940
    row_h = 235
    card_h = row_h * len(steps) + 70
    card, cpad = rounded_card(card_w, card_h, 44, (255, 255, 255), 235)
    steps_top = 640

    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for fi in range(int(round(total * FPS))):
        t = fi / FPS
        fr = bg.copy()
        if tag_tile is not None:
            blend(fr, tag_tile, W // 2 - tag_tile.shape[1] // 2, 250, ease(t / 0.5))
        # hook: big, then moves up and shrinks into title position
        if t < t_steps_end:
            k = ease((t - T_HOOK + 0.3) / 0.6)
            for i, tl in enumerate(hook):
                p = ease((t - 0.1 - 0.35 * i) / 0.5)
                y_big = 760 + i * 120
                y_small = 400 + i * 100
                y = int(y_big + (y_small - y_big) * k + (1 - p) * 30)
                blend(fr, tl, W // 2 - tl.shape[1] // 2, y, p * (1 - ease((t - t_steps_end + 0.5) / 0.5)))
        if T_HOOK - 0.2 < t < t_steps_end:
            lt = t - T_HOOK
            out_op = 1 - ease((t - t_steps_end + 0.5) / 0.5)
            cin = ease(lt / 0.5)
            blend(fr, card, W // 2 - card_w // 2 - cpad, steps_top - cpad + int((1 - cin) * 40), cin * out_op)
            for i, (num, tt, dd) in enumerate(steps):
                p = ease((lt - 0.4 - T_STEP * i) / 0.5)
                y = steps_top + 45 + i * row_h + int((1 - p) * 30)
                x0 = W // 2 - card_w // 2 + 50
                pop = 1 + 0.25 * math.sin(min(1, max(0, (lt - 0.4 - T_STEP * i) / 0.4)) * math.pi)
                blend(fr, num, x0, y + 14, p * out_op)
                blend(fr, tt, x0 + 130, y, p * out_op)
                blend(fr, dd, x0 + 130, y + 90, p * out_op)
                if i < len(steps) - 1:
                    pass
        if t >= t_steps_end - 0.2:
            lt = t - t_steps_end
            yy = 760
            for i, tl in enumerate(outro):
                p = ease((lt - 0.2 - 0.5 * i) / 0.6)
                blend(fr, tl, W // 2 - tl.shape[1] // 2, yy + int((1 - p) * 26), p)
                yy += tl.shape[0] + 26
            p = ease((lt - 1.4) / 0.6)
            bw = saekdong_band(380, 20, 4)
            blend(fr, bw, W // 2 - 190, yy + 40, p)
            blend(fr, slogan, W // 2 - slogan.shape[1] // 2, yy + 90, p)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    print(f"{out} {total:.1f}s")


if __name__ == "__main__":
    main()
