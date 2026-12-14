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
import re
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


def P(*parts, size=18, space=6, color="000000"):
    """Plain sentence paragraph (no bullet): parts are str or run dicts."""
    return {"runs": [{"text": x} if isinstance(x, str) else x for x in parts], "size": size, "color": color,
            "space_before": space}


def m(x, **kw):
    """Math run in Cambria Math, italic unless upright=True."""
    return {"text": x, "font": MATH, "italic": not kw.get("upright"), "sup": kw.get("sup", False)}


def main_slide(prs, notes_json, num):
    s = find(prs, MAIN)
    L = round(num["L_nm"], -1)
    text(s, 0.55, 0.98, 12.4, 0.85, [
        P("Crowding: all other molecules and membranes in the beam path. Solvent: random water positions.",
          space=0),
        P("Shot noise of one tilt grows as ", m("exp(", upright=True), m("t"), m("/", upright=True), m("L"),
          m(")", upright=True), ", for thickness ", m("t"), " and zero-loss attenuation length ", m("L"),
          f" = {L:.0f} nm."),
    ], name="Definitions")
    pic(s, OUT_DIR / "noise_scaling.png", (0.45, 1.85, 12.4, 4.4), "Noise against thickness", valign="t")
    text(s, 0.55, 6.33, 12.4, 0.45, [B(finding(num), size=20)], name="Take home")
    rich_notes(s, notes_json["main_notes"])
    return s


SUBS = re.compile(r"(L_in|L_out|I_zl|P_solvent|P_crowding)")


def rich_notes(s, t):
    """Speaker notes, one paragraph per line, with real subscripts for L_in, L_out and I_zl."""
    tf = s.notes_slide.notes_text_frame
    tf.text = ""
    for i, line in enumerate(t.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for part in SUBS.split(line):
            if not part:
                continue
            if SUBS.fullmatch(part):
                base, sub = part.split("_")
                p.add_run().text = base
                r = p.add_run()
                r.text = sub
                r._r.get_or_add_rPr().set("baseline", "-25000")
            else:
                p.add_run().text = part


def finding(num):
    """The take-home line from the numbers: where crowding reaches the shot noise of one tilt (within 10%)."""
    t = num["thickness_nm"]
    shot = num["shot_noise"]
    ratio = {b: [c / s_ for c, s_ in zip(num[b]["crowding"], shot)] for b in ("20A", "7A", "3A")}
    near = [t[k] for k, r in enumerate(ratio["20A"]) if r >= 0.9]
    if not near:
        return "Shot noise of one tilt is larger than crowding in every band"
    span = f"{min(near):g} nm" if min(near) == max(near) else f"{min(near):g}–{max(near):g} nm"
    rest = max(max(ratio["7A"]), max(ratio["3A"]))
    tail = ", not at 7 or 3 Å" if rest < 0.9 else ""
    return f"Crowding reaches the shot noise of one tilt at 20 Å in {span} lamellae{tail}"


def backup_slide(prs, notes_json):
    s = find(prs, BACKUP)
    pic(s, OUT_DIR / "poisson_dose.png", (0.35, 1.05, 4.6, 5.85), "Poisson images", halign="l", valign="t")
    text(s, 5.15, 0.98, 7.8, 1.4, [
        P("Crossover dose: shot noise of one tilt = solvent + crowding noise.", space=0),
        P("U shape: thin lamellae have little sample noise; thick ones lose most zero-loss electrons."),
        P("Shot noise of one tilt is free: one noiseless image gives any dose."),
    ], name="Definitions")
    pic(s, OUT_DIR / "crossover_dose.png", (5.15, 2.45, 7.8, 3.8), "Crossover dose", valign="t")
    text(s, 5.15, 6.33, 7.8, 0.45, [B("Above the crossover dose, the sample noise sets the floor", size=20)],
         name="Take home")
    rich_notes(s, notes_json["backup_notes"])
    return s


def line_report(prs):
    """Lines each sentence paragraph takes, measured with the real fonts (check_text.py)."""
    sys.path.insert(0, "/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent")
    import check_text as C
    for i, sl in enumerate(prs.slides, 1):
        for sh in sl.shapes:
            if sh.name != "Definitions":
                continue
            w = sh.width / 914400
            for p in sh.text_frame.paragraphs:
                runs = [(t, "Arial", b, z) for t, _, b, z in C.para_runs(p, 18, "Arial")]
                need = C.width_in(runs)
                print(f"slide {i} {sh.name:11s} {need / w:4.2f} lines: {p.text[:70]}")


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
    line_report(prs)
    prs.save(args.out)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
