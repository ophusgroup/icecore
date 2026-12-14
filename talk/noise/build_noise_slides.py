"""Noise slides for the Biohub Digital Twin talk (15 Dec 2026), built on a copy of Colin's v02 deck.

    /Users/cophus/miniconda3/bin/python3 build_noise_slides.py [--tag cell1000m_rowc]

Writes ~/data/icecore/talk/noise/draft.pptx (or --out) with two slides:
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
from pptx_helpers import MATH, B, notes, pic, text  # noqa: E402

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


def main_slide(prs, notes_json, num):
    s = find(prs, MAIN)
    pic(s, OUT_DIR / "noise_scaling.png", (0.35, 1.0, 12.6, 3.85), "Noise against thickness", valign="t")
    L = round(num["L_nm"], -1)
    i = lambda x: {"text": x, "font": MATH, "italic": True}           # noqa: E731
    text(s, 0.55, 4.95, 12.4, 1.9, [
        B("Shot noise of one 3 e/Å² tilt grows as ", {"text": "e", "font": MATH},
          {"text": "t/L", "font": MATH, "italic": True, "sup": True}, "; ", i("L"),
          f" = {L:.0f} nm, the zero-loss attenuation length", size=20),
        B("Crowding: noise from all other molecules and membranes in the beam path", size=20),
        B("Solvent: noise from the random positions of the water molecules", size=20),
        B(finding(num), size=20),
    ], name="Bullets")
    notes(s, notes_json["main_notes"])
    return s


def finding(num):
    """One line from the numbers: where crowding beats shot noise, per band."""
    t = num["thickness_nm"]
    over = {b: [t[k] for k, w in enumerate(num[b]["larger_than_shot"]) if w != "shot"] for b in ("20A", "7A", "3A")}
    if over["20A"]:
        lo, hi = min(over["20A"]), max(over["20A"])
        rest = [b.replace("A", "") for b in ("7A", "3A") if not over[b]]
        tail = f"; shot noise is larger at {' and '.join(rest)} Å" if rest else ""
        return f"At 20 Å, crowding is larger than shot noise from {lo:g} to {hi:g} nm{tail}"
    return "Shot noise is the largest term in every band at 3 e/Å² per tilt"


def backup_slide(prs, notes_json):
    s = find(prs, BACKUP)
    pic(s, OUT_DIR / "poisson_dose.png", (0.35, 1.05, 4.6, 5.85), "Poisson images", halign="l", valign="t")
    pic(s, OUT_DIR / "crossover_dose.png", (5.0, 1.0, 7.95, 4.55), "Crossover dose", valign="t")
    text(s, 5.15, 5.65, 7.8, 1.3, [
        B("Crossover: the dose where shot noise equals the sample noise", size=18),
        B("U shape: thin, little sample noise; thick, few zero-loss electrons", size=18),
        B("Above the crossover dose, the sample sets the noise floor", size=18),
    ], name="Bullets")
    notes(s, notes_json["backup_notes"])
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="cell1000m_rowc")
    ap.add_argument("--numbers", default=None, help="JSON with the speaker notes (default: noise/<tag>_notes.json)")
    ap.add_argument("--out", default=str(Path.home() / "data/icecore/talk/noise/draft.pptx"))
    args = ap.parse_args()
    notes_json = json.loads(Path(args.numbers or OUT_DIR / f"notes_{args.tag}.json").read_text())
    num = json.loads((OUT_DIR / f"numbers_{args.tag}.json").read_text())
    prs = Presentation(str(DECK))
    keep = [main_slide(prs, notes_json, num), backup_slide(prs, notes_json)]
    keep_only(prs, keep)
    prs.save(args.out)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
