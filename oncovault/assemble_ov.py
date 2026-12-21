"""OncoVault brand film — assembled to the new narration (raw/narration.mp3, film time = narration + 1.0 s).

Footage comes from the finished v3 OncoXpress film (graded clean shots, no titles), motion graphics from
mg.html?ov=1 (green OncoVault theme), the split-screen is rebuilt here in green, subtitles are drawn last.

    python3 assemble_ov.py                  # -> work/frames/f00000.png …
    python3 assemble_ov.py --stills 5,30    # -> work/stills/ov_*.jpg
    python3 assemble_ov.py --cues           # print subtitle cues
"""
import json
import os
import subprocess
import sys
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
sys.path.insert(0, os.path.join(HERE, "..", "oncoxpress"))
import look  # noqa: E402

W, H, FPS = 1920, 1080, 24
OFF = 1.0
DUR = 75.5
NF = int(round(DUR * FPS))
V3 = os.path.join(WORK, "film_v3.mp4")       # git show 84d5dda:oncoxpress/out/oncoxpress_brand_film.mp4
if not os.path.exists(V3):
    with open(V3, "wb") as fh:
        subprocess.run(["git", "show", "84d5dda:oncoxpress/out/oncoxpress_brand_film.mp4"], cwd=HERE, stdout=fh, check=True)

# ---------------------------------------------------------------- edit (film seconds) -> v3 film seconds
# (t0, t1, v3 from, v3 to, zoom from, zoom to, effect)
SHOTS = [
    (0.00, 3.95, 0.00, 3.95, 1.00, 1.02, None),      # ward, holding her file — "In cancer care, every detail matters"
    (3.95, 6.85, 4.34, 6.86, 1.00, 1.04, None),      # waiting room — "diagnosis, staging, biomarkers"
    (6.85, 8.70, 6.94, 8.79, 1.00, 1.04, None),      # the folder — "every line of treatment"
    (8.70, 10.40, 9.29, 10.93, 1.00, 1.03, None),    # ward desk buried in reports — "rarely live in one place"
    (10.40, 11.50, 10.99, 12.09, 1.00, 1.03, None),  # hands in the pile
    (11.50, 13.35, 12.50, 14.31, 1.00, 1.02, None),  # phone — "Blood reports on the phone"
    (13.35, 15.35, 14.40, 16.21, 1.00, 1.03, None),  # MRI portal — "Scans in hospital portals"
    (15.35, 17.45, 16.30, 18.26, 1.00, 1.03, None),  # email — "Pathology reports in emails"
    (17.45, 18.55, 18.34, 19.44, 1.00, 1.02, None),  # PDF + folder — "Prescriptions…"
    (18.55, 19.80, 19.60, 20.85, 1.00, 1.03, None),  # paper in hand — "…in physical folders"
    # 19.80-24.30 split-screen (built below)
    (24.30, 26.10, 63.75, 65.55, 1.00, 1.04, None),  # consultation — "Clinicians spend precious consultation time"
    (26.10, 28.70, 65.65, 67.55, 1.00, 1.05, None),  # searching through paper — "searching through stacks of paper"
    (28.70, 31.45, 67.65, 70.30, 1.00, 1.06, "drain"),  # doctor reading — "key details may be overlooked"
    # 31.45-59.85 brand reveal, vault, app (mg); 59.85-62.60 search (mg)
    (62.60, 65.25, 29.00, 31.70, 1.00, 1.04, "crop"),  # the doctors at the screen — "years of medical history"
    # 65.25-66.95 "under 60 seconds" (mg); 66.95-75.50 end card (mg)
]
GRID = (19.80, 24.30)
MG_FULL = [(31.45, 36.20), (36.20, 59.85), (59.85, 62.60), (65.25, 66.95), (66.95, DUR + 1)]
LEAKS = [(31.45, 1.0, 0.40), (36.20, 0.7, 0.22), (66.95, 1.1, 0.35)]
PAPER = np.array([0.953, 0.969, 0.957], np.float32)   # #F3F7F4


