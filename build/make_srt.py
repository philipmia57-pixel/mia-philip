#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export the dialogue captions of build/timeline.json as a Persian .srt."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TL = json.load(open(os.path.join(ROOT, "build", "timeline.json"), encoding="utf-8"))


def tc(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        ms, s = 0, s + 1
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


caps = sorted(TL["captions"], key=lambda c: c["t0"])
for a, b in zip(caps, caps[1:]):
    if a["t1"] > b["t0"]:
        mid = (a["t1"] + b["t0"]) / 2.0
        a["t1"], b["t0"] = mid, mid

lines = []
for i, c in enumerate(caps, 1):
    lines += [str(i), "%s --> %s" % (tc(c["t0"]), tc(c["t1"])), c["text"], ""]

out = os.path.join(ROOT, "reel", "tomato_kebab_reel.fa.srt")
with open(out, "w", encoding="utf-8-sig") as f:
    f.write("\n".join(lines))
print("wrote", out, "(%d cues)" % len(caps))
