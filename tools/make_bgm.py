"""Original soft piano background music for wisemom reels (royalty-free, generated).
Usage: python3 make_bgm.py OUT.wav DURATION_SECONDS [SEED] [MOOD]
MOOD (match the mood of the text):
  calm       - 잔잔한 위로 (default, 66bpm, major 7th)
  hopeful    - 희망·다시 시작 (78bpm, bright major, higher melody)
  reflective - 그리움·성찰·삶과 죽음 (58bpm, minor, sparse)
  warm       - 따뜻한 사랑·가족·감사 (70bpm, warm major, music-box sparkle)
"""
import sys, wave
import numpy as np

SR = 44100
out = sys.argv[1]
dur = float(sys.argv[2])
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
mood = sys.argv[4] if len(sys.argv) > 4 else "calm"
rng = np.random.default_rng(seed)

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

def piano(freq, length, vel):
    n = int(length * SR); t = np.arange(n) / SR
    tone = np.zeros(n)
    for h, a in ((1, 1.0), (2, 0.42), (3, 0.18), (4, 0.09), (5, 0.04)):
        detune = 1 + rng.normal(0, 0.0004)
        tone += a * np.sin(2 * np.pi * freq * h * detune * t) * np.exp(-t * (1.2 + h * 0.9))
    att = np.minimum(1, t / 0.006)
    return tone * att * vel

# gentle, warm progressions (MIDI root notes, chord tones)
progs = [
    [(48, [60, 64, 67, 71]), (45, [57, 60, 64, 67]), (41, [57, 60, 65, 69]), (43, [55, 59, 62, 67])],  # Cmaj7 Am7 Fmaj7 G
    [(41, [57, 60, 65, 69]), (43, [55, 59, 62, 67]), (40, [55, 59, 64, 67]), (45, [57, 60, 64, 69])],  # F G Em Am
    [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [57, 60, 64, 69]), (41, [57, 60, 65, 72])],  # C G/B Am F
]
MOODS = {
    "calm": dict(bpm=66, progs=progs, lift=0, sparkle=False, pattern=[0, 1, 2, 3, 2, 1, 2, 3], vel=0.17),
    "hopeful": dict(bpm=78, progs=[
        [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [57, 60, 64, 69]), (41, [60, 65, 69, 72])],
        [(41, [57, 60, 65, 69]), (43, [59, 62, 67, 71]), (48, [60, 64, 67, 72]), (48, [60, 64, 67, 72])]],
        lift=12, sparkle=False, pattern=[0, 2, 1, 3, 2, 3, 1, 2], vel=0.18),
    "reflective": dict(bpm=58, progs=[
        [(45, [57, 60, 64, 69]), (41, [57, 60, 65, 69]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 67])],
        [(45, [57, 60, 64, 67]), (38, [57, 62, 65, 69]), (40, [56, 59, 64, 68]), (45, [57, 60, 64, 69])]],
        lift=0, sparkle=False, pattern=[0, 2, 3, 2], vel=0.16),
    "warm": dict(bpm=70, progs=[
        [(41, [57, 60, 64, 69]), (48, [55, 60, 64, 67]), (45, [57, 60, 64, 67]), (43, [55, 59, 62, 67])],
        [(48, [60, 64, 67, 71]), (41, [57, 60, 65, 69]), (43, [55, 59, 62, 67]), (48, [60, 64, 67, 72])]],
        lift=0, sparkle=True, pattern=[0, 1, 2, 3, 2, 1, 2, 3], vel=0.16),
}
M = MOODS.get(mood, MOODS["calm"])
progs = M["progs"]
prog = progs[seed % len(progs)]
bpm = M["bpm"]; beat = 60 / bpm; bar = beat * 4
total = int((dur + 3) * SR)
mix = np.zeros(total)

def add(sig, start):
    i = int(start * SR); j = min(total, i + len(sig))
    if i < total: mix[i:j] += sig[:j - i]

t0, k = 0.3, 0
while t0 < dur:
    root, chord = prog[k % len(prog)]
    add(piano(midi(root), bar + 1.5, 0.30), t0)
    add(piano(midi(root + 12), bar + 1.5, 0.12), t0)
    pattern = M["pattern"]; step = bar / len(pattern)
    for s, idx in enumerate(pattern):
        note = chord[idx] + M["lift"] * (s % 4 == 3)
        vel = M["vel"] + rng.uniform(-0.03, 0.03)
        add(piano(midi(note), 2.6, vel), t0 + s * step + rng.normal(0, 0.008))
    if k % 2 == 1:  # occasional high melody tone
        add(piano(midi(chord[-1] + 12), 3.0, 0.10), t0 + beat * 2.5)
    if M["sparkle"]:  # soft music-box notes an octave up
        for s in (1, 3):
            add(piano(midi(chord[s % len(chord)] + 24), 1.6, 0.05), t0 + beat * (s + 0.5))
    t0 += bar; k += 1

# simple reverb: decaying noise impulse via FFT convolution
ir_len = int(2.2 * SR)
ir = rng.normal(0, 1, ir_len) * np.exp(-np.arange(ir_len) / SR * 2.6)
ir[0] = 0; ir /= np.abs(ir).sum() / 6
L = 1 << int(np.ceil(np.log2(total + ir_len)))
wet = np.fft.irfft(np.fft.rfft(mix, L) * np.fft.rfft(ir, L), L)[:total]
sig = 0.75 * mix + 0.35 * wet
sig = sig[:int(dur * SR)]
# fades
fi, fo = int(1.2 * SR), int(2.5 * SR)
sig[:fi] *= np.linspace(0, 1, fi)
sig[-fo:] *= np.linspace(1, 0, fo) ** 1.5
sig = sig / (np.abs(sig).max() + 1e-9) * 0.5  # leave headroom; quiet bed
pcm = (sig * 32767).astype(np.int16)
stereo = np.repeat(pcm[:, None], 2, axis=1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(stereo.tobytes())
print("bgm", out, dur)
