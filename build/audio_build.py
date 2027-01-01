#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audio build for "دو گوجه، یک کباب" (3D tomato & kebab comedy short).

- speeds the raw TTS lines up slightly (pitch-preserving atempo)
- trims silence, finds the real sentence pauses, and uses them to time
  the on-screen Persian captions
- lays out the dialogue timeline
- synthesises a subtle Persian-restaurant ambience bed (room tone, murmur,
  grill sizzle, distant cutlery) and a couple of tiny comedy accents
- ducks the bed under dialogue, soft-limits and writes build/audio_mix.wav
- writes build/timeline.json consumed by build/render.py
"""
import json
import os
import subprocess
import wave

import numpy as np

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "audio")
BLD = os.path.join(ROOT, "build")
SPD = os.path.join(BLD, "speed")

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
os.makedirs(SPD, exist_ok=True)


# ----------------------------------------------------------------- helpers
def read_wav(path):
    with wave.open(path) as w:
        assert w.getnchannels() == 1, path
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    x = x.astype(np.float64) / 32768.0
    if sr != SR:
        raise RuntimeError("expecting %d Hz, got %d in %s" % (SR, sr, path))
    return x


def write_wav(path, stereo):
    data = np.clip(stereo, -1.0, 1.0)
    pcm = (data * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def atempo(src, dst, speed):
    cmd = [FF, "-hide_banner", "-loglevel", "error", "-y", "-i", src,
           "-filter:a", "atempo=%.4f" % speed, "-ar", str(SR), "-ac", "1",
           "-c:a", "pcm_s16le", dst]
    subprocess.run(cmd, check=True)
    return dst


def trim_silence(x, thresh_rel=0.02, margin=0.05):
    env = np.abs(x)
    # 10 ms RMS envelope
    hop = int(0.01 * SR)
    n = len(x) // hop
    e = np.sqrt(np.mean(env[: n * hop].reshape(n, hop) ** 2, axis=1))
    thr = e.max() * thresh_rel
    idx = np.where(e > thr)[0]
    a = max(0, int(idx[0] * hop - margin * SR))
    b = min(len(x), int(idx[-1] * hop + margin * SR))
    return x[a:b], a / SR


def envelope(x, hop=0.01):
    h = int(hop * SR)
    n = len(x) // h
    e = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1))
    return e, hop


def find_gaps(x, min_len=0.16, thresh_rel=0.06):
    e, hop = envelope(x)
    thr = e.max() * thresh_rel
    mask = e > thr
    gaps = []
    i = 0
    while i < len(mask):
        if not mask[i]:
            j = i
            while j < len(mask) and not mask[j]:
                j += 1
            if (j - i) * hop >= min_len:
                gaps.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return gaps


def chunk_windows(x, chunks):
    """Distribute chunk captions over the speech, snapping interior
    boundaries to real pauses when one is close by."""
    e, hop = envelope(x)
    thr = e.max() * 0.06
    idx = np.where(e > thr)[0]
    t_a = idx[0] * hop
    t_b = min(len(x) / SR, idx[-1] * hop + 0.12)
    gaps = [((g[0] + g[1]) / 2.0) for g in find_gaps(x)]
    weights = np.array([max(4, len(c.replace(" ", ""))) for c in chunks], dtype=float)
    cum = np.concatenate([[0.0], np.cumsum(weights)])
    bounds = [t_a]
    for k in range(1, len(chunks)):
        ideal = t_a + (t_b - t_a) * cum[k] / cum[-1]
        best, bestd = ideal, 9.9
        for g in gaps:
            d = abs(g - ideal)
            if d < bestd and d < 0.55 and g > bounds[-1] + 0.25:
                best, bestd = g, d
        bounds.append(best)
    bounds.append(t_b)
    wins = []
    for k, c in enumerate(chunks):
        wins.append((c, bounds[k], bounds[k + 1]))
    return wins


def one_pole_lp(x, fc):
    a = np.exp(-2.0 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    # vectorised-ish recursion in blocks is overkill here: use lfilter-free loop
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def fast_lp(x, fc, passes=2):
    """cheap band shaping via FFT (good enough for room tone)"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / (1.0 + (f / fc) ** 4)
    for _ in range(passes - 1):
        H = H * H
    return np.fft.irfft(X * H, n=len(x))


