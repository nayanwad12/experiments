# OncoVault, powered by BigOHealth — brand film

The OncoXpress film rebranded as **OncoVault** and recut to the new narration (`raw/narration.mp3`, 71 s).
1920×1080 (16:9), 24 fps, stereo, white subtitles.

- `out/oncovault_brand_film.mp4`: delivered at 1.1× speed (pitch preserved), about 68.6 s.
- `out/oncovault_brand_film_1.0x.mp4`: the same cut at natural speed, 75.5 s.

No doctors' faces appear: the shots that showed the AI-generated likenesses of Dr. Aditya Sarin and Dr. Shyam Aggarwal
are replaced with motion graphics.

## Look and brand

- **Green theme** taken from the OncoVault logo (#29936A): deep green #1E7A55, light green #2CA36F, mint #E3F3EA, and a
  green-white #F3F7F4 canvas. The clean warm grade (`../oncoxpress/look.py`) is unchanged, with no grain.
- **Logo lockup**: the OncoVault mark (`assets/oncovault_mark.png`) next to "Onco**Vault**" set in Lexend 700. Used for
  the brand reveal ("A cancer intelligence platform for India") and the end card ("One patient. One treatment
  timeline." / "Powered by BigOHealth").

## Edit (film time = narration + 1.0 s)

| time | narration | picture |
| --- | --- | --- |
| 0–8.7 | In cancer care, every detail matters… | the patient in the ward, the waiting room, her folder |
| 8.7–19.8 | rarely live in one place… phone, portals, emails, folders | the messy desk, hands in the pile, phone, MRI portal, email, PDF, paper |
| 19.8–24.3 | Different records… rarely speak to each other | green split-screen: four sources, links that break |
| 24.3–31.45 | Clinicians spend precious consultation time… may be overlooked | a consultation clock with reports being flipped through, the patient searching through paper, then a highlighted CA 15-3 result buried under more paper as the colour drains |
| 31.45–36.5 | That's why we created OncoVault… for India | logo reveal plus tagline |
| 36.5–40.45 | …one secure place | records fly into the phone's vault; the lock closes on "secure" |
| 40.45–43.6 | Just snap a photo or upload a PDF | phone camera finds a lab report and snaps it; PDF added |
| 43.6–52.3 | No renaming. No sorting by date… one clear, chronological timeline | upload list, "Done for you.", sorting, timeline |
| 52.3–56.7 | It tracks tumour markers, treatments, scans and key biomarkers | health overview scrolls item by item |
| 56.7–59.85 | every detail links back to its original report | tap the CA 15-3 value; the original lab report slides up with the line highlighted |
| 59.85–62.6 | Patients spend less time searching… | search for "CT scan", 3 results in 0.4 s |
| 62.6–66.95 | Doctors understand years… in under 60 seconds | a clinician's tablet with the case summary and six years of timeline scrolling, then "60" |
| 66.95–75.5 | OncoVault. One patient. One treatment timeline. Powered by BigOHealth. | end card |

Footage is cut from the finished v3 OncoXpress film (`git show 84d5dda:oncoxpress/out/oncoxpress_brand_film.mp4`),
using only its clean graded shots, retimed with optical flow where needed. The source clips aren't needed.

## Build

```bash
pip install imageio-ffmpeg opencv-python-headless numpy scipy pillow pocketsphinx
python3 align.py                 # word timings -> work/words.json
node render_mg.mjs --ov          # motion graphics -> work/mg/
python3 sound_ov.py              # score + SFX + narration -> work/mix.wav
python3 assemble_ov.py           # -> work/frames/   (--stills 12,40 for check frames, --cues for subtitles)
# 1.1x: ffmpeg -framerate 24 -i work/frames/f%05d.png -i work/mix.wav \
#   -filter_complex '[0:v]setpts=PTS/1.1,fps=24[v];[1:a]atempo=1.1[a]' -map '[v]' -map '[a]' …
```
