"""OncoVault soundtrack: the new narration over an original score + sound design written to this cut.
Reuses the instruments and SFX from ../oncoxpress/sound.py (felt piano, string pad, sub, soft pulse).

    python3 sound_ov.py  ->  work/mix.wav (48 kHz stereo)
"""
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "oncoxpress"))
import sound as S  # noqa: E402

SR = S.SR
DUR = 75.5
OFF = 1.0
N = int(DUR * SR)
S.N, S.DUR = N, DUR
S.rng = np.random.default_rng(11)
pan, place, filt, T = S.pan, S.place, S.filt, S.T


def voice():
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "raw", "narration.mp3"), "-ac", "1", "-ar", str(SR),
                        "-f", "s16le", "-"], capture_output=True, check=True)
    v = np.frombuffer(p.stdout, np.int16).astype(np.float64) / 32768
    v = filt(v, "hp", 70, 2)
    env = np.sqrt(sosfiltfilt(butter(1, 10, "lp", fs=SR, output="sos"), v ** 2) + 1e-10)
    thr = 10 ** (-26 / 20)
    v = v * np.where(env > thr, (env / thr) ** (1 / 2.5 - 1), 1.0)
    v = v + 0.18 * filt(v, "bandpass", [160, 380]) + 0.22 * filt(v, "bandpass", [2800, 6500])
    v = v / (np.max(np.abs(v)) + 1e-9) * 10 ** (-2.5 / 20)
    out = np.zeros(N)
    i = int(OFF * SR)
    out[i:i + len(v)] = v[: N - i]
    return S.reverb(np.stack([out, out], 1), 0.06, False)


