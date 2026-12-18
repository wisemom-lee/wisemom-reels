#!/usr/bin/env python3
"""현명한 엄마의 하루 한마디 - 캐릭터 릴스 (1080x1920, 30fps, 무음 영상)

usage: make_char_reel.py story.json out.mp4 [character.png]
story.json: {"hook": [줄,...], "stanzas": [[줄,...] x3], "final": [줄,...]}
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
F_REG = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
F_SEMI = "/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc"
F_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
INK = (62, 49, 40)
LABEL = (150, 128, 110)
GREEN = (140, 192, 132)
CORAL = (242, 163, 138)


def font(path, size):
    return ImageFont.truetype(path, size, index=1)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def text_tile(text, fnt, color=INK):
    box = fnt.getbbox(text)
    w, h = box[2] - box[0] + 8, box[3] - box[1] + 16
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - box[0], 8 - box[1]), text, font=fnt, fill=color + (255,))
    return np.array(im)


def blend(dst, rgba, x, y, op=1.0):
    """alpha-composite rgba (h,w,4 uint8 RGB) onto dst (H,W,3 RGB) at x,y."""
    if op <= 0.003:
        return
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4].astype(np.uint16)
    if op < 1:
        a = (a * int(op * 256)) >> 8
    reg = dst[y0:y1, x0:x1]
    reg[:] = ((src[..., :3].astype(np.uint16) * a + reg.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)


def rounded_card(w, h, r, fill, alpha, shadow=True):
    pad = 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + w, pad + h + 12), r, fill=(120, 95, 70, 40))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(im).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill + (alpha,))
    return np.array(im), pad


def bubble(w, h):
    """speech bubble with a tail pointing down-right toward the character."""
    pad = 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2 + 70), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle((pad, pad + 12, pad + w, pad + h + 12), 56, fill=(120, 95, 70, 45))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + w, pad + h), 56, fill=(255, 255, 255, 250))
    tx = pad + int(w * 0.58)
    d.polygon([(tx - 34, pad + h - 4), (tx + 34, pad + h - 4), (tx + 8, pad + h + 62)], fill=(255, 255, 255, 250))
    return np.array(im), pad


def heart(size, color):
    s = 4
    im = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(200):
        t = math.pi * 2 * i / 200
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((size * s / 2 + x * size * s / 36, size * s / 2 - y * size * s / 36))
    d.polygon(pts, fill=color + (255,))
    return np.array(im.resize((size, size), Image.LANCZOS))


def sprout(scale=1.0):
    s = 4
    w, h = int(90 * scale), int(70 * scale)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = int(4 * scale * s)
    cx = w * s // 2
    d.line((cx, h * s - 6 * s * scale, cx, 26 * s * scale), fill=INK + (255,), width=lw)
    d.ellipse((cx - 40 * s * scale, 8 * s * scale, cx - 2 * s * scale, 32 * s * scale), fill=GREEN + (255,), outline=INK + (255,), width=lw)
    d.ellipse((cx + 2 * s * scale, 4 * s * scale, cx + 42 * s * scale, 30 * s * scale), fill=GREEN + (255,), outline=INK + (255,), width=lw)
    d.line((cx - 26 * s * scale, h * s - 6 * s * scale, cx + 26 * s * scale, h * s - 6 * s * scale), fill=INK + (255,), width=lw)
    return np.array(im.resize((w, h), Image.LANCZOS))


def make_background():
    y = np.linspace(0, 1, H)[:, None]
    top = np.array([253, 246, 232], float)
    bot = np.array([250, 244, 236], float)
    bg = top * (1 - y)[..., None] + bot * y[..., None]
    bg = np.repeat(bg, W, axis=1)
    # warm glow top-right and soft green glow left
    yy, xx = np.mgrid[0:H, 0:W]
    g1 = np.exp(-(((xx - 880) / 520) ** 2 + ((yy - 260) / 420) ** 2))[..., None]
    g2 = np.exp(-(((xx - 80) / 420) ** 2 + ((yy - 1250) / 520) ** 2))[..., None]
    bg = bg * (1 - 0.35 * g1) + np.array([255, 228, 196]) * 0.35 * g1
    bg = bg * (1 - 0.18 * g2) + np.array([206, 230, 196]) * 0.18 * g2
    noise = np.random.default_rng(3).normal(0, 2.2, (H, W, 1))
    return np.clip(bg + noise, 0, 255).astype(np.uint8)


def main():
    story = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    char_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "assets/wisemom/mom_char.png")

    bg = make_background()
    # static header: sprout + label pill
    label_f = font(F_SANS, 34) if os.path.exists(F_SANS) else font(F_REG, 34)
    lab = text_tile("현명한 엄마의 하루 한마디", label_f, LABEL)
    pill, ppad = rounded_card(lab.shape[1] + 120, 76, 38, (255, 255, 255), 200, shadow=False)
    blend(bg, pill, W // 2 - pill.shape[1] // 2, 150 - ppad)
    sp = sprout(0.62)
    px = W // 2 - (lab.shape[1] + 120) // 2
    blend(bg, sp, px + 22, 150 + 38 - sp.shape[0] // 2 - 4)
    blend(bg, lab, px + 84, 150 + 38 - lab.shape[0] // 2)

    # character
    ch = Image.open(char_path).convert("RGBA")
    cw = 800
    ch = ch.resize((cw, int(ch.height * cw / ch.width)), Image.LANCZOS)
    ch = np.array(ch)
    ch_x = W // 2 - cw // 2 + 40
    ch_rest_y = H - ch.shape[0] + 70   # crop bottom a little

    body_f = font(F_REG, 56)
    big_f = font(F_SEMI, 74)
    hook_f = font(F_SEMI, 66)

    # ---- timeline ----
    scenes = []
    t = 0.0
    hook_tiles = [text_tile(s, hook_f) for s in story["hook"]]
    scenes.append(("hook", t, t + 4.0, hook_tiles)); t += 4.0
    for st in story["stanzas"]:
        tiles = [text_tile(s, body_f) for s in st]
        dur = 1.4 * len(tiles) + 3.4
        scenes.append(("stanza", t, t + dur, tiles)); t += dur
    fin_tiles = [text_tile(s, big_f) for s in story["final"]]
    scenes.append(("final", t, t + 6.5, fin_tiles)); t += 6.5
    total = t

    card_w = 900
    card_cache = {}
    hrt = heart(86, CORAL)
    rng = np.random.default_rng(7)
    dots = [(rng.uniform(60, W - 60), rng.uniform(0, H), rng.uniform(5, 11), rng.uniform(18, 40), rng.uniform(0, 6.28)) for _ in range(14)]
    dot_tiles = {}

    def dot(r):
        r = int(r)
        if r not in dot_tiles:
            im = Image.new("RGBA", (r * 8, r * 8), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse((0, 0, r * 8 - 1, r * 8 - 1), fill=(255, 255, 255, 230))
            dot_tiles[r] = np.array(im.resize((r * 2, r * 2), Image.LANCZOS))
        return dot_tiles[r]

    tmp = out + ".noaudio.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp],
                          stdin=subprocess.PIPE)
    nframes = int(round(total * FPS))
    for fi in range(nframes):
        tt = fi / FPS
        fr = bg.copy()
        # floating light dots
        for (dx, dy, r, spd, ph) in dots:
            y = int((dy - tt * spd) % H)
            x = int(dx + 14 * math.sin(tt * 0.6 + ph))
            blend(fr, dot(r), x, y, 0.55 * (0.6 + 0.4 * math.sin(tt * 1.3 + ph)))
        # character: slides up at start, then gentle float + breathe
        intro = ease(tt / 0.9)
        cy = int(ch_rest_y + (1 - intro) * 420 + 10 * math.sin(tt * 2 * math.pi / 3.2))
        blend(fr, ch, ch_x, cy, min(1.0, tt / 0.5))

        for kind, s0, s1, tiles in scenes:
            if not (s0 <= tt < s1):
                continue
            lt = tt - s0
            out_op = 1.0 - ease((lt - (s1 - s0 - 0.5)) / 0.5) if kind != "final" else 1.0
            if kind == "hook":
                bw = max(x.shape[1] for x in tiles) + 110
                bh = sum(x.shape[0] for x in tiles) + 20 * (len(tiles) - 1) + 90
                key = ("b", bw, bh)
                if key not in card_cache:
                    card_cache[key] = bubble(bw, bh)
                bub, bp = card_cache[key]
                pop = ease((lt - 0.25) / 0.45)
                by = 560 + int((1 - pop) * 40)
                bx = W // 2 - bw // 2 - bp
                blend(fr, bub, bx, by - bp, pop * out_op)
                yy = by + 45
                for tl in tiles:
                    blend(fr, tl, W // 2 - tl.shape[1] // 2, yy, pop * out_op)
                    yy += tl.shape[0] + 20
            else:
                gap = 34 if kind == "stanza" else 30
                th = sum(x.shape[0] for x in tiles) + gap * (len(tiles) - 1)
                ch_h = th + 150
                key = ("c", card_w, ch_h)
                if key not in card_cache:
                    card_cache[key] = rounded_card(card_w, ch_h, 48, (255, 255, 255), 215)
                card, cp = card_cache[key]
                cin = ease(lt / 0.5)
                top = 470 if kind == "stanza" else 430
                cy0 = top + int((1 - cin) * 30)
                blend(fr, card, W // 2 - card_w // 2 - cp, cy0 - cp, cin * out_op)
                # accent bar
                yy = cy0 + 75
                for i, tl in enumerate(tiles):
                    if kind == "stanza":
                        p = ease((lt - 0.45 - 1.4 * i) / 0.8)
                    else:
                        p = ease((lt - 0.4 - 0.7 * i) / 0.9)
                    blend(fr, tl, W // 2 - tl.shape[1] // 2, yy + int((1 - p) * 24), p * out_op)
                    yy += tl.shape[0] + gap
                if kind == "final":
                    hp = ease((lt - 2.4) / 0.8)
                    sc = 1 + 0.06 * math.sin(max(0, lt - 3.2) * 3)
                    hs = int(86 * sc)
                    hh = cv2.resize(hrt, (hs, hs), interpolation=cv2.INTER_AREA)
                    blend(fr, hh, W // 2 - hs // 2, cy0 + ch_h + 24 - hs // 2 + 40, hp)
        # final fade-out last 0.6s
        if tt > total - 0.6:
            k = (total - tt) / 0.6
            fr = (fr.astype(np.float32) * k + bg.astype(np.float32) * (1 - k)).astype(np.uint8)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    os.replace(tmp, out)
    print(f"{out} {total:.1f}s")


if __name__ == "__main__":
    main()