def fast_hp(x, fc):
    return x - fast_lp(x, fc)


def fast_bp(x, lo, hi):
    return fast_hp(fast_lp(x, hi), lo)


# ----------------------------------------------------------------- dialogue
# Persian on-screen captions, split at the natural pauses of each line.
LINES = {
    "tom1": dict(file="vo_tom_1.mp3", speed=1.07, voice="TOM", chunks=[
        "داداش،",
        "یادت میاد قبلاً ما رو کسی تحویل نمی‌گرفت؟!",
    ]),
    "pom1": dict(file="vo_pom_1.mp3", speed=1.07, voice="POM", chunks=[
        "آره والا!",
        "از وقتی با کباب و کباب کوبیده نشستیم،",
        "کلاً سطح زندگیمون عوض شده!",
    ]),
    "tom2": dict(file="vo_tom_2.mp3", speed=1.07, voice="TOM", chunks=[
        "دیگه ما گوجه معمولی نیستیم!",
        "الان کنار کباب سرو می‌شیم، کلاس کارمون رفته بالا!",
    ]),
    "pom2": dict(file="vo_pom_2.mp3", speed=1.07, voice="POM", chunks=[
        "قیمت ما هم که دیگه نگو!",
        "قبلاً کیلویی حسابمون می‌کردن،",
        "الان باید دونه‌ای با احترام بخری!",
    ]),
}

LAUGHS = {
    "tom": dict(file="laugh_tom.mp3", speed=1.03, keep=4.15, voice="TOM"),
    "pom": dict(file="laugh_pom.mp3", speed=1.03, keep=3.05, voice="POM"),
}

loaded = {}
for key, spec in LINES.items():
    raw = os.path.join(AUD, spec["file"])
    fast = os.path.join(SPD, key + ".wav")
    atempo(raw, fast, spec["speed"])
    x, _ = trim_silence(read_wav(fast))
    loaded[key] = dict(x=x, dur=len(x) / SR, chunks=chunk_windows(x, spec["chunks"]),
                       voice=spec["voice"])

for key, spec in LAUGHS.items():
    raw = os.path.join(AUD, spec["file"])
    fast = os.path.join(SPD, "laugh_" + key + ".wav")
    atempo(raw, fast, spec["speed"])
    x, _ = trim_silence(read_wav(fast))
    x = x[: int(spec["keep"] * SR)].copy()
    fade = int(0.12 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    loaded["laugh_" + key] = dict(x=x, dur=len(x) / SR, chunks=[], voice=spec["voice"])


# ----------------------------------------------------------------- timeline
PAD_START = 2.35          # opening beat on the establishing shot
GAP_DLG = 0.42            # breath between dialogue lines
GAP_LOL = 0.30
TAIL = 0.85               # fade-out tail

ev = {}
t = PAD_START
for k in ("tom1", "pom1", "tom2", "pom2"):
    ev[k] = dict(start=t, dur=loaded[k]["dur"], end=t + loaded[k]["dur"])
    t = ev[k]["end"] + GAP_DLG
ev["laugh"] = dict(start=t + GAP_LOL,
                   dur=max(loaded["laugh_tom"]["dur"], loaded["laugh_pom"]["dur"]),
                   end=t + GAP_LOL + max(loaded["laugh_tom"]["dur"], loaded["laugh_pom"]["dur"]))
TOTAL = ev["laugh"]["end"] + TAIL


def mix_into(buf, x, at, gain=1.0, pan=0.0):
    a = int(at * SR)
    n = min(len(x), len(buf) - a)
    if n <= 0:
        return
    seg = x[:n] * gain
    lg = np.sqrt(0.5 * (1.0 - pan))
    rg = np.sqrt(0.5 * (1.0 + pan))
    buf[a:a + n, 0] += seg * lg * 1.4142
    buf[a:a + n, 1] += seg * rg * 1.4142


# ----------------------------------------------------------------- ambience
N = int((TOTAL + 0.4) * SR)
rng = np.random.default_rng(7)
amb = np.zeros((N, 2))

white = rng.standard_normal(N)
# room rumble
rumble = fast_lp(white, 140.0)
amb[:, 0] += rumble * 0.020
amb[:, 1] += np.roll(rumble, 97) * 0.020

# restaurant murmur: band noise with a slow "crowd swell"
w2 = rng.standard_normal(N)
murmur = fast_bp(w2, 260.0, 1500.0)
knots = np.clip(rng.normal(0.55, 0.22, int(TOTAL / 1.1) + 3), 0.15, 1.0)
mod = np.interp(np.arange(N) / SR, np.linspace(0, TOTAL + 0.4, len(knots)), knots)
murmur = murmur / (np.abs(murmur).max() + 1e-9) * mod
amb[:, 0] += murmur * 0.055
amb[:, 1] += np.roll(murmur, 2511) * 0.055

# grill sizzle
w3 = rng.standard_normal(N)
sizz = fast_hp(w3, 4200.0)
sizz = sizz / (np.abs(sizz).max() + 1e-9)
sizz *= 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * np.arange(N) / SR)
amb[:, 0] += sizz * 0.0075
amb[:, 1] += np.roll(sizz, 613) * 0.0075