def score():
    mus = np.zeros((N, 2))
    Bm, G, D, A = ([59, 62, 66, 69], 47), ([55, 59, 62, 66], 43), ([57, 62, 66, 69], 50), ([57, 61, 64, 69], 45)
    Asus, Em, D2 = ([57, 62, 64, 69], 45), ([55, 59, 64, 67], 40), ([62, 66, 69, 74], 50)
    prog = [(0.0, 4.4, Bm), (4.4, 4.3, G), (8.7, 2.8, D), (11.5, 3.85, A), (15.35, 4.45, Bm), (19.8, 4.5, Asus),
            (24.3, 3.6, Em), (27.9, 3.55, Bm),                                  # clinicians: darker, unresolved
            (31.45, 5.05, D2), (36.5, 3.95, A), (40.45, 3.2, Bm), (43.65, 3.2, G), (46.85, 3.2, D), (50.05, 3.2, A),
            (53.25, 3.45, Bm), (56.7, 3.15, G), (59.85, 2.75, D), (62.6, 2.65, A), (65.25, 1.7, Asus), (66.95, 8.55, D2)]
    for (t0, d, (pv, bass)) in prog:
        g = 1.0 if 31 < t0 < 66 else 0.8
        place(mus, S.pad(pv, d + 1.5, att=0.9 if t0 else 3.0, rel=1.6, bright=900 if t0 < 31 else 1500), t0, g)
        place(mus, pan(S.sub(bass, d + 0.8, att=0.6, rel=1.0), 0), t0, 0.9 if t0 >= 8 else 0.5)
    notes = [(0.8, 78, .55), (2.2, 74, .45), (3.6, 71, .4), (5.2, 76, .5), (6.8, 74, .45), (7.8, 71, .35), (8.8, 81, .45),
             (10.1, 78, .4), (11.6, 76, .45), (13.0, 73, .35), (14.5, 76, .4), (15.6, 74, .45), (17.0, 78, .4), (18.6, 71, .4),
             (24.4, 71, .35), (26.0, 74, .3), (27.9, 71, .3), (29.6, 69, .3),                       # sparse, hesitant
             (31.5, 74, .7), (31.5, 66, .5), (32.2, 78, .55), (32.9, 81, .55), (34.2, 78, .45), (35.6, 76, .45),
             (36.9, 73, .45), (38.3, 76, .4), (39.35, 81, .45),
             (59.9, 79, .45), (61.2, 78, .4), (62.7, 74, .4), (64.0, 78, .45), (65.3, 81, .45), (66.0, 76, .5),
             (67.0, 74, .75), (67.0, 62, .55), (67.0, 69, .5), (67.95, 78, .55), (69.0, 81, .6), (70.45, 86, .5),
             (70.45, 78, .45), (72.0, 74, .4)]
    for (t, m, v) in notes:
        place(mus, pan(S.piano(m, 4.5, v), S.rng.uniform(-0.3, 0.3)), t)
    # app section: heartbeat kick, shaker, plucked arpeggio, building towards "original report"
    arp = {0: [66, 71, 74, 78], 1: [67, 71, 74, 79], 2: [66, 69, 74, 78], 3: [64, 69, 73, 76]}
    t, i, step = 40.45, 0, S.BEAT / 2
    while t < 59.7:
        bar = int((t - 40.45) / (4 * S.BEAT))
        chord = arp[bar % 4]
        build = np.clip((t - 40.45) / 16.0, 0, 1)
        if i % 2 == 0:
            place(mus, pan(S.softkick(0.5 + 0.35 * build), 0), t)
        if i % 2 == 1:
            place(mus, pan(S.shaker(0.6 + 0.6 * build), 0.35), t)
        place(mus, pan(S.pluck(chord[i % 4] + (12 if (i // 8) % 2 else 0), 0.3 + 0.35 * build), -0.4 + 0.8 * ((i % 4) / 3)), t)
        t += step
        i += 1
    t = 59.85
    while t < 65.2:
        place(mus, pan(S.softkick(0.35), 0), t)
        t += 2 * S.BEAT
    return S.reverb(mus, 0.42, True)


def design():
    fx = np.zeros((N, 2))
    w, tick, pop, click, key, paper = S.whoosh, S.tick, S.pop, S.click, S.key, S.paper
    place(fx, S.roomtone(8.8, 1.0), 0.0)
    place(fx, S.roomtone(11.2, 0.7), 8.6)
    place(fx, S.roomtone(7.3, 0.7), 24.2)
    place(fx, pan(w(0.6, 0.6, 300, 3500), 0), 62.45)                     # into the clinician's tablet
    place(fx, pan(paper(0.7, 1.0), 0.2), 7.1)
    place(fx, pan(paper(0.8, 0.9), -0.1), 9.0)
    place(fx, pan(paper(0.6, 0.8), 0.2), 10.6)
    for tt in (12.1, 12.7):
        place(fx, pan(click(0.7, 2600), 0.2), tt)
    place(fx, pan(click(0.8, 3000), 0.1), 14.2)
    for k in range(7):
        place(fx, pan(key(0.6), 0.1), 15.7 + k * 0.11 + S.rng.uniform(0, 0.03))
    place(fx, pan(click(0.8, 3000), 0.1), 17.8)
    place(fx, pan(paper(0.9, 1.0), 0.0), 18.8)
    for tt in (19.95, 20.2, 21.05, 21.3):           # split-screen
        place(fx, pan(pop(1.0, 440), S.rng.uniform(-0.4, 0.4)), tt)
        place(fx, pan(w(0.35, 0.5, 800, 5000), 0), tt - 0.1)
    for k in range(5):
        place(fx, pan(tick(0.5, 1320), -0.3 + 0.15 * k), 22.5 + k * 0.15)
    brk = S.noise_burst(0.35, 400, 3000, 0.002, 0.07, 0.10)
    place(fx, pan(brk, 0), 23.3)
    for i in range(8):                               # reports flipped through on the consultation clock
        place(fx, pan(paper(0.28, 0.75), 0.3 + 0.05 * i), 24.55 + i * 0.2)
    place(fx, pan(paper(0.7, 0.7), 0.1), 26.4)
    place(fx, pan(paper(0.6, 0.6), -0.1), 27.4)
    for i in range(4):                               # more paper slides over the key result
        place(fx, pan(paper(0.45, 0.8), [-0.5, 0.5, -0.3, 0.4][i]), 29.55 + i * 0.32)
    n = int(2.6 * SR)                               # "may be overlooked": a low swell that thins out
    drone = np.sin(2 * np.pi * S.hz(38) * T(n)) * 0.05 + filt(S.rng.standard_normal(n), "lp", 300, 2) * 0.02
    place(fx, pan(drone * np.sin(np.pi * np.clip(T(n) / 2.6, 0, 1)), 0), 28.8)
    place(fx, pan(S.riser(1.15, 1.0), 0), 30.3)
    place(fx, pan(S.impact(0.55), 0), 31.45)
    place(fx, S.reverb(pan(S.shimmer(2.5, 1.0, 86), 0), 0.5), 32.0)
    place(fx, pan(w(0.6, 0.7, 300, 3500), 0), 36.3)
    for i in range(6):
        place(fx, pan(w(0.4, 0.4, 900, 6000), [-0.7, -0.8, -0.6, 0.7, 0.8, 0.6][i]), 36.65 + i * 0.1)
        place(fx, pan(tick(0.5, 1568 + 60 * i), 0.2), 37.6 + i * 0.25)
    place(fx, pan(click(1.0, 1500), 0.15), 39.30)
    place(fx, pan(click(0.8, 2400), 0.15), 39.335)
    place(fx, S.reverb(pan(S.shimmer(1.4, 0.6, 86), 0), 0.5), 39.4)
    place(fx, pan(w(0.5, 0.6, 300, 4000), 0.2), 40.25)                   # camera slides in
    place(fx, pan(tick(0.6, 2093), 0.1), 40.85)                          # document found
    shutter = S.noise_burst(0.09, 1500, 9000, 0.001, 0.02, 0.6) + np.concatenate([np.zeros(int(0.05 * SR)), S.noise_burst(0.04, 2000, 8000, 0.001, 0.012, 0.4)])
    place(fx, pan(shutter, 0.1), 41.08)
    place(fx, pan(pop(0.7, 600), 0.3), 41.85)
    place(fx, pan(tick(0.7, 1760), 0.2), 42.3)
    for i in range(5):
        place(fx, pan(w(0.4, 0.45, 900, 6000), [-0.6, -0.3, 0.6, 0.6, -0.5][i]), 41.6 + i * 0.1)
    place(fx, pan(w(0.5, 0.6, 300, 4000), -0.2), 42.75)
    for tt in (43.6, 44.6):
        place(fx, pan(tick(1.0, 2093), -0.4), tt)
    place(fx, pan(w(1.0, 0.5, 2000, 9000), 0.2), 46.0)
    place(fx, pan(w(0.4, 0.5, 900, 6000), 0.3), 47.15)
    place(fx, pan(w(0.6, 0.7, 300, 4000), 0.2), 48.15)
    for i in range(5):
        place(fx, pan(pop(0.55, 500 + 40 * i), 0.3), 48.45 + i * 0.18)
    place(fx, pan(w(0.6, 0.7, 300, 4000), 0.2), 52.3)
    for tt in (52.84, 53.82, 54.61, 55.48):
        place(fx, pan(tick(0.7, 1976), -0.45), tt - 0.1)
    place(fx, pan(click(0.9, 2600), 0.2), 57.15)                         # tap the value
    place(fx, pan(w(0.6, 0.7, 400, 5000), 0.1), 57.45)                   # original report slides up
    place(fx, pan(tick(0.7, 2349), 0.1), 58.2)
    place(fx, pan(w(0.5, 0.5, 400, 4000), 0), 59.8)
    for k in range(7):
        place(fx, pan(key(0.7), 0), 60.5 + k * 0.06)
    for i in range(3):
        place(fx, pan(pop(0.6, 560 + 80 * i), 0.2), 61.05 + i * 0.1)
    place(fx, pan(w(0.5, 0.5, 300, 3000), 0), 62.5)
    tt, d = 65.3, 0.24
    while tt < 66.7:
        place(fx, pan(click(0.45, 4200), 0.1), tt)
        tt += d
        d = max(0.07, d * 0.85)
    place(fx, pan(S.impact(0.35), 0), 65.5)
    place(fx, pan(w(1.0, 0.7, 200, 3000, rev=True), 0), 65.95)
    place(fx, pan(S.impact(0.6), 0), 66.95)
    place(fx, S.reverb(pan(S.shimmer(3.5, 1.0, 86), 0), 0.55), 67.4)
    return fx


def main():
    v = voice()
    m = score()
    fx = design()
    ve = np.sqrt(sosfiltfilt(butter(1, 4, "lp", fs=SR, output="sos"), v[:, 0] ** 2) + 1e-10)
    duck = 1 - 0.62 * np.clip((20 * np.log10(ve) + 50) / 20, 0, 1)
    duck = sosfiltfilt(butter(1, 3, "lp", fs=SR, output="sos"), duck)
    m = m / (np.max(np.abs(m)) + 1e-9) * 10 ** (-9 / 20)
    mix = v + m * duck[:, None] * 0.85 + fx * 0.9
    t = T(N)
    mix *= np.clip(t / 0.6, 0, 1)[:, None] * np.clip((DUR - t) / 2.0, 0, 1)[:, None]
    peak = np.max(np.abs(mix))
    mix = np.tanh(mix / max(peak, 1e-9) * 1.15) / np.tanh(1.15) * 10 ** (-1.0 / 20)
    os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
    wavfile.write(os.path.join(HERE, "work", "mix.wav"), SR, (mix * 32767).astype(np.int16))
    sp = v[:, 0]
    hop = SR // 10
    V = np.array([np.sqrt(np.mean(sp[i:i + hop] ** 2)) for i in range(0, len(sp) - hop, hop)])
    M = np.array([np.sqrt(np.mean((m[i:i + hop, 0] * duck[i:i + hop] * 0.85) ** 2)) for i in range(0, len(sp) - hop, hop)])
    on = V > 10 ** (-35 / 20)
    print("peak", round(peak, 3), "voice", round(20 * np.log10(V[on].mean()), 1), "dB  music under speech",
          round(20 * np.log10(M[on].mean()), 1), "dB")


if __name__ == "__main__":
    main()
