#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
True-3D renderer for "دو گوجه، یک کباب" — a real path-traced scene built from
scratch with Mitsuba 3 (offline, CPU), no external AI service.

Everything is procedural: meshes are Mitsuba primitives (spheres/ellipsoids,
rectangles, disks), textures are generated as PNG maps (tomato pores, walnut
grain, turquoise Persian tile, charred kebab, saffron rice), the two tomato
characters have eyes, eyebrows, a mouth cavity with teeth and tongue, a calyx
crown and tiny arms — and the mouth + eyebrows are driven by the envelope of the
actual Persian voice-over, so the characters visibly talk in sync with the audio.

  python3 build/scene3d.py --still 0.5 2.0          # quick look frames
  python3 build/scene3d.py --video 5.0 --fps 30     # renders the demo shot
"""
import argparse
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import mitsuba as mi

mi.set_variant("scalar_rgb")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLD = os.path.join(ROOT, "build")
TEX = os.path.join(BLD, "tex")
OUT = os.path.join(ROOT, "reel")
os.makedirs(TEX, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

TWO_PI = 2.0 * math.pi


# ------------------------------------------------------------------ textures
def _noise(h, w, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.random((h, w)).astype(np.float32)
    return n


def _fbm(h, w, octaves=4, seed=0):
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    for o in range(octaves):
        hh = max(2, h >> (octaves - o - 1))
        ww = max(2, w >> (octaves - o - 1))
        base = _noise(hh, ww, seed + o * 17)
        up = np.array(Image.fromarray((base * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                      np.float32) / 255.0
        out += up * amp
        amp *= 0.5
    out -= out.min()
    out /= out.max() + 1e-9
    return out


def make_textures():
    """Procedural texture maps written next to the scene."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = xx / S, yy / S

    # --- tomato skin: deep red with fine pore speckle and faint radial streaks
    f = _fbm(S, S, 5, 3)
    speck = (_noise(S, S, 9) > 0.985).astype(np.float32)
    speck = np.array(Image.fromarray((speck * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
    streak = 1.0 + 0.06 * np.sin(v * 90 + f * 6)
    base = np.stack([0.62 * (0.86 + 0.2 * f) * streak,
                     0.055 * (0.8 + 0.5 * f),
                     0.04 * (0.8 + 0.6 * f)], -1)
    base += (speck[..., None] * np.array([0.10, 0.02, 0.02]))
    Image.fromarray(np.clip(base, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "tomato.png"))

    # --- walnut table grain
    grain = np.sin((v * 26 + f * 3.4) * math.pi) * 0.5 + 0.5
    knots = np.clip(1.0 - np.abs(np.sin(u * 7 + f * 4)) * 0.3, 0, 1)
    w2 = np.stack([0.20 + 0.10 * grain * knots, 0.12 + 0.065 * grain * knots,
                   0.07 + 0.04 * grain * knots], -1)
    Image.fromarray(np.clip(w2, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "wood.png"))

    # --- turquoise Persian tile wall
    tile = np.zeros((S, S, 3), np.float32)
    tile[..., 0], tile[..., 1], tile[..., 2] = 0.035, 0.20, 0.21
    cell = np.sin(u * math.pi * 8) * np.sin(v * math.pi * 8)
    grout = (np.abs(cell) > 0.86).astype(np.float32)
    star = ((np.abs(np.sin(u * math.pi * 8)) < 0.16) & (np.abs(np.sin(v * math.pi * 8)) < 0.16)).astype(np.float32)
    tile += grout[..., None] * np.array([0.10, 0.22, 0.22])
    tile += star[..., None] * np.array([0.16, 0.10, 0.02])
    tile *= (0.85 + 0.3 * f)[..., None]
    Image.fromarray(np.clip(tile, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "tile.png"))

    # --- charred kebab
    ch = _fbm(S, S, 4, 21)
    stripe = (np.sin(v * math.pi * 44) * 0.5 + 0.5) ** 0.6
    kb = np.stack([0.10 + 0.16 * ch * stripe + 0.03,
                   0.045 + 0.075 * ch * stripe,
                   0.02 + 0.03 * ch * stripe], -1)
    Image.fromarray(np.clip(kb, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "kebab.png"))

    # --- saffron rice
    rn = _fbm(S, S, 4, 33)
    rice = np.stack([0.78 + 0.18 * rn, 0.70 + 0.16 * rn, 0.48 + 0.12 * rn], -1)
    gold = (rn > 0.62)[..., None] * np.array([0.16, 0.10, -0.06])
    rice = np.clip(rice + gold, 0, 1)
    Image.fromarray(np.clip(rice, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "rice.png"))

    # --- bread
    bn = _fbm(S, S, 4, 47)
    spots = (_noise(S, S, 51) > 0.93).astype(np.float32)
    spots = np.array(Image.fromarray((spots * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(4)), np.float32) / 255.0
    br = np.stack([0.62 + 0.22 * bn, 0.42 + 0.18 * bn, 0.20 + 0.12 * bn], -1)
    br -= spots[..., None] * np.array([0.26, 0.20, 0.10])
    Image.fromarray(np.clip(br, 0, 1).__mul__(255).astype(np.uint8)).save(os.path.join(TEX, "bread.png"))


def bmp(name, tau=1.0):
    return {"type": "bitmap", "filename": os.path.join(TEX, name + ".png"),
            "filter_type": "bilinear", "wrap_mode": "repeat", "raw": False,
            "to_uv": T.scale([tau, tau, 1.0])}


# ------------------------------------------------------------------ audio env
def load_env(path, fps, n_frames, t0=0.0):
    with wave.open(path) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    hop = int(sr / fps * 2)
    env = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)])
    env = env / (np.percentile(env, 96) + 1e-6)
    env = np.clip(env, 0, 1.35)
    # smooth so the mouth doesn't jitter
    k = np.ones(3) / 3.0
    env = np.convolve(env, k, mode="same")
    idx = (np.arange(n_frames) + int(t0 * fps)) // 2
    idx = np.clip(idx, 0, len(env) - 1)
    return env[idx]


# ------------------------------------------------------------------ helpers
T = mi.ScalarTransform4f


def sph(center, radius, bsdf, scale=(1, 1, 1), rot=None):
    tr = T.translate(center)
    if rot:
        axis, ang = (rot[1], rot[2]) if len(rot) == 3 else (rot[0], rot[1])
        tr = tr.rotate([float(a) for a in axis], float(ang))
    tr = tr.scale(scale)
    return {"type": "sphere", "to_world": tr, "bsdf": bsdf,
            "center": [0, 0, 0], "radius": radius}


def plastic(color, alpha=0.2, spec=None):
    d = {"type": "roughplastic", "distribution": "ggx", "alpha": alpha,
         "diffuse_reflectance": {"type": "rgb", "value": color}}
    if spec:
        d["specular_reflectance"] = {"type": "rgb", "value": spec}
    return d


def diff(color):
    return {"type": "diffuse", "reflectance": {"type": "rgb", "value": color}}


def bitmap_mat(name, alpha=0.25, tau=1.0):
    return {"type": "roughplastic", "distribution": "ggx", "alpha": alpha,
            "diffuse_reflectance": bmp(name, tau)}


def metal(material="Cu", alpha=0.18):
    return {"type": "roughconductor", "distribution": "ggx", "alpha": alpha,
            "material": material}


MAT = dict(
    tomato=bitmap_mat("tomato", 0.13, 3.0),
    tomato2=bitmap_mat("tomato", 0.16, 2.4),
    table=bitmap_mat("wood", 0.32, 2.0),
    tile=diff((0.05, 0.05, 0.05)),
    tilemap=bitmap_mat("tile", 0.30, 4.0),
    kebab=bitmap_mat("kebab", 0.30, 3.0),
    rice=bitmap_mat("rice", 0.42, 6.0),
    bread=bitmap_mat("bread", 0.55, 3.0),
    green=plastic([0.10, 0.26, 0.06], 0.30),
    darkgreen=plastic([0.05, 0.15, 0.03], 0.28),
    eye_white=plastic([0.92, 0.90, 0.86], 0.06),
    iris=plastic([0.30, 0.16, 0.05], 0.05),
    pupil=diff((0.01, 0.01, 0.01)),
    brow=plastic([0.05, 0.035, 0.02], 0.35),
    mouth=diff((0.09, 0.012, 0.010)),
    teeth=plastic([0.94, 0.92, 0.86], 0.12),
    tongue=plastic([0.52, 0.10, 0.12], 0.18),
    copper=metal("Cu", 0.22),
    brass=metal("Au", 0.18),
    onion=plastic([0.86, 0.80, 0.88], 0.30),
    herb=plastic([0.12, 0.34, 0.10], 0.35),
    doogh=plastic([0.88, 0.88, 0.82], 0.10),
    glass={"type": "dielectric", "int_ior": 1.5, "ext_ior": 1.0},
    wall=diff((0.06, 0.05, 0.045)),
)


# ------------------------------------------------------------------ character
def tomato(name, c, r, mouth_open, brow_lift, blink, arm_phase, mat, look=0.0):
    """One tomato character: body, calyx, eyes, brows, mouth, arms."""
    out = {}
    cx, cy, cz = c

    # body (slightly squashed sphere reads more like a real tomato)
    out[name + "_body"] = sph(c, r, mat, scale=(1.06, 1.0, 0.94))

    # calyx crown: five leaves + stem
    for i in range(5):
        ang = i * (360 / 5) + 12
        out["%s_leaf%d" % (name, i)] = sph(
            (cx + 0.10 * r * math.cos(math.radians(ang)),
             cy + 0.10 * r * math.sin(math.radians(ang)),
             cz + 0.90 * r),
            r * 0.34, MAT["green"],
            scale=(0.28, 0.95, 0.10), rot=(0, [0, 0, 1], ang))
    out[name + "_stem"] = sph((cx, cy, cz + 1.02 * r), r * 0.20, MAT["darkgreen"],
                              scale=(0.22, 0.22, 1.05))

    # eyes: white ball + iris + pupil + tiny catch-light sphere
    for s, side in ((-1, "l"), (1, "r")):
        ex = cx + s * 0.30 * r + look * 0.03 * r
        ey = cy - 0.86 * r
        ez = cz + 0.20 * r
        out["%s_eye_%s" % (name, side)] = sph((ex, ey, ez), r * 0.215, MAT["eye_white"],
                                              scale=(1.0, 0.92, 1.0))
        out["%s_iris_%s" % (name, side)] = sph((ex + look * 0.02 * r, ey - 0.145 * r, ez - 0.005 * r),
                                                r * 0.108, MAT["iris"], scale=(1, 0.5, 1))
        out["%s_pupil_%s" % (name, side)] = sph((ex + look * 0.02 * r, ey - 0.175 * r, ez - 0.005 * r),
                                                 r * 0.052, MAT["pupil"], scale=(1, 0.5, 1))
        # eyelid: a skin-coloured cap that swings down when blinking
        lid = max(0.0, blink)
        if lid > 0.02:
            out["%s_lid_%s" % (name, side)] = sph((ex, ey + 0.02 * r, ez + (0.20 - 0.34 * lid) * r),
                                                   r * 0.225, mat, scale=(1.02, 0.9, 1.0))
        # eyebrow
        out["%s_brow_%s" % (name, side)] = sph(
            (ex, ey - 0.05 * r, ez + (0.30 + 0.09 * brow_lift) * r),
            r * 0.13, MAT["brow"], scale=(1.15, 0.40, 0.26),
            rot=(0, [0, 1, 0], -s * 12))

    # mouth: cavity + teeth + tongue (aperture driven by the audio envelope)
    mz = cz - 0.30 * r
    my = cy - 0.95 * r
    mw, mh, md = 0.30 * r, (0.04 + 0.20 * mouth_open) * r, 0.12 * r
    out[name + "_mouth"] = sph((cx, my, mz), 1.0, MAT["mouth"], scale=(mw, md, mh))
    if mouth_open > 0.12:
        out[name + "_teeth"] = sph((cx, my - 0.02 * r, mz + mh * 0.72), 1.0, MAT["teeth"],
                                   scale=(mw * 0.82, md * 0.75, mh * 0.22))
    if mouth_open > 0.30:
        out[name + "_tongue"] = sph((cx, my - 0.01 * r, mz - mh * 0.30), 1.0, MAT["tongue"],
                                    scale=(mw * 0.55, md * 0.70, mh * 0.24))

    # little arms: upper ellipsoid + hand
    for s, side in ((-1, "l"), (1, "r")):
        swing = 0.12 * math.sin(arm_phase + (0 if s < 0 else 1.4))
        out["%s_arm_%s" % (name, side)] = sph(
            (cx + s * 0.98 * r, cy - 0.10 * r, cz - 0.28 * r + swing * r),
            r * 0.32, mat, scale=(0.60, 0.55, 1.05),
            rot=(0, [0, 1, 0], -s * (18 + 10 * swing)))
        out["%s_hand_%s" % (name, side)] = sph(
            (cx + s * 1.18 * r, cy - 0.22 * r, cz - 0.60 * r + swing * 1.4 * r),
            r * 0.19, mat, scale=(1.0, 0.85, 1.15),
            rot=(0, [0, 1, 0], -s * (18 + 10 * swing)))
    return out


# ------------------------------------------------------------------ scene
def scene_dict(t, cam_t=0.0, env_tom=0.0, env_pom=0.0):
    """Full scene for time t (seconds) of the demo shot."""
    u = cam_t                                     # 0..1 camera move
    cam_y = -6.70 + 0.60 * u
    cam_z = 2.78 + 0.06 * u
    focus = 6.20 - 0.40 * u
    breathe = 0.006 * math.sin(TWO_PI * 0.45 * t)
    blink_p = (t * 1.7) % 1.0                     # blink twice a second-ish
    blink = 1.0 if blink_p < 0.055 else 0.0
    blink2 = 1.0 if (t * 1.7 + 0.5) % 1.0 < 0.05 else 0.0

    d = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 5,
                       "rr_depth": 2},
        "sensor": {
            "type": "thinlens", "fov": 40.5, "fov_axis": "y",
            "to_world": T.look_at(origin=[0, cam_y, cam_z], target=[0, -0.15, 1.34 - 0.02 * u], up=[0, 0, 1]),
            "aperture_radius": 0.085, "focus_distance": focus,
            "film": {"type": "hdrfilm", "width": 810, "height": 1440,
                     "pixel_format": "rgb", "component_format": "float32",
                     "rfilter": {"type": "gaussian", "stddev": 0.62},
                     "sample_border": False},
            "sampler": {"type": "independent", "sample_count": 12},
        },
        # ---- room
        "table": {"type": "rectangle",
                  "to_world": T.translate([0, 0, 0.98]).scale([7, 7, 1]),
                  "bsdf": MAT["table"]},
        "wall": {"type": "rectangle",
                 "to_world": T.translate([0, 5.0, 2.2]).rotate([1, 0, 0], 90).scale([8, 5, 1]),
                 "bsdf": {"type": "roughplastic", "distribution": "ggx", "alpha": 0.3,
                          "diffuse_reflectance": bmp("tile", 4.0)}},
        "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.028, 0.025, 0.03]}},
        # ---- practicals / lanterns (they become soft bokeh balls through the thin lens)
        "key": {"type": "rectangle",
                "to_world": T.translate([-1.9, -2.3, 3.1]).rotate([1, 0, 0], 180).rotate([0, 0, 1], 28).scale([2.3, 2.3, 1]),
                "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [34, 22, 12]}}},
        "kick": {"type": "rectangle",
                 "to_world": T.translate([2.1, -1.6, 2.2]).rotate([1, 0, 0], 180).rotate([0, 0, 1], -35).scale([1.2, 1.2, 1]),
                 "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [9, 8, 7]}}},
        "rim": {"type": "rectangle",
                "to_world": T.translate([2.6, 1.2, 2.9]).rotate([1, 0, 0], 180).rotate([0, 0, 1], -140).scale([1.5, 1.5, 1]),
                "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [15, 19, 26]}}},
    }
    d["fill"] = {"type": "rectangle",
                 "to_world": T.translate([0.1, -1.4, 3.5]).rotate([1, 0, 0], 180).scale([2.6, 2.6, 1]),
                 "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [6.5, 5.0, 3.4]}}}
    d["food_light"] = {"type": "rectangle",
                       "to_world": T.translate([0.05, -0.95, 2.55]).rotate([1, 0, 0], 180).scale([0.9, 0.9, 1]),
                       "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [26, 18, 10]}}}
    for i, (lx, lz, ls, pw) in enumerate([(-1.55, 2.75, 0.13, 17), (-0.55, 3.05, 0.10, 12),
                                          (1.35, 2.85, 0.12, 15), (2.15, 3.15, 0.085, 9)]):
        d["lantern%d" % i] = {"type": "sphere",
                              "center": [lx, 2.55, lz], "radius": ls,
                              "emitter": {"type": "area",
                                          "radiance": {"type": "rgb",
                                                       "value": [pw, pw * 0.66, pw * 0.34]}}}
        d["lantern%d_ring" % i] = sph((lx, 2.55, lz + ls * 1.25), ls * 0.35, MAT["brass"],
                                      scale=(1.0, 1.0, 0.5))

    # ---- plate + food
    d["plate"] = {"type": "disk",
                  "to_world": T.translate([0.05, -0.95, 1.005]).scale([0.88, 0.88, 1]),
                  "bsdf": MAT["copper"]}
    d["plate_rim"] = {"type": "disk",
                      "to_world": T.translate([0.05, -0.95, 1.020]).scale([0.76, 0.76, 1]),
                      "bsdf": MAT["copper"]}
    # rice mound
    d["rice"] = sph((0.05, -0.90, 1.02), 1.0, MAT["rice"], scale=(0.64, 0.32, 0.09))
    d["rice2"] = sph((-0.35, -1.05, 1.03), 1.0, MAT["rice"], scale=(0.40, 0.30, 0.09))
    # kebab: two long charred logs
    for i, kx in enumerate((-0.18, 0.28)):
        d["kebab%d" % i] = sph((kx, -1.02, 1.10), 1.0, MAT["kebab"],
                               scale=(0.44, 0.095, 0.062), rot=(0, [0, 1, 0], -8 + i * 3))
    # grilled tomatoes
    for i, (gx, gy) in enumerate(((0.42, -0.92), (0.50, -1.06))):
        d["grilled%d" % i] = sph((gx, gy, 1.055), 0.105, plastic([0.30, 0.07, 0.03], 0.42),
                                 scale=(1.0, 1.0, 0.72))
    # bread + herbs + onion + doogh
    d["bread"] = sph((-1.02, -1.05, 1.02), 1.0, MAT["bread"], scale=(0.42, 0.30, 0.045),
                     rot=(0, [0, 1, 0], 18))
    for i in range(7):
        a = i * (360 / 7)
        d["herb%d" % i] = sph((-0.88 + 0.10 * math.cos(math.radians(a)),
                               -1.18 + 0.09 * math.sin(math.radians(a)), 1.06),
                              0.055, MAT["herb"], scale=(1.5, 0.7, 0.25),
                              rot=(0, [0, 0, 1], a * 1.7))
    for i in range(4):
        d["onion%d" % i] = sph((-0.42 + 0.05 * i, -0.95 + 0.04 * i, 1.035), 0.075,
                               MAT["onion"], scale=(1.0, 1.0, 0.16),
                               rot=(0, [0, 0, 1], 12 * i))
    d["doogh"] = sph((1.22, -1.10, 1.10), 0.13, MAT["doogh"], scale=(1.0, 1.0, 1.25))
    d["sumac"] = sph((0.95, -1.30, 1.03), 0.075, plastic([0.42, 0.10, 0.10], 0.5),
                     scale=(1.0, 1.0, 0.45))

    # ---- the two tomato characters
    d.update(tomato("tom", (-0.62, -0.05, 1.52 + breathe), 0.50,
                    mouth_open=env_tom, brow_lift=env_tom, blink=blink,
                    arm_phase=t * 2.1, mat=MAT["tomato"], look=-0.4))
    d.update(tomato("pom", (0.60, 0.10, 1.44 - breathe), 0.435,
                    mouth_open=env_pom, brow_lift=env_pom * 0.7, blink=blink2,
                    arm_phase=t * 1.7 + 2.0, mat=MAT["tomato2"], look=0.35))
    return d


# ------------------------------------------------------------------ render
def render_frame(t, cam_t, env_tom, env_pom, w=810, h=1440, spp=12):
    sc = mi.load_dict(scene_dict(t, cam_t, env_tom, env_pom))
    # patch resolution / sampling without rebuilding the dict
    film = sc.sensors()[0].film()
    film.set_size(mi.ScalarPoint2i(w, h))
    img = mi.render(sc, spp=spp)
    arr = np.array(img, dtype=np.float32)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    arr = np.clip(arr, 0, 5.0)
    # filmic-ish tonemap + warm grade (keeps the highlights from clipping)
    arr = arr * 1.25 / (1.0 + arr * 0.50)
    arr = np.power(np.clip(arr, 0, 1), 1 / 2.2)
    arr *= np.array([1.02, 0.995, 0.955], np.float32)
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", nargs="*", type=float)
    ap.add_argument("--video", type=float, default=0.0, help="duration in seconds")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--w", type=int, default=810)
    ap.add_argument("--h", type=int, default=1440)
    ap.add_argument("--spp", type=int, default=12)
    ap.add_argument("--audio", default=os.path.join(BLD, "speed", "tom1.wav"))
    ap.add_argument("--out", default="scene3d_demo.mp4")
    a = ap.parse_args()

    if not os.path.exists(os.path.join(TEX, "tomato.png")):
        make_textures()

    if a.still is not None:
        for t in (a.still or [0.5, 2.0]):
            img = render_frame(t, t / 4.2, 0.7 if 0.6 < t < 3.0 else 0.05, 0.05,
                               w=a.w, h=a.h, spp=a.spp)
            p = os.path.join(BLD, "s3d_still_%05.2f.png" % t)
            img.save(p)
            print("wrote", p)
        return

    n = int(a.video * a.fps)
    env = load_env(a.audio, a.fps, n)
    out = os.path.join(OUT, a.out)
    import imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [FF, "-hide_banner", "-loglevel", "warning", "-y", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", "%dx%d" % (a.w, a.h), "-r", str(a.fps), "-i", "-",
           "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "slow",
           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / a.fps
        img = render_frame(t, min(1.0, i / max(1, n - 1)), float(env[i]), 0.05,
                           w=a.w, h=a.h, spp=a.spp)
        proc.stdin.write(img.tobytes())
        if i % 10 == 0:
            print("frame %d/%d  t=%.2fs" % (i, n, t), flush=True)
    proc.stdin.close()
    print("ffmpeg exit", proc.wait(), "->", out)


if __name__ == "__main__":
    main()
