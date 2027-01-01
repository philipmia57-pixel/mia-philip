#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Frame renderer for "دو گوجه، یک کباب" - 1080x1920 @ 30 fps.

Reads build/timeline.json (written by build/audio_build.py) and renders
every frame: supersampled plates, per-shot camera moves with a touch of
handheld drift, animated volumetric smoke, cinematic grade, vignette,
film grain, Persian (Vazirmatn) burned-in captions, then pipes the raw
frames to ffmpeg together with build/audio_mix.wav.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import imageio_ffmpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLD = os.path.join(ROOT, "build")
SHOTS = os.path.join(ROOT, "shots")
OUT = os.path.join(ROOT, "reel")
FONTS = os.path.join(ROOT, "assets", "fonts")
FF = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1080, 1920
FPS = 30
PLATE_W, PLATE_H = 1620, 2880

os.makedirs(OUT, exist_ok=True)
TL = json.load(open(os.path.join(BLD, "timeline.json"), encoding="utf-8"))
TOTAL = TL["total"]
NFRAMES = int(round(TOTAL * FPS))

FONT_CAP = ImageFont.truetype(os.path.join(FONTS, "Vazirmatn-Bold.ttf"), 60)
FONT_HOOK = ImageFont.truetype(os.path.join(FONTS, "Vazirmatn-Black.ttf"), 66)

reshaper = arabic_reshaper.ArabicReshaper(configuration={"delete_harakat": False,
                                                        "support_ligatures": True})


def fa(text):
    return get_display(reshaper.reshape(text))


def smoothstep(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------- plates
_plates = {}


def plate(name):
    if name not in _plates:
        p = os.path.join(SHOTS, name)
        im = Image.open(p).convert("RGB")
        im = im.resize((PLATE_W, PLATE_H), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=2.4, percent=78, threshold=2))
        _plates[name] = im
    return _plates[name]


# --------------------------------------------------------------- grade / fx
def build_grade_luts():
    x = np.arange(256, dtype=np.float64) / 255.0
    r = np.clip(x * 1.035 + 0.004, 0, 1)
    g = np.clip(x * 1.005, 0, 1)
    b = np.clip(x * 0.965 + 0.002, 0, 1)
    # gentle filmic S-curve on all channels
    def scurve(v):
        return np.clip(v + 0.055 * np.sin(np.pi * (v - 0.5)) * (0.5 - np.abs(v - 0.5)) * 2.2, 0, 1)
    return [(scurve(c) * 255).astype(np.uint8) for c in (r, g, b)]


LUTS = build_grade_luts()


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx ** 2 * 0.85 + ny ** 2 * 0.62)
    a = np.clip((r - 0.42) / 1.05, 0, 1) ** 1.7
    a = (a * 150).astype(np.uint8)
    black = Image.new("RGBA", (W, H), (4, 2, 0, 0))
    black.putalpha(Image.fromarray(a, "L"))
    return black


VIG = vignette()


def grain_tiles(n=4, sigma=4.2):
    rng = np.random.default_rng(11)
    tiles = []
    for _ in range(n):
        arr = np.stack([np.clip(128 + rng.normal(0, sigma, (H, W)), 0, 255) for _ in range(3)], -1)
        tiles.append(Image.fromarray(arr.astype(np.uint8), "RGB"))
    return tiles


GRAIN = grain_tiles()