# distant cutlery clinks
for ct in rng.uniform(0.6, TOTAL - 0.6, 9):
    dur = 0.5
    n = int(dur * SR)
    tt = np.arange(n) / SR
    env = np.exp(-tt / 0.11)
    f0 = rng.uniform(1500, 4200)
    tone = (np.sin(2 * np.pi * f0 * tt) * 0.6 +
            np.sin(2 * np.pi * f0 * 1.83 * tt) * 0.3 +
            np.sin(2 * np.pi * f0 * 2.71 * tt) * 0.15)
    cl = tone * env * rng.uniform(0.012, 0.03)
    mix_into(amb, cl, ct, 1.0, rng.uniform(-0.8, 0.8))

# very low room air
amb += np.outer(np.sin(2 * np.pi * 52.0 * np.arange(N) / SR), [1, 1]) * 0.0012


# ----------------------------------------------------------------- dialogue bus
dlg = np.zeros((N, 2))
mix_into(dlg, loaded["tom1"]["x"], ev["tom1"]["start"], 0.92, -0.20)
mix_into(dlg, loaded["pom1"]["x"], ev["pom1"]["start"], 0.95, 0.22)
mix_into(dlg, loaded["tom2"]["x"], ev["tom2"]["start"], 0.92, -0.20)
mix_into(dlg, loaded["pom2"]["x"], ev["pom2"]["start"], 0.95, 0.22)
ls = ev["laugh"]["start"]
mix_into(dlg, loaded["laugh_tom"]["x"], ls, 0.70, -0.28)
mix_into(dlg, loaded["laugh_pom"]["x"], ls + 0.18, 0.62, 0.28)

# gentle high-pass on the dialogue bus (remove rumble) + presence lift
mono = dlg.mean(axis=1)
hp = fast_hp(mono, 95.0)
pres = fast_bp(mono, 2400.0, 6500.0)
dlg[:, 0] += (hp - mono) * 0.9 + pres * 0.20
dlg[:, 1] += (hp - mono) * 0.9 + pres * 0.20

# ----------------------------------------------------------------- sfx accents
sfx = np.zeros((N, 2))

def pluck(at, freqs, gain=0.05, decay=0.16):
    tt = np.arange(int(0.6 * SR)) / SR
    e = np.exp(-tt / decay)
    s = sum(np.sin(2 * np.pi * f * tt) * g for f, g in freqs)
    s *= e * gain
    mix_into(sfx, s, at, 1.0, 0.0)

# soft comic accents: a marimba-ish lift into the punchline cuts
pluck(ev["pom2"]["start"] - 0.04, [(880, 0.6), (1320, 0.25)], 0.030, 0.13)
pluck(ev["laugh"]["start"] - 0.05, [(523, 0.5), (784, 0.35), (1046, 0.25)], 0.045, 0.20)


# ----------------------------------------------------------------- ducking
env, hop = envelope(np.abs(amb.mean(axis=1)), 0.02)
act, _ = envelope(np.abs(dlg.mean(axis=1)), 0.02)
m = min(len(env), len(act))
env, act = env[:m], act[:m]
act = act / (act.max() + 1e-9)
# smooth the dialogue activity ~220 ms
k = int(0.22 / 0.02)
kern = np.ones(k) / k
act_s = np.convolve(act, kern, mode="same")
gain = 1.0 - 0.42 * np.clip(act_s * 2.2, 0, 1)
gain = np.interp(np.arange(N) / SR, np.arange(len(gain)) * 0.02, gain)
amb *= gain[:, None]

