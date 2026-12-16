"""Turn a one-page summary (1080x1920 PNG from make_page.py) into a ~20s reel:
title shows at once, then each card, memo and quote appear in turn.
Usage: python3 make_reel.py page.png out.mp4 [bgm.wav] [card|sketch]
(card = make_page.py layout, sketch = make_sketchnote.py layout)"""
import sys, os, subprocess, numpy as np, cv2
src = cv2.imread(sys.argv[1]); out = sys.argv[2]; bgm = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] not in ('', '-') else None
layout = sys.argv[4] if len(sys.argv) > 4 else 'card'
H, W = src.shape[:2]; FPS = 30
base = np.empty_like(src); base[:] = (0xEC, 0xF6, 0xFB)
base = np.clip(base.astype(np.int16) + np.random.default_rng(3).normal(0, 2.5, (H, W, 1)).astype(np.int16), 0, 255).astype(np.uint8)
# regions (x0,y0,x1,y1) matching make_page.py layout
cw, ch, gx, gy, X0, Y0 = 450, 300, 40, 30, 70, 460
regs = [(0, 0, W, 440)]
for i in range(6):
    r, c = divmod(i, 2); x, y = X0 + c*(cw+gx), Y0 + r*(ch+gy); regs.append((x-12, y-12, x+cw+12, y+ch+12))
regs.append((X0 + cw + 10, Y0 + ch + 2, X0 + cw + gx - 10, Y0 + 2*(ch+gy) + 28))  # arrows column
memo_y = Y0 + 3*(ch+gy) + 6
regs += [(50, memo_y-12, W-50, memo_y+182), (90, memo_y+188, W-90, memo_y+362), (0, H-100, W, H)]
starts = [0.0, 1.0, 2.6, 4.2, 5.8, 7.4, 9.0, 9.6, 10.8, 12.6, 13.6]
if layout == "sketch":
    ROWS = [440, 654, 868, 1082, 1296, 1510]
    regs = [(0, 0, W, 333)] + [(0, y - 107, W, y + 107) for y in ROWS] + [(0, 1617, 560, H - 34), (560, 1617, W, H - 34), (0, H - 34, W, H)]
    starts = [0.0, 1.0, 2.7, 4.4, 6.1, 7.8, 9.5, 11.2, 12.6, 13.6]
dur = 20.0; n = int(dur*FPS); vid = out + ".v.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
     "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
ease = lambda u: 1 - (1-u)**3
for i in range(n):
    t = i / FPS; fr = base.copy()
    for (x0, y0, x1, y1), s in zip(regs, starts):
        u = (t - s) / 0.6
        if u <= 0: continue
        u = ease(min(1, u)); dy = int(30 * (1-u))
        patch = src[y0:y1, x0:x1]
        ys, ye = y0 + dy, min(H, y1 + dy); patch = patch[:ye-ys]
        roi = fr[ys:ye, x0:x1]
        fr[ys:ye, x0:x1] = cv2.addWeighted(patch, u, roi, 1-u, 0)
    if t > 15.0:  # gentle push-in on the finished page
        z = 1 + 0.03 * ease(min(1, (t-15)/5))
        M = np.float32([[z, 0, W/2*(1-z)], [0, z, H/2*(1-z)]])
        fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait()
args = ["-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"] if bgm else ["-c", "copy"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid] + (["-i", bgm] if bgm else []) + args + ["-movflags", "+faststart", out], check=True)
os.remove(vid); print("reel", out, dur)