# --------------------------------------------------------------- smoke
def fbm(shape, octaves=5, seed=0):
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, dtype=np.float32)
    amp = 1.0
    for o in range(octaves):
        h = max(2, shape[0] // (2 ** (octaves - o)))
        w = max(2, shape[1] // (2 ** (octaves - o)))
        base = rng.random((h, w)).astype(np.float32)
        up = np.array(Image.fromarray((base * 255).astype(np.uint8), "L").resize(
            (shape[1], shape[0]), Image.BICUBIC), dtype=np.float32) / 255.0
        out += up * amp
        amp *= 0.52
    out -= out.min()
    out /= out.max() + 1e-9
    return out


def smoke_sprites(n=8, seed0=100):
    sprites = []
    for i in range(n):
        sh, sw = 640, 480
        f = fbm((sh, sw), 3, seed0 + i * 13)
        f = np.array(Image.fromarray((f * 255).astype(np.uint8), "L")
                     .filter(ImageFilter.GaussianBlur(26)), dtype=np.float32) / 255.0
        yy = np.linspace(-1, 1, sh)[:, None]
        xx = np.linspace(-1, 1, sw)[None, :]
        radial = np.clip(1.0 - np.sqrt((xx * 0.9) ** 2 + (yy * 0.62) ** 2), 0, 1) ** 1.5
        a = np.clip(f * 1.9 - 0.30, 0, 1) ** 1.1 * radial
        a = (a * 255).astype(np.uint8)
        img = Image.new("RGBA", (sw, sh), (255, 249, 238, 0))
        img.putalpha(Image.fromarray(a, "L"))
        sprites.append(img.filter(ImageFilter.GaussianBlur(9)))
    return sprites


SMOKE = smoke_sprites()

PLUMES = [
    # x, y_base, rise, period, phase, scale, alpha, drift
    (0.33, 1.02, 0.46, 5.2, 0.00, 1.10, 30, 0.03),
    (0.47, 1.05, 0.58, 6.1, 1.70, 0.92, 26, -0.02),
    (0.68, 1.04, 0.52, 5.6, 3.10, 1.00, 27, 0.02),
    (0.84, 1.06, 0.40, 6.8, 0.90, 0.80, 20, -0.03),
]


def smoke_layer(t, intensity=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, (x, yb, rise, per, ph, sc, al, dr) in enumerate(PLUMES):
        u = ((t + ph) % per) / per
        y = yb - u * rise
        a = (math.sin(math.pi * u) ** 1.25) * al * intensity
        if a < 1:
            continue
        sprite = SMOKE[(i + int(t * 2.0)) % len(SMOKE)]
        s = sc * (0.75 + 0.55 * u)
        w = int(sprite.width * s)
        h = int(sprite.height * s)
        spr = sprite.resize((max(8, w), max(8, h)), Image.BILINEAR)
        if a < 254:
            spr = spr.copy()
            spr.putalpha(spr.getchannel("A").point(lambda v, a=a: int(v * a / 255.0)))
        px = int((x + math.sin(2 * math.pi * u * 0.8) * 0.02 + dr * u) * W - spr.width / 2)
        py = int(y * H - spr.height / 2)
        lay.alpha_composite(spr, (px, py)) if 0 <= px <= W and 0 <= py <= H else lay.paste(
            spr, (px, py), spr)
    return lay


# --------------------------------------------------------------- captions
def wrap_fa(text, font, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(fa(trial)) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_text_block(text, font, max_w, fill, stroke=None, stroke_w=0,
                      line_gap=1.38, shadow=(0, 0, 0, 190), shadow_blur=9, shadow_dy=5):
    lines = wrap_fa(text, font, max_w)
    lh = int(font.size * line_gap)
    pad = 40
    widths = [font.getlength(fa(l)) for l in lines]
    tw = int(max(widths)) + pad * 2
    th = lh * len(lines) + pad * 2
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        shown = fa(l)
        w = font.getlength(shown)
        x = (tw - w) / 2
        y = pad + i * lh
        d.text((x, y), shown, font=font, fill=fill, stroke_width=stroke_w,
               stroke_fill=stroke, anchor="la")
    if shadow:
        sh = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text  # noqa
        # build shadow from alpha of the text layer
        alpha = img.getchannel("A").filter(ImageFilter.GaussianBlur(shadow_blur))
        sh = Image.new("RGBA", (tw, th), shadow)
        sh.putalpha(alpha.point(lambda v: int(v * shadow[3] / 255.0)))
        out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        out.alpha_composite(sh, (0, shadow_dy))
        out.alpha_composite(img)
        return out
    return img


CAPTION_Y = H - 470          # baseline anchor (text block bottom)
CAP_W = W - 150

caps = []
for c in TL["captions"]:
    img = render_text_block(c["text"], FONT_CAP, CAP_W, (255, 255, 255, 255),
                            stroke=(28, 12, 4, 210), stroke_w=6,
                            shadow=(0, 0, 0, 205), shadow_blur=10, shadow_dy=6)
    caps.append(dict(img=img, t0=c["t0"], t1=c["t1"], who=c.get("who", "")))
# resolve overlaps so only one caption is ever on screen
caps.sort(key=lambda c: c["t0"])
for a, b in zip(caps, caps[1:]):
    if a["t1"] > b["t0"]:
        mid = (a["t1"] + b["t0"]) / 2.0
        a["t1"], b["t0"] = mid, mid

HOOK = render_text_block(TL["hook"]["text"], FONT_HOOK, W - 210, (255, 226, 178, 255),
                         stroke=(46, 18, 0, 220), stroke_w=7,
                         shadow=(0, 0, 0, 215), shadow_blur=14, shadow_dy=8)
HOOK_Y = 250


def paste_caption(frame, cap, t):
    fade_in, fade_out = 0.12, 0.12
    a = 1.0
    if t < cap["t0"] + fade_in:
        a = max(0.0, (t - cap["t0"]) / fade_in)
    if t > cap["t1"] - fade_out:
        a = min(a, max(0.0, (cap["t1"] - t) / fade_out))
    if a <= 0.01:
        return
    img = cap["img"]
    x = (W - img.width) // 2
    y = CAPTION_Y - img.height
    if y + img.height > H - 150:
        y = H - 150 - img.height
    if a < 0.999:
        mask = img.getchannel("A").point(lambda v: int(v * a))
        frame.paste(img, (x, y), mask)
    else:
        frame.paste(img, (x, y), img.getchannel("A"))


# --------------------------------------------------------------- segments
segs = TL["segments"]
for s in segs:
    s["plate"] = plate(s["img"])


def seg_frame(s, t):
    span = max(1e-6, s["t1"] - s["t0"])
    u = smoothstep((t - s["t0"]) / span)
    z = s["z0"] + (s["z1"] - s["z0"]) * u
    cx = s["cx0"] + (s["cx1"] - s["cx0"]) * u
    cy = s["cy0"] + (s["cy1"] - s["cy0"]) * u
    # subtle handheld drift keeps the stills alive
    cx += 0.0026 * math.sin(2 * math.pi * 0.29 * t + 0.7)
    cy += 0.0021 * math.sin(2 * math.pi * 0.24 * t + 2.1)
    cw = PLATE_W / z
    ch = PLATE_H / z
    left = min(max(cx * PLATE_W - cw / 2.0, 0.0), PLATE_W - cw)
    top = min(max(cy * PLATE_H - ch / 2.0, 0.0), PLATE_H - ch)
    return s["plate"].resize((W, H), Image.LANCZOS, box=(left, top, left + cw, top + ch))


def find_seg(t):
    for s in segs:
        if s["t0"] <= t < s["t1"]:
            return s
    return segs[-1]


DISSOLVE = {1: 0.30, 3: 0.24, 6: 0.20}   # segment index -> dissolve seconds


def base_frame(t):
    idx = segs.index(find_seg(t))
    cur = segs[idx]
    fr = seg_frame(cur, t)
    # cross-dissolve in from previous segment
    if idx in DISSOLVE and idx > 0:
        dur = DISSOLVE[idx]
        prev = segs[idx - 1]
        if t < cur["t0"] + dur:
            a = smoothstep((t - cur["t0"]) / dur)
            p = seg_frame(prev, min(t, prev["t1"] - 1e-3))
            fr = Image.blend(p, fr, a)
    return fr


def finish(fr, t, smoke_amt=1.0):
    r, g, b = fr.split()
    fr = Image.merge("RGB", (r.point(LUTS[0]), g.point(LUTS[1]), b.point(LUTS[2])))
    fr = ImageEnhance.Color(fr).enhance(1.05)
    fr = ImageEnhance.Contrast(fr).enhance(1.02)

    # smoke above the plates
    if smoke_amt > 0:
        fr = Image.alpha_composite(fr.convert("RGBA"), smoke_layer(t, smoke_amt)).convert("RGB")

    # captions (under the vignette so they sit in the grade)
    base = fr.convert("RGBA")
    for c in caps:
        if c["t0"] <= t < c["t1"]:
            paste_caption(base, c, t)
            break
    hk = TL["hook"]
    if hk["t0"] <= t < hk["t1"]:
        a = 1.0
        if t < hk["t0"] + 0.25:
            a = (t - hk["t0"]) / 0.25
        if t > hk["t1"] - 0.30:
            a = min(a, (hk["t1"] - t) / 0.30)
        mask = HOOK.getchannel("A").point(lambda v, a=a: int(v * max(0.0, min(1.0, a))))
        base.paste(HOOK, ((W - HOOK.width) // 2, HOOK_Y), mask)

    base = Image.alpha_composite(base, VIG)
    fr = base.convert("RGB")

    # grain
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    ox = int((t * 37) % 61)
    oy = int((t * 53) % 71)
    g = ImageChops.offset(g, ox, oy)
    fr = ImageChops.add(fr, g, 1.0, -128)

    # global fade in / fade out to black
    fi, fo = 0.35, 0.90
    k = 1.0
    if t < fi:
        k = min(k, t / fi)
    if t > TOTAL - fo:
        k = min(k, max(0.0, (TOTAL - t) / fo))
    if k < 0.999:
        fr = ImageEnhance.Brightness(fr).enhance(max(0.0, k))
    return fr


SMOKE_IN = {"shot01_wide.png": 0.55, "shot04_two_gesture.png": 0.85,
            "shot05_tom2_price.png": 0.45, "shot06_laugh.png": 0.8,
            "shot02_tom1.png": 0.0, "shot03_tom2.png": 0.0}


def render_frame(i):
    t = i / FPS
    s = find_seg(t)
    fr = base_frame(t)
    return finish(fr, t, SMOKE_IN.get(s["img"], 0.0))


def main():
    args = sys.argv[1:]
    if args and args[0] == "--still":
        ts = [float(x) for x in args[1:]] or [1.2, 4.0, 9.0, 13.0, 17.0, 25.0, 29.0, 33.0]
        for t in ts:
            render_frame(int(t * FPS)).save(os.path.join(BLD, "still_%05.2f.png" % t))
        print("wrote stills:", ", ".join("%.2f" % t for t in ts))
        return

    out = os.path.join(OUT, "tomato_kebab_reel.mp4")
    audio = os.path.join(BLD, "audio_mix.wav")
    cmd = [FF, "-hide_banner", "-loglevel", "warning", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-i", audio,
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
           "-maxrate", "14M", "-bufsize", "28M",
           "-level", "4.2", "-pix_fmt", "yuv420p", "-g", "60", "-bf", "2",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        proc.stdin.write(render_frame(i).tobytes())
        if i % 60 == 0:
            print("frame %4d/%d  (%.1fs)" % (i, NFRAMES, i / FPS), flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print("ffmpeg exit", rc, "->", out)


if __name__ == "__main__":
    main()
