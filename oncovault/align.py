"""Forced-align the OncoVault narration script (per pause-delimited segment) -> work/words.json [{w,s,e}]."""
import json, re
import numpy as np
from pocketsphinx import Decoder
from scipy.io import wavfile

SEGS = [
 (0.09, 2.66, "In cancer care, every detail matters:"),
 (3.04, 7.40, "diagnosis, staging, biomarkers, every line of treatment."),
 (7.89, 10.29, "But these details rarely live in one place."),
 (10.66, 12.13, "Blood reports on the phone."),
 (12.44, 16.27, "Scans in hospital portals. Pathology reports in emails."),
 (16.60, 18.53, "Prescriptions in physical folders."),
 (18.93, 21.07, "Different records. Different places."),
 (21.35, 22.94, "And they rarely speak to each other."),
 (23.41, 30.24, "Clinicians spend precious consultation time searching through stacks of paper, and sometimes key details may be overlooked."),
 (30.63, 39.22, "That's why we created OncoVault, a cancer intelligence platform for India, to bring every patient's cancer journey into one secure place."),
 (39.59, 42.28, "Just snap a photo or upload a PDF from your phone."),
 (42.69, 50.96, "No renaming. No sorting by date. OncoVault does it for you, and organises everything into one clear, chronological timeline."),
 (51.37, 58.61, "It tracks tumour markers, treatments, scans and key biomarkers, and every detail links back to its original report."),
 (59.00, 61.41, "Patients spend less time searching for documents."),
 (61.70, 65.63, "Doctors understand years of medical history in under 60 seconds."),
 (66.02, 66.70, "OncoVault."),
 (67.02, 69.13, "One patient. One treatment timeline."),
 (69.56, 70.94, "Powered by BigOHealth."),
]
PRON = {"oncovault": "AA NG K OW V AO L T", "bigohealth": "B IH G OW HH EH L TH", "pdf": "P IY D IY EH F",
        "tumour": "T UW M ER", "biomarkers": "B AY OW M AA R K ER Z", "organises": "AO R G AH N AY Z AH Z",
        "60": "S IH K S T IY", "clinicians": "K L IH N IH SH AH N Z"}
sr, a = wavfile.read("work/narr16k.wav")
d = Decoder(samprate=16000, beam=1e-80, pbeam=1e-80, wbeam=1e-60)
out = []
for s0, e0, text in SEGS:
    disp = text.split()
    toks = [re.sub(r"[^a-z0-9']", "", w.lower()) for w in disp]
    for t in set(toks):
        if d.lookup_word(t) is None:
            if t in PRON:
                d.add_word(t, PRON[t], True)
            else:
                print("MISSING", t)
    pad = 0.12
    i0, i1 = int(max(0, s0 - pad) * sr), int((e0 + pad) * sr)
    d.set_align_text(" ".join(toks))
    d.start_utt(); d.process_raw(a[i0:i1].tobytes(), full_utt=True); d.end_utt()
    seg = [x for x in d.seg() if x.word not in ("<s>", "</s>", "<sil>", "[NOISE]")]
    b = i0 / sr
    if len(seg) != len(toks):
        print("FALLBACK", text, len(seg), len(toks))
        ts = np.linspace(s0, e0, len(disp) + 1)
        out += [dict(w=w, s=round(ts[k], 3), e=round(ts[k + 1], 3)) for k, w in enumerate(disp)]
        continue
    out += [dict(w=w, s=round(b + x.start_frame / 100, 3), e=round(b + (x.end_frame + 1) / 100, 3)) for x, w in zip(seg, disp)]
json.dump(out, open("work/words.json", "w"), indent=0)
for o in out: print(f"{o['s']:6.2f} {o['e']:6.2f} {o['w']}")
