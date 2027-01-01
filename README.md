# 🍅 دو گوجه، یک کباب — 3D Animated Reel (1080×1920)

A premium vertical comedy short starring two anthropomorphic Persian tomatoes
who brag about how dating a koobideh kebab upgraded their social status — and
their price per kilo.

**Final file:** `reel/tomato_kebab_reel.mp4`
1080×1920 (9:16) · 30 fps · H.264 High · AAC 192 kb/s stereo · ~36 s · Persian (fa-IR) dialogue

---

## What was produced

| Asset | Path | Notes |
|---|---|---|
| Final reel | `reel/tomato_kebab_reel.mp4` | Full HD vertical, Instagram-Reels ready |
| Persian subtitles | `reel/tomato_kebab_reel.fa.srt` | Optional upload file, 11 cues |
| Poster / thumbnail | `reel/poster.jpg` | 1080×1920 frame grab |
| 3D keyframes | `shots/*.png` | 6 rendered stills (A/B/C camera angles) |
| Voice-over | `audio/*.mp3` + `build/speed/*.wav` | 2 Persian voices (TOM / POM) + laughter |
| Audio mix | `build/audio_mix.wav` | Dialogue + ambience + accents, 48 kHz |
| Edit decision list | `build/timeline.json` | Shot timings, camera moves, caption windows |

## Characters

- **TOM** — bigger, round, glossy, green calyx crown, confident big-brother energy.
- **POM** — smaller, plumper, sarcastic little brother, eyebrow permanently cocked.

## Script (Persian, Tehran conversational)

| # | Who | Line |
|---|---|---|
| 1 | TOM | داداش، یادت میاد قبلاً ما رو کسی تحویل نمی‌گرفت؟! |
| 2 | POM | آره والا! از وقتی با کباب و کباب کوبیده نشستیم، کلاً سطح زندگیمون عوض شده! |
| 3 | TOM | دیگه ما گوجه معمولی نیستیم! الان کنار کباب سرو می‌شیم، کلاس کارمون رفته بالا! |
| 4 | POM | قیمت ما هم که دیگه نگو! قبلاً کیلویی حسابمون می‌کردن، الان باید دونه‌ای با احترام بخری! |
| 5 | BOTH | (laughing) — آخرین قیمت: با احترام! |

Hook line on the opening beat: **«دو گوجه، یک کباب، هزار کلاس!»**

## Shot list / cinematography

| Seg | Shot | Content |
|---|---|---|
| A | `shot01_wide` | Establishing two-shot, slow push-in, hook title |
| B | `shot02_tom1` | TOM close-up, line 1 (push-in) |
| C | `shot03_tom2` | POM close-up, laughing, line 2 |
| D | `shot01_wide` | Re-framed two-shot while POM finishes line 2 |
| E1/E2 | `shot04_two_gesture` | TOM boasting toward the kebab platter, two framings |
| F/G | `shot05_tom2_price` | POM's "money" gesture, punch-in on the laugh |
| H | `shot06_laugh` | Both tomatoes crack up, pull-out + fade to black |

Every shot carries a slow push-in or pull-out with a hair of handheld drift,
a soft 0.2–0.3 s dissolve on the big scene changes, animated volumetric smoke
over the grill, filmic grade, vignette and fine grain.

## Audio design

- Two distinct native-sounding Persian voices (TOM / POM) with a pitch-preserving
  +7 % tempo lift so the banter lands punchy.
- Caption timings are derived from the **actual speech** — silence detection finds
  each pause and snaps the Persian caption windows to it.
- Synthesised restaurant bed: room rumble, crowd murmur with slow swells, grill
  sizzle, distant cutlery clinks — auto-ducked 42 % under dialogue.
- Tiny marimba accents on the punchline cuts, soft limiter on the master
  (peak −1 dBFS).

## Rebuild

```bash
pip install imageio-ffmpeg pillow numpy arabic-reshaper python-bidi
python3 build/audio_build.py      # mix + timeline.json
python3 build/make_srt.py         # Persian subtitles
python3 build/render.py           # 1090 frames -> reel/tomato_kebab_reel.mp4
python3 build/render.py --still 4 9 25   # quick frame QA
```

Fonts (SIL OFL): `assets/fonts/Vazirmatn-{Bold,Black,Medium}.ttf`.

## Honest technical note

This is a **cinematic 3D animatic**, not a real-time rigged 3D production.
The characters are AI-rendered 3D stills; the motion comes from multi-plane
camera moves, dissolves, animated atmosphere and graded post — and the Persian
voice-over is not lip-synced to a facial rig, because no offline renderer
(Blender/Unreal) is available in this environment. To upgrade it to true rigged
3D with lip-sync: import the six keyframes as reference, model/rig the two
tomatoes in Blender, drive the mouth with the Persian audio (Rhubarb or
faceit), and relink the same `build/audio_mix.wav` — the edit timings in
`build/timeline.json` can be reused as-is.
