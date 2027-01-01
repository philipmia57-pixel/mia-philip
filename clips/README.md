# clips/

AI-generated image-to-video takes go here.

Name them exactly:

    clip01.mp4  -> seg 0  establishing two-shot      (shot01_wide.png)       2.35 s
    clip02.mp4  -> seg 1  TOM close-up, line 1       (shot02_tom1.png)       4.23 s
    clip03.mp4  -> seg 2  POM close-up, line 2       (shot03_tom2.png)       4.44 s
    clip04.mp4  -> seg 3  two-shot, line 2 tail      (shot01_wide.png)       4.52 s
    clip05.mp4  -> seg 4  TOM boasts to kebab        (shot04_two_gesture.png) 3.53 s
    clip06.mp4  -> seg 5  closer reframe             (shot04_two_gesture.png) 3.95 s
    clip07.mp4  -> seg 6  POM money gesture          (shot05_tom2_price.png)  4.19 s
    clip08.mp4  -> seg 7  punch-in on punchline      (shot05_tom2_price.png)  4.14 s
    clip09.mp4  -> seg 8  finale laughter            (shot06_laugh.png)      5.00 s

Prompts: ../prompts/vidogrid_prompts.md
Missing slots fall back to the original 3D keyframes, so a partial set still renders.

Then run:  python3 build/ingest_clips.py
