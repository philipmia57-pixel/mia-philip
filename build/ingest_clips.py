#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assemble AI-generated image-to-video clips (VidoGrid / Veo / Kling / Runway ...)
into the final reel, re-using the finished Persian audio, captions, grade and
atmosphere from build/render.py.

Drop clips in ./clips/ named clip01.mp4 ... clip09.mp4 (missing ones fall back to
the original 3D keyframes), then:

    python3 build/ingest_clips.py            # full render
    python3 build/ingest_clips.py --probe    # report what was found, no render
    python3 build/ingest_clips.py --test 6 9 # render only 6s..9s (QA)

Output: reel/tomato_kebab_reel_ai_video.mp4
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R                     # reuse timeline, plates, grade, captions, smoke
from PIL import Image
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
CLIPS = os.path.join(R.ROOT, "clips")
FRAMES = os.path.join(R.BLD, "clipframes")

# one clip slot per segment, in edit order
SLOTS = ["clip01.mp4", "clip02.mp4", "clip03.mp4", "clip04.mp4", "clip05.mp4",
         "clip06.mp4", "clip07.mp4", "clip08.mp4", "clip09.mp4"]

frames_cache = {}      # seg index -> [frame paths]


def slot_for(i):
    return SLOTS[i] if i < len(SLOTS) else None


def extract(i, path, target_dur):
    """Decode a clip to 1080x1920@30 fps JPEG frames, retimed to fit the slot."""
    out = os.path.join(FRAMES, "seg%02d" % i)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))

    # clip duration via ffprobe-less trick: decode audio-less stream & count is slow,
    # so ask ffmpeg for the duration string
    p = subprocess.run([FF, "-hide_banner", "-i", path], capture_output=True, text=True)
    dur = None
    for line in p.stderr.splitlines():
        if "Duration:" in line:
            hh, mm, ss = line.split("Duration:")[1].split(",")[0].strip().split(":")
            dur = int(hh) * 3600 + int(mm) * 60 + float(ss)
            break
    if not dur:
        raise RuntimeError("could not read duration of %s" % path)

    # slow the clip down if it is shorter than the slot (max 1.6x), never speed up
    factor = 1.0
    if dur < target_dur * 0.98:
        factor = min(1.6, target_dur / dur)
    vf = ("setpts=PTS*%.5f," % factor if factor > 1.0 else "")
    vf += ("fps=%d,scale=%d:%d:force_original_aspect_ratio=increase,"
           "crop=%d:%d" % (R.FPS, R.W, R.H, R.W, R.H))
    cmd = [FF, "-hide_banner", "-loglevel", "error", "-y", "-i", path,
           "-an", "-vf", vf, "-q:v", "2", os.path.join(out, "f_%05d.jpg")]
    subprocess.run(cmd, check=True)
    frs = sorted(os.path.join(out, f) for f in os.listdir(out))
    frames_cache[i] = frs
    print("  seg%02d <- %-12s %.2fs -> %d frames (retime x%.2f)" %
          (i, os.path.basename(path), dur, len(frs), factor))
    return len(frs)


def probe():
    print("slot        file            status")
    found = 0
    for i, seg in enumerate(R.segs):
        name = slot_for(i)
        p = os.path.join(CLIPS, name) if name else None
        ok = bool(p and os.path.exists(p))
        found += ok
        print("  seg%02d   %-14s %s" % (i, name or "-", "clip" if ok else "fallback: keyframe"))
        if ok:
            target = seg["t1"] - seg["t0"]
            extract(i, p, target)
    print("\n%d/%d slots have AI clips" % (found, len(R.segs)))
    return found


def clip_frame(i, t):
    seg = R.segs[i]
    frs = frames_cache.get(i)
    if not frs:
        return R.seg_frame(seg, t)
    j = int(round((t - seg["t0"]) * R.FPS))
    j = max(0, min(len(frs) - 1, j))
    return Image.open(frs[j]).convert("RGB")


def base_frame(t):
    idx = R.segs.index(R.find_seg(t))
    cur = R.segs[idx]
    fr = clip_frame(idx, t)
    if idx in R.DISSOLVE and idx > 0:
        dur = R.DISSOLVE[idx]
        if t < cur["t0"] + dur:
            a = R.smoothstep((t - cur["t0"]) / dur)
            p = clip_frame(idx - 1, min(t, R.segs[idx - 1]["t1"] - 1e-3))
            fr = Image.blend(p, fr, a)
    return fr


# clips already contain their own steam, so keep the synthetic haze gentle
def smoke_for(i):
    return 0.30 if i in frames_cache else R.SMOKE_IN.get(R.segs[i]["img"], 0.0)


def render_range(t0=None, t1=None, out_name="tomato_kebab_reel_ai_video.mp4", audio=True):
    f0 = 0 if t0 is None else int(round(t0 * R.FPS))
    f1 = R.NFRAMES if t1 is None else int(round(t1 * R.FPS))
    out = os.path.join(R.OUT, out_name)
    os.makedirs(R.OUT, exist_ok=True)
    cmd = [FF, "-hide_banner", "-loglevel", "warning", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (R.W, R.H),
           "-r", str(R.FPS), "-i", "-"]
    if audio:
        cmd += ["-i", os.path.join(R.BLD, "audio_mix.wav"),
                "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
            "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-g", "60", "-bf", "2",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-movflags", "+faststart"]
    if audio:
        cmd += ["-shortest"]
    cmd += [out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(f0, f1):
        t = i / R.FPS
        idx = R.segs.index(R.find_seg(t))
        proc.stdin.write(R.finish(base_frame(t), t, smoke_for(idx)).tobytes())
        if (i - f0) % 60 == 0:
            print("  frame %4d/%d" % (i - f0, f1 - f0), flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print("ffmpeg exit", rc, "->", out)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--probe" in args:
        probe()
    elif "--test" in args:
        k = args.index("--test")
        a, b = float(args[k + 1]), float(args[k + 2])
        probe()
        render_range(a, b, out_name="_ai_video_test.mp4", audio=False)
    else:
        n = probe()
        if n == 0:
            print("\nهیچ کلیپی در clips/ پیدا نشد — اول کلیپها را از VidoGrid دانلود کن "
                  "(prompts/vidogrid_prompts.md).")
            sys.exit(1)
        render_range()
