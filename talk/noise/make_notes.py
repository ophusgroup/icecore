"""Numbers and speaker notes for the noise slides, from noise_terms.py output.

    python make_notes.py <tag> [--dose 3] [--series 120]

Writes Talks/2026_CZI_cryoET/noise/notes_<tag>.json (speaker notes) and numbers_<tag>.json.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/noise")


def sig(x, n=2):
    return float(f"{x:.{n}g}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--series", type=float, default=120.0)
    args = ap.parse_args()
    d = np.load(DATA / "talk" / "noise" / f"{args.tag}_terms.npz")
    t = d["thicknesses"] / 10.0                       # nm
    I = d["mean_I"]
    # attenuation length from <I_zlp> = exp(-t/L), least squares through the origin in log
    L = float(np.sum(t * t) / np.sum(t * -np.log(I)))
    num = dict(tag=args.tag, thickness_nm=t.tolist(), mean_I_zlp=[sig(x, 3) for x in I], L_nm=sig(L, 3))
    bands = [b for b in ("20A", "7A", "3A") if f"band{b}_solvent" in d]
    shot = 1.0 / (args.dose * I)
    num["shot_noise"] = [sig(x) for x in shot]
    for b in bands:
        sol, cell = d[f"band{b}_solvent"], d[f"band{b}_cell"]
        num[b] = dict(solvent=[sig(x) for x in sol], crowding=[sig(x) for x in cell],
                      crowding_window=[sig(x) for x in d[f"band{b}_cell_win"]],
                      crossover_dose=[sig(x) for x in 1.0 / (I * (sol + cell))],
                      solvent_slope=sig(np.polyfit(np.log(t[:4]), np.log(sol[:4]), 1)[0], 2),
                      crowding_slope=sig(np.polyfit(np.log(t[:4]), np.log(np.maximum(cell[:4], 1e-30)), 1)[0], 2),
                      larger_than_shot=[["shot", "solvent", "crowding"][int(np.argmax([c, s_, k]))]
                                        for c, s_, k in zip(shot, sol, cell)])
    (TALK / f"numbers_{args.tag}.json").write_text(json.dumps(num, indent=1))

    ks = [i for i, x in enumerate(t) if x in (50, 200, 800)]
    tt = "/".join(f"{t[k]:g}" for k in ks)

    def vals(xs):
        return "/".join(f"{xs[k]:g}" for k in ks)

    def lab(b):
        return b.replace("A", " Å")

    rmax = max(c / s_ for b in ("7A", "3A") if b in num for c, s_ in zip(num[b]["crowding"], num["shot_noise"]))

    main = "\n".join([
        "- Noise power: power spectrum of the contrast image (Å²), band mean. 300 kV, energy filtered, "
        "10 mrad aperture, 3 µm underfocus at the mid-plane",
        f"- Shot noise of one tilt: 1/(D⟨I_zl⟩), D = {args.dose:g} e/Å² (whole series 100 to 150 e/Å²). "
        "Solvent: same molecules, two water seeds. Crowding: full cell minus target-only cell, same water",
        f"- L: 1/L = 1/L_in + 1/L_out, {L:.0f} nm fit to this cell (10 mrad, 15 eV slit). L_in = 395 nm, "
        "inelastic (Rice et al. 2018). L_out = 1.21 to 1.23 µm, elastic outside 10 mrad (golden tests). "
        "Pure ice at 14 mrad, 20 eV slit: 344 nm in this model, 7% above the 322 nm measured by Rice et al. 2018 "
        "(physics_ladder/aperture_loss_vs_angle.py)",
        f"- 20 Å band at {tt} nm: shot {vals(num['shot_noise'])}, crowding {vals(num['20A']['crowding'])}, "
        f"solvent {vals(num['20A']['solvent'])} Å². Crowding and solvent grow about as t (slopes "
        f"{num['20A']['crowding_slope']:g}, {num['20A']['solvent_slope']:g}). At 7 and 3 Å, crowding is at most "
        f"{rmax:.0%} of the shot noise of one tilt",
        "- Not included: damage, charging, detector DQE. Scene water has about 2× the density fluctuations of "
        f"liquid water at 8 to 25 Å. Procedural cell, 250 mg/mL. Run {args.tag}, absorptive multislice",
    ])
    backup = "\n".join([
        "- Crossover dose D* = 1/(⟨I_zl⟩ (P_solvent + P_crowding)) ∝ exp(t/L) / t, lowest near t = L",
        "- " + "; ".join(f"{lab(b)}: " + ", ".join(f"{x:g}" for x in num[b]["crossover_dose"]) for b in bands)
        + " e/Å² at " + ", ".join(f"{x:g}" for x in t) + " nm",
        "- Images: absorptive multislice, 300 kV, energy filtered, 10 mrad aperture, 3 µm underfocus at the "
        f"mid-plane; 3.9 Å pixels, 56 nm field. One noiseless image, Poisson sampled at {args.dose:g} e/Å², "
        "so any dose costs no extra simulation",
        "- Detector DQE below 1 raises the crossover by 1/DQE",
    ])
    (TALK / f"notes_{args.tag}.json").write_text(json.dumps(dict(main_notes=main, backup_notes=backup), indent=1))
    print(json.dumps(num, indent=1))


if __name__ == "__main__":
    main()