@lru_cache(maxsize=4)
def v3_range(a, b):
    """Decode v3 film frames covering [a, b] seconds (one frame of margin each side)."""
    i0, i1 = max(0, int(np.floor(a * FPS)) - 1), int(np.ceil(b * FPS)) + 1
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i0 / FPS:.4f}", "-i", V3, "-frames:v", str(i1 - i0 + 1),
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3)
    return i0, fr


_dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)


@lru_cache(maxsize=48)
def flows(key, i):
    i0, fr = v3_range(*key)
    a = cv2.cvtColor(cv2.resize(fr[i], (W // 2, H // 2)), cv2.COLOR_BGR2GRAY)
    b = cv2.cvtColor(cv2.resize(fr[i + 1], (W // 2, H // 2)), cv2.COLOR_BGR2GRAY)
    up = lambda f: cv2.resize(f, (W, H)) * 2.0
    return up(_dis.calc(a, b, None)), up(_dis.calc(b, a, None))


GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def v3_frame(key, s):
    """v3 frame at fractional time s (optical-flow interpolated between frames)."""
    i0, fr = v3_range(*key)
    x = s * FPS - i0
    i = int(np.clip(np.floor(x), 0, len(fr) - 1))
    a = float(x - i)
    if a < 0.03 or i >= len(fr) - 1:
        return fr[i]
    if a > 0.97:
        return fr[i + 1]
    f01, f10 = flows(key, i)
    ft0 = (-(1 - a) * a * f01 + a * a * f10).astype(np.float32)
    ft1 = ((1 - a) * (1 - a) * f01 - a * (1 - a) * f10).astype(np.float32)
    p0 = cv2.remap(fr[i], GX + ft0[..., 0], GY + ft0[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    p1 = cv2.remap(fr[i + 1], GX + ft1[..., 0], GY + ft1[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(p0, 1 - a, p1, a, 0)


def ease(x):
    return x * x * (3 - 2 * x)


def zoom(img, z):
    if abs(z - 1) < 1e-4:
        return img
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


def crop_top(img, k):
    """Doctors shot: keep y < 770 (the v3 film's lower-third sits below), gentle push."""
    h = 770 - 40 * k
    w = h * 16 / 9
    x0 = int(round(min(max(985 - w / 2, 0), W - w)))
    out = cv2.resize(img[0:int(h), x0:x0 + int(w)], (W, H), interpolation=cv2.INTER_LANCZOS4)
    bl = cv2.GaussianBlur(out, (0, 0), 1.4)
    return cv2.addWeighted(out, 1.3, bl, -0.3, 0)


def shot_frame(t):
    for (t0, t1, a, b, z0, z1, fx) in SHOTS:
        if t0 <= t < t1:
            k = (t - t0) / (t1 - t0)
            img = v3_frame((a, b), a + k * (b - a))
            if fx == "crop":
                return crop_top(img, k)
            img = zoom(img, z0 + (z1 - z0) * ease(k))
            if fx == "drain":   # "key details may be overlooked": colour and light drain away
                d = ease(np.clip((t - 29.2) / 2.0, 0, 1))
                g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
                img = cv2.addWeighted(img, 1 - 0.55 * d, g, 0.55 * d, 0)
                img = (img.astype(np.float32) * (1 - 0.18 * d)).astype(np.uint8)
            return img
    return None


# ---------------------------------------------------------------- split-screen, green
FONTS = os.path.join(HERE, "fonts")


def _font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


F_T, F_S = _font("Lexend[wght].ttf", 30, 560), _font("InstrumentSerif-Italic.ttf", 32)
TILES = [((12.50, 14.30), "Blood reports", "on the phone"), ((14.40, 16.20), "Scans", "in hospital portals"),
         ((16.30, 18.25), "Pathology reports", "in emails"), ((19.60, 21.25), "Prescriptions", "in physical folders")]
APPEAR = [19.95, 20.20, 21.05, 21.30]
TW, TH = 700, 394


def _rounded(w, h, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1)
    cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for x, y in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
        cv2.circle(m, (x, y), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255


TMASK = _rounded(TW, TH, 22)
SCRIM = np.clip((np.arange(TH, dtype=np.float32) - TH * 0.45) / (TH * 0.55), 0, 1)[:, None, None] ** 1.4 * 0.62


@lru_cache(maxsize=4)
def _label(i):
    im = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((30, TH - 92), TILES[i][1], font=F_T, fill=(250, 250, 246, 255))
    d.text((30, TH - 54), TILES[i][2], font=F_S, fill=(232, 238, 234, 235))
    return np.asarray(im).astype(np.float32) / 255


def grid_frame(t):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    layer = np.empty((H, W, 3), np.float32)
    layer[:] = PAPER
    layer *= (0.95 + 0.07 * np.exp(-(((xx - 960) / 900) ** 2 + ((yy - 480) / 600) ** 2)))[..., None]
    drift = ease(np.clip((t - 22.4) / 1.8, 0, 1))
    gap = 36 + 60 * drift
    centers = []
    for i, ((a, b), _, _) in enumerate(TILES):
        k = np.clip((t - APPEAR[i]) / 0.5, 0, 1)
        if k <= 0:
            centers.append(None)
            continue
        e = 1 - (1 - k) ** 3
        cx = 960 + (i % 2 - 0.5) * (TW + gap)
        cy = 540 + (i // 2 - 0.5) * (TH + gap)
        centers.append((cx, cy))
        s = a + (b - a) * np.clip((t - APPEAR[i]) / (GRID[1] - APPEAR[i]), 0, 1)
        fr = cv2.resize(v3_frame((a, b), s), (TW, TH), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255
        lum = fr @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        fr = fr + (lum[..., None] - fr) * (0.55 * drift)
        fr = fr * (1 - SCRIM) + SCRIM * 0.05
        lab = _label(i)
        fr = fr * (1 - lab[..., 3:]) + lab[..., :3] * lab[..., 3:]
        sc = 0.9 + 0.1 * e
        tw, th = int(TW * sc), int(TH * sc)
        fr = cv2.resize(fr, (tw, th), interpolation=cv2.INTER_AREA)
        m = cv2.resize(TMASK, (tw, th), interpolation=cv2.INTER_AREA)[..., None] * e
        x0, y0 = int(cx - tw / 2), int(cy - th / 2)
        sh = np.zeros((H, W), np.float32)
        cv2.rectangle(sh, (x0 + 10, y0 + 24), (x0 + tw - 10, y0 + th + 20), 1.0, -1)
        layer *= (1 - cv2.GaussianBlur(sh, (0, 0), 26)[..., None] * 0.20 * e)
        sub = layer[y0:y0 + th, x0:x0 + tw]
        layer[y0:y0 + th, x0:x0 + tw] = sub * (1 - m) + fr * m
    if all(c is not None for c in centers):   # links try to form… and break
        draw = np.zeros((H, W), np.float32)
        kd = np.clip((t - 22.45) / 0.75, 0, 1)
        kb = ease(np.clip((t - 23.25) / 0.6, 0, 1))
        fade = 1 - ease(np.clip((t - 23.75) / 0.5, 0, 1))
        for j, (p, q) in enumerate([(0, 1), (1, 3), (3, 2), (2, 0), (0, 3)]):
            (ax, ay), (bx, by) = centers[p], centers[q]
            kk = np.clip(kd * 1.6 - j * 0.15, 0, 1)
            n = int(np.hypot(bx - ax, by - ay) / 22)
            for s_ in range(n):
                u0, u1 = s_ / n, (s_ + 0.5) / n
                if u1 > kk:
                    break
                if abs((u0 + u1) / 2 - 0.5) < 0.23 * kb:
                    continue
                cv2.line(draw, (int(ax + (bx - ax) * u0), int(ay + (by - ay) * u0)),
                         (int(ax + (bx - ax) * u1), int(ay + (by - ay) * u1)), 1.0, 3, cv2.LINE_AA)
            if kk > 0:
                cv2.circle(draw, (int(ax), int(ay)), 7, 1.0, -1, cv2.LINE_AA)
        draw *= fade
        colr = np.array([0.17, 0.64, 0.44], np.float32) * (1 - kb) + np.array([0.70, 0.30, 0.30], np.float32) * kb
        layer = layer * (1 - draw[..., None] * 0.9) + colr * draw[..., None] * 0.9
    return layer


# ---------------------------------------------------------------- light sweeps (mint / white)
def leak(t):
    tot, hit = np.zeros((H // 4, W // 4, 3), np.float32), False
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    for (c, wd, gain) in LEAKS:
        k = (t - c) / (wd / 2)
        if abs(k) >= 1:
            continue
        hit = True
        env = np.cos(k * np.pi / 2) ** 2 * gain
        rng = np.random.default_rng(int(c * 100))
        for col in ([0.80, 1.0, 0.88], [1.0, 1.0, 0.96], [0.55, 0.95, 0.75], [0.90, 1.0, 0.92]):
            px = (rng.uniform(-0.2, 1.2) + 0.35 * k * rng.choice([-1, 1])) * W / 4
            py, r = rng.uniform(0, 1) * H / 4, rng.uniform(0.25, 0.55) * W / 4
            tot += np.exp(-(((xx - px) / r) ** 2 + ((yy - py) / (r * 1.6)) ** 2))[..., None] * np.array(col, np.float32) * env
    return cv2.resize(tot, (W, H)) if hit else None


def mg_layer(fi):
    p = os.path.join(WORK, "mg", f"f{fi:05d}.png")
    if not os.path.exists(p):
        return None
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    a = im[..., 3:].astype(np.float32) / 255
    return (im[..., 2::-1].astype(np.float32) / 255, a) if a.max() > 0.004 else None


# ---------------------------------------------------------------- subtitles
PHRASES = ["In cancer care, every detail matters:", "diagnosis, staging, biomarkers,", "every line of treatment.",
           "But these details rarely live in one place.", "Blood reports on the phone.", "Scans in hospital portals.",
           "Pathology reports in emails.", "Prescriptions in physical folders.", "Different records. Different places.",
           "And they rarely speak to each other.", "Clinicians spend precious consultation time", "searching through stacks of paper,",
           "and sometimes key details may be overlooked.", "That's why we created OncoVault,", "a cancer intelligence platform for India,",
           "to bring every patient's cancer journey", "into one secure place.", "Just snap a photo or upload a PDF from your phone.",
           "No renaming. No sorting by date.", "OncoVault does it for you,", "and organises everything into one clear, chronological timeline.",
           "It tracks tumour markers, treatments,", "scans and key biomarkers,", "and every detail links back to its original report.",
           "Patients spend less time searching for documents.", "Doctors understand years of medical history", "in under 60 seconds.",
           "OncoVault.", "One patient. One treatment timeline.", "Powered by BigOHealth."]
QUIET = [(33.9, 36.5), (43.5, 45.9), (66.9, 99)]   # the same words are already typeset on screen there


def subtitle_cues():
    words = json.load(open(os.path.join(WORK, "words.json")))
    cues, k = [], 0
    for ph in PHRASES:
        n = len(ph.split())
        cues.append([ph, words[k]["s"] + OFF, words[k + n - 1]["e"] + OFF])
        k += n
    assert k == len(words), (k, len(words))
    for i, c in enumerate(cues):
        c[1] -= 0.08
        nxt = cues[i + 1][1] - 0.08 if i + 1 < len(cues) else c[2] + 1
        c[2] = min(c[2] + 0.35, nxt - 0.04)
    return [c for c in cues if not any(a <= (c[1] + c[2]) / 2 < b for a, b in QUIET)]


FONT = ImageFont.truetype(os.path.join(FONTS, "Lexend[wght].ttf"), 36)
try:
    FONT.set_variation_by_axes([500])
except Exception:
    pass


def render_cue(text):
    l, tp, r, b = FONT.getbbox(text)
    pw, ph = r - l + 50, b - tp + 26
    im = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 46, 40 + pw, 46 + ph], 16, fill=(6, 18, 12, 90))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).rounded_rectangle([40, 40, 40 + pw, 40 + ph], 16, fill=(12, 34, 24, 120))
    tx, ty = 40 + 25 - l, 40 + 13 - tp
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((tx, ty + 2), text, font=FONT, fill=(0, 0, 0, 160))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(im).text((tx, ty), text, font=FONT, fill=(255, 255, 255, 255))
    a = np.asarray(im).astype(np.float32) / 255
    return a[..., 2::-1].copy(), a[..., 3:].copy()


CUES = subtitle_cues()
_cue = {}


def add_subtitle(fr, t):
    for text, a, b in CUES:
        if a <= t < b:
            if text not in _cue:
                _cue[text] = render_cue(text)
            rgb, al = _cue[text]
            f = min(1.0, (t - a) / 0.12, (b - t) / 0.12)
            h, w = al.shape[:2]
            x0, y0 = (W - w) // 2, H - 30 - h + 40
            h = min(h, H - y0)
            sub = fr[y0:y0 + h, x0:x0 + w].astype(np.float32) / 255
            al2 = al[:h] * f
            fr[y0:y0 + h, x0:x0 + w] = ((sub * (1 - al2) + rgb[:h] * al2) * 255 + 0.5).astype(np.uint8)
            break
    return fr


def frame(fi):
    t = fi / FPS
    full = any(a <= t < b for a, b in MG_FULL)
    graded = True
    if GRID[0] <= t < GRID[1]:
        x = look.grade(grid_frame(t), 0.10)
        full = True
    elif full:
        x = np.empty((H, W, 3), np.float32)
        x[:] = PAPER
        ml = mg_layer(fi)
        if ml is not None:
            rgb, a = ml
            x = x * (1 - a) + look.grade(rgb, 0.10) * a
    else:
        x = shot_frame(t)[..., ::-1].astype(np.float32) / 255   # v3 footage is already graded and finished
        graded = False
    lk = leak(t)
    if lk is not None:
        x = 1 - (1 - x) * (1 - np.clip(lk * 0.85, 0, 1))
    if graded:
        x = look.finish(x, fi, hal=0.5, vig=0.6)
    fade = min(1.0, max(0.0, (DUR - 0.05 - t) / 1.0))
    x = np.clip(x, 0, 1) * ease(fade)
    fr = (x[..., ::-1] * 255 + 0.5).astype(np.uint8)
    return add_subtitle(fr, t)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--cues" in args:
        for c in CUES:
            print(f"{c[1]:6.2f}-{c[2]:6.2f}  {c[0]}")
        sys.exit(0)
    if "--stills" in args:
        os.makedirs(os.path.join(WORK, "stills"), exist_ok=True)
        for tt in sorted(float(v) for v in args[args.index("--stills") + 1].split(",")):
            cv2.imwrite(os.path.join(WORK, "stills", f"ov_{tt:05.2f}.jpg"), frame(int(round(tt * FPS))), [cv2.IMWRITE_JPEG_QUALITY, 92])
        sys.exit(0)
    a, b = 0, NF
    if "--range" in args:
        i = args.index("--range")
        a, b = int(args[i + 1]), int(args[i + 2])
    od = os.path.join(WORK, "frames")
    os.makedirs(od, exist_ok=True)
    for fi in range(a, b):
        cv2.imwrite(os.path.join(od, f"f{fi:05d}.png"), frame(fi), [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if fi % 120 == 0:
            print("frame", fi, flush=True)
