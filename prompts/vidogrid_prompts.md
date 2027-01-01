# VidoGrid shot prompts — «دو گوجه، یک کباب»  ·  image-to-video 9:16

پلن رایگان VidoGrid با **Veo 3.1 Fast / Lite**، حالت **Image-to-video**، نسبت **9:16**، رزولوشن **1080p**.
هر کیفریم از پوشه `shots/` را آپلود کن و پرامپت همان شات را بچسبان.

**نکته مهم درباره صدا:** صدای تولیدی مدل را لازم نداریم — دیالوگ فارسی من از قبل ضبط و میکس شده است. اگر گزینهی
audio/sound هست، **خاموشش کن** (یا بعداً خروجی را بیصدا کن). من صدای کلیپها را در مونتاژ حذف میکنم.

**حرکت لب:** در پرامپتها نوشتهام «mouth moves as if speaking» تا دهان در حال حرف زدن باشد. لیپسینک دقیق با فارسی
از این مدلها درنمیآید؛ چون دیالوگ سریع و کمدی است، حرکت طبیعی دهان در سرعت ریلز کاملاً باورپذیر میشود.

---

## جدول شاتها (نام فایل خروجی را دقیقاً همین بگذار)

| کلیپ | کیفریم ورودی | مدت لازم در تدوین | مدت پیشنهادی تولید | محتوا |
|---|---|---|---|---|
| `clip01.mp4` | `shot01_wide.png` | ۲.۳۵ ثانیه | ۴s | نمای معرف دو-نفره |
| `clip02.mp4` | `shot02_tom1.png` | ۴.۲۳ ثانیه | ۶s | کلوزآپ تام، دیالوگ ۱ |
| `clip03.mp4` | `shot03_tom2.png` | ۴.۴۴ ثانیه | ۶s | کلوزآپ پام، دیالوگ ۲ |
| `clip04.mp4` | `shot01_wide.png` | ۴.۵۲ ثانیه | ۶s | دو-نفره، ادامه دیالوگ ۲ |
| `clip05.mp4` | `shot04_two_gesture.png` | ۳.۵۳ ثانیه | ۴–۶s | تام به کباب اشاره میکند |
| `clip06.mp4` | `shot04_two_gesture.png` | ۳.۹۵ ثانیه | ۴–۶s | همان، کادر نزدیکتر |
| `clip07.mp4` | `shot05_tom2_price.png` | ۴.۱۹ ثانیه | ۶s | حرکت «پول» پام |
| `clip08.mp4` | `shot05_tom2_price.png` | ۴.۱۴ ثانیه | ۴–۶s | همان، پانچ-این |
| `clip09.mp4` | `shot06_laugh.png` | ۵.۰۰ ثانیه | ۸s | فینال، قهقهه هر دو |

اگر وقت/کردیت کم داری، فقط **clip01, clip02, clip03, clip05, clip07, clip09** را بساز؛ بقیه خودکار با کیفریم ثابت پر میشوند.

---

## پرامپتهای آماده (کپی کن)

### clip01 — establishing
```
Cinematic 3D animated shot, vertical 9:16. The two cute anthropomorphic red tomato characters from the reference image sit side by side on a traditional Persian dining table. Very subtle idle life: both blink naturally, breathe, small head movements, the bigger one on the left tilts toward his friend. Thin steam keeps rising from the freshly grilled koobideh kebab and drifts through the warm restaurant light. Slow gentle camera push-in, slight handheld drift, shallow depth of field with golden lantern bokeh. Keep the exact same characters, food, tableware, lighting and colors as the reference image. Pixar-quality 3D CGI with realistic PBR materials, subsurface scattering and glossy tomato skin. No new characters, no extra hands, no text, no subtitles, no watermark.
```

### clip02 — TOM close-up, line 1 (پرسش بلاغی، لحن مطمئن)
```
Cinematic 3D animated close-up, vertical 9:16. The same glossy red tomato character as the reference image talks confidently to someone off-screen: his mouth opens and closes naturally as if speaking Persian, eyebrows lift, eyes blink, he raises one small cartoon hand in a "believe me" gesture and leans slightly forward. Slow push-in, subtle handheld camera. Steam drifts in the warm background. Keep the identical character design, green calyx crown, materials, lighting and background. Pixar-quality 3D CGI, ray-traced reflections, soft shadows, shallow depth of field. No new characters, no extra limbs, no text, no watermark, no lip-sync audio needed.
```