# ----------------------------------------------------------------- master
mix = amb * 0.9 + dlg + sfx
# fade in / out
fi = int(0.35 * SR)
mix[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(TAIL * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5

peak = np.abs(mix).max()
mix = mix / peak * 1.05
mix = np.tanh(mix * 1.15) / np.tanh(1.15)   # soft limiter
mix = mix / np.abs(mix).max() * 0.90
write_wav(os.path.join(BLD, "audio_mix.wav"), mix)
print("audio: %.2f s  peak %.3f  rms %.4f" %
      (len(mix) / SR, np.abs(mix).max(), np.sqrt((mix ** 2).mean())))

# ----------------------------------------------------------------- timeline json
def seg(img, t0, t1, z0, z1, cx0, cx1, cy0, cy1, tr="cut"):
    return dict(img=img, t0=round(t0, 3), t1=round(t1, 3),
                z0=z0, z1=z1, cx0=cx0, cx1=cx1, cy0=cy0, cy1=cy1, tr=tr)


l1, l2 = ev["tom1"], ev["pom1"]
l3, l4 = ev["tom2"], ev["pom2"]
lol = ev["laugh"]
c1 = l2["start"] + 0.52 * l2["dur"]
c2 = l3["start"] + 0.50 * l3["dur"]
c3 = l4["start"] + 0.55 * l4["dur"]

segments = [
    # A - establishing two-shot
    seg("shot01_wide.png", 0.0, l1["start"], 1.00, 1.07, 0.50, 0.50, 0.50, 0.505, "fadein"),
    # B - TOM close-up, line 1
    seg("shot02_tom1.png", l1["start"], l2["start"], 1.06, 1.14, 0.50, 0.495, 0.47, 0.475),
    # C - POM close-up, line 2 first half
    seg("shot03_tom2.png", l2["start"], c1, 1.05, 1.16, 0.50, 0.505, 0.47, 0.46),
    # D - two-shot, POM finishes line 2
    seg("shot01_wide.png", c1, l3["start"], 1.20, 1.28, 0.50, 0.505, 0.44, 0.45),
    # E - TOM proud two-shot, line 3
    seg("shot04_two_gesture.png", l3["start"], c2, 1.02, 1.10, 0.50, 0.495, 0.46, 0.455),
    seg("shot04_two_gesture.png", c2, l4["start"], 1.20, 1.28, 0.49, 0.512, 0.42, 0.43),
    # F - POM money gesture, line 4
    seg("shot05_tom2_price.png", l4["start"], c3, 1.04, 1.14, 0.50, 0.505, 0.47, 0.465),
    seg("shot05_tom2_price.png", c3, lol["start"], 1.22, 1.30, 0.50, 0.495, 0.44, 0.445),
    # H - both laughing, finale
    seg("shot06_laugh.png", lol["start"], TOTAL, 1.16, 1.02, 0.50, 0.50, 0.46, 0.47, "fadeout"),
]

caps = []
for k in ("tom1", "pom1", "tom2", "pom2"):
    base = ev[k]["start"]
    for text, a, b in loaded[k]["chunks"]:
        caps.append(dict(text=text, t0=round(base + a - 0.10, 3),
                         t1=round(base + min(b + 0.18, loaded[k]["dur"] + 0.15), 3),
                         who=loaded[k]["voice"]))
caps.append(dict(text="آخرین قیمت: با احترام!", t0=round(lol["start"] + 0.85, 3),
                 t1=round(TOTAL - 0.45, 3), who="BOTH"))

hook = dict(text="دو گوجه، یک کباب، هزار کلاس!", t0=0.35, t1=PAD_START - 0.15)

timeline = dict(total=round(TOTAL, 3), fps=30, segments=segments, captions=caps,
                hook=hook, dialogue={k: dict(start=round(v["start"], 3), dur=round(v["dur"], 3))
                                     for k, v in ev.items()})
with open(os.path.join(BLD, "timeline.json"), "w", encoding="utf-8") as f:
    json.dump(timeline, f, ensure_ascii=False, indent=2)

print("timeline total %.2fs, %d segments, %d captions" % (TOTAL, len(segments), len(caps)))
for k, v in ev.items():
    print("  %-6s %.2f -> %.2f" % (k, v["start"], v["end"]))
