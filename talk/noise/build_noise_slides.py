"""Noise slides for the Biohub Digital Twin talk (15 Dec 2026), built on a copy of Colin's v02 deck.

    /Users/cophus/miniconda3/bin/python3 build_noise_slides.py [--tag cell1000s_rowc]

Writes Talks/2026_CZI_cryoET/noise/noise_v01.pptx with two slides:
  "Noise: Poisson, Solvent, and Crowding"       (main line)
  "Detection: Finite Dose Poisson Statistics"   (backup)
The v02 deck is read, never written. Figures come from fig_noise_scaling.py, fig_crossover_dose.py
and fig_poisson.py in this folder; numbers for the notes from $ICECORE_DATA/talk/noise/<tag>_terms.npz.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pptx import Presentation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pptx_helpers import B, GRAY, notes, pic, text  # noqa: E402

TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET")
DECK = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
OUT_DIR = TALK / "noise"
MAIN = "Noise: Poisson, Solvent, and Crowding"
BACKUP = "Detection: Finite Dose Poisson Statistics"


def find(prs, title):
    return next(s for s in prs.slides if s.shapes.title is not None and s.shapes.title.text.strip() == title)


def keep_only(prs, keep):
    ids = prs.slides._sldIdLst
    keep_ids = [s.slide_id for s in keep]
    for sid in list(ids):
        if sid.id not in keep_ids:
            prs.part.drop_rel(sid.rId)
            ids.remove(sid)
    for sid in sorted(list(ids), key=lambda e: keep_ids.index(e.id)):
        ids.remove(sid)
        ids.append(sid)


def main_slide(prs, numbers):
    s = find(prs, MAIN)
    pic(s, OUT_DIR / "noise_scaling.png", (0.35, 1.0, 12.6, 4.3), "Noise against thickness", valign="t")
    text(s, 0.55, 5.35, 12.4, 1.3, [
        B("Counting noise grows as e", {"text": "t/L", "sup": True}, " / dose; solvent and crowding grow with thickness",
          size=20),
        B("Single tomogram: a model is adequate if its error is below the noise of one tilt", size=20),
        B("Averaging: N", {"text": "max", "sub": True}, " = noise / error, the number of particles before the error shows",
          size=20),
    ], name="Bullets")
    text(s, 0.55, 6.62, 12.4, 0.3, "Not simulated: beam damage, charging, detector DQE and MTF. "
         "Errors in defocus, tilt and alignment do not average down.", size=14, color=GRAY, name="Not simulated")
    notes(s, numbers["main_notes"])
    return s


def backup_slide(prs, numbers):
    s = find(prs, BACKUP)
    pic(s, OUT_DIR / "poisson_dose.png", (0.35, 1.05, 6.3, 6.3), "Poisson images", halign="l", valign="t")
    pic(s, OUT_DIR / "crossover_dose.png", (6.9, 1.05, 6.1, 4.45), "Crossover dose", valign="t")
    text(s, 7.0, 5.65, 6.0, 1.5, [
        B("Counts are Poisson: the variance equals the mean", size=18),
        B("Noise power 1/(D⟨I", {"text": "zlp", "sub": True}, "⟩) from one noiseless run", size=18),
        B("Above the crossover, more dose does not help", size=18),
    ], name="Bullets")
    notes(s, numbers["backup_notes"])
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="cell1000s_rowc")
    ap.add_argument("--numbers", default=None, help="JSON with the speaker notes (default: noise/<tag>_notes.json)")
    ap.add_argument("--out", default=str(OUT_DIR / "noise_v01.pptx"))
    args = ap.parse_args()
    numbers = json.loads(Path(args.numbers or OUT_DIR / f"notes_{args.tag}.json").read_text())
    prs = Presentation(str(DECK))
    keep = [main_slide(prs, numbers), backup_slide(prs, numbers)]
    keep_only(prs, keep)
    prs.save(args.out)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