### clip03 — POM close-up, laughing while talking
```
Cinematic 3D animated close-up, vertical 9:16. The smaller plump red tomato character from the reference image laughs while he talks: mouth moving as if joking in Persian, one eyebrow cocked, head tilting back with laughter, eyes squinting and blinking, one little hand doing a casual palm-up gesture. Camera slowly pushes in with a tiny handheld wobble. Warm golden lantern bokeh, faint steam at the lower left. Keep the exact same character, materials, lighting and colors as the reference image. Ultra-realistic 3D CGI, subsurface scattering, glossy skin, shallow depth of field. No new characters, no extra hands, no text, no watermark.
```

### clip04 — two-shot, POM finishing line 2
```
Cinematic 3D animated medium two-shot, vertical 9:16. Both tomato characters from the reference image are on the table: the plumper one on the right talks with natural lip movement and a smug grin, while the bigger one on the left listens, nods and smiles. Steam rises from the kebab platter in the foreground, the food and props stay perfectly still. Extremely slow push-in, gentle handheld drift, shallow depth of field. Keep identical characters, food presentation, tableware, warm restaurant lighting and colors. Pixar-quality 3D CGI, PBR materials, realistic global illumination. No new characters, no extra limbs, no text, no watermark.
```

### clip05 — TOM boasts toward the kebab
```
Cinematic 3D animated two-shot, vertical 9:16. The bigger tomato character on the left gestures proudly with his little red arm toward the kebab platter, chin up, mouth moving as if boasting in Persian, eyebrows raised confidently. The smaller tomato on the right smirks and raises one eyebrow. Camera has a slow confident push-in with subtle parallax. Thin smoke curls up from the grilled kebab and reacts to the motion. Keep the exact same characters, food, props, lighting and colors as the reference image. Premium 3D CGI, realistic materials, ray-traced reflections, soft shadows. No new characters, no extra hands, no text, no watermark.
```

### clip06 — closer reframe of the same beat
```
Cinematic 3D animated tight two-shot, vertical 9:16. Same two tomato characters as the reference image, framed closer: the big one keeps talking with natural mouth movement and proud eyebrows, the small one chuckles with a sarcastic smirk, eyes moving between his friend and the kebab. Very slow push-in, slight handheld drift, heavy bokeh behind. Warm rim light, glossy skin highlights, thin steam drifting. Keep identical character design, colors, food and lighting. High-end 3D CGI animation. No new characters, no extra limbs, no text, no watermark.
```

### clip07 — POM's money gesture
```
Cinematic 3D animated close-up, vertical 9:16. The plump red tomato character from the reference image tells a joke about money: his little hand rubs thumb and fingers together in the universal "expensive" gesture, mouth moving as if speaking Persian, one eyebrow high, sly grin, head tilted, eyes blinking. Camera slowly pushes in. Steam in the lower right corner, warm golden lantern bokeh. Keep the exact same character, skin material, lighting and background as the reference image. Ultra-realistic 3D CGI, subsurface scattering, ray-traced reflections. No new characters, no extra hands, no text, no watermark.
```

### clip08 — punch-in on the punchline
```
Cinematic 3D animated close-up, vertical 9:16. Same plump tomato character as the reference image, tighter framing: he finishes his joke and starts laughing, mouth moving, eyes crinkling, hand still doing the money gesture. Slow push-in to a big close-up, subtle handheld shake of laughter. Glossy skin, warm key light, golden bokeh. Keep identical character design, colors and lighting. Premium 3D CGI, shallow depth of field. No new characters, no extra limbs, no text, no watermark.
```

### clip09 — finale, both laughing
```
Cinematic 3D animated two-shot finale, vertical 9:16. Both tomato characters from the reference image burst into laughter together: heads thrown back, eyes squeezed shut, mouths wide open laughing, little arms waving with joy, bodies wobbling with laughter. Camera slowly pulls back and slightly up, warm golden lantern bokeh behind, thin steam rising from the kebab platter in the foreground. Keep the exact same characters, food, tableware, lighting and colors as the reference image. Joyful premium 3D CGI animation, PBR materials, global illumination. No new characters, no extra hands, no text, no watermark.
```

---

## بعد از دانلود

۱. کلیپها را با همین نامها (`clip01.mp4` … `clip09.mp4`) داخل پوشه `clips/` بگذار.
۲. به من بگو «کلیپها آمادهاند» — من این را اجرا میکنم:

```bash
python3 build/ingest_clips.py
```

و خروجی نهایی میشود `reel/tomato_kebab_reel_ai_video.mp4` — با همان دیالوگ فارسی، امبیانس،
زیرنویس فارسی و گرید سینمایی؛ فقط این بار تصویر واقعاً حرکت دارد.

**چیزی که خودکار انجام میشود:** برش/کشش هر کلیپ روی مدت دقیق شات در `build/timeline.json`،
حذف صدای کلیپها، دیزالوها، دود، وینیت، گرین، فید ابتدا/انتها و زیرنویسهای فارسی.
