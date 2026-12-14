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
    for b in ("20A", "4A"):
        sol, cell = d[f"band{b}_solvent"], d[f"band{b}_cell"]
        cnt = 1.0 / (args.dose * I)
        num[b] = dict(counting=[sig(x) for x in cnt], counting_series=[sig(x) for x in 1.0 / (args.series * I)],
                      solvent=[sig(x) for x in sol], crowding=[sig(x) for x in cell],
                      crossover_dose=[sig(x) for x in 1.0 / (I * (sol + cell))],
                      solvent_slope=sig(np.polyfit(np.log(t[:4]), np.log(sol[:4]), 1)[0], 2),
                      crowding_slope=sig(np.polyfit(np.log(t[:4]), np.log(np.maximum(cell[:4], 1e-30)), 1)[0], 2),
                      dominant=[["counting", "solvent", "crowding"][int(np.argmax([c, s_, k]))]
                                for c, s_, k in zip(cnt, sol, cell)])
    (TALK / f"numbers_{args.tag}.json").write_text(json.dumps(num, indent=1))

    def row(b, k):
        n = num[b]
        return (f"{t[k]:g} nm: counting {n['counting'][k]:g}, solvent {n['solvent'][k]:g}, "
                f"crowding {n['crowding'][k]:g} A^2; crossover {n['crossover_dose'][k]:g} e/A^2")

    ks = [i for i, x in enumerate(t) if x in (50, 200, 800)] or list(range(len(t)))
    main = "\n".join([
        "What the noise floor of one tilt image is made of, and how each part scales. A forward model only has "
        "to be accurate to below this floor.",
        "",
        "All curves are noise power (power spectrum of the contrast image, A^2), averaged over a band near "
        "20 A (16-25 A) and near 4 A (3.2-5 A), of the energy-filtered image at 300 kV, 3 um underfocus, "
        f"10 mrad aperture. Run {args.tag} (cell1000 scene, 1000 A field). Defocus is measured at the lamella mid-plane, where the "
        "reference targets sit: the exit wave is propagated back to the mid-plane before the lens transfer.",
        "",
        f"Dose: {args.dose:g} e/A^2 per tilt, the dose our adequacy rule uses. A whole tilt series is typically "
        "100 to 150 e/A^2, often near 120 e/A^2; 30 e/A^2 would be closer to a single-particle exposure.",
        "",
        f"Counting (Poisson) noise: 1/(D <I_zlp>). No repeated runs: the variance equals the mean. "
        f"<I_zlp> = e^(-t/L), with L = {num['L_nm']:g} nm fitted to the simulated zero-loss fraction of this "
        "scene. The forward model uses an inelastic mean free path of 395 nm for ice (Rice et al. 2018, 15 eV "
        "slit) and loses the elastic scattering outside the 10 mrad aperture; the cell is denser than ice, so L "
        "is shorter than for pure ice. Counting noise therefore grows as e^(t/L)/D.",
        f"Solvent noise: same molecules, new water seed; PSD of (c1 - c2)/sqrt2. Log-log slope against thickness "
        f"(25-200 nm): {num['20A']['solvent_slope']:g} near 20 A, {num['4A']['solvent_slope']:g} near 4 A "
        "(slope 1 means proportional to thickness). Independent of dose.",
        f"Crowding: full scene minus the target-only scene (same water, so the water cancels): every other "
        f"macromolecule and membrane overlapping in projection. Slope {num['20A']['crowding_slope']:g} near 20 A, "
        f"{num['4A']['crowding_slope']:g} near 4 A. Independent of dose.",
        "",
        "Finding: near 20 A, solvent plus crowding equal or exceed the counting noise of one tilt from 100 to 400 nm "
        "(crossover dose at or below 3 e/A^2). Near 4 A, counting noise dominates at every thickness at 3 e/A^2, "
        "with solvent and crowding each a third to a half of it at 200 to 400 nm. Counting noise grows exponentially "
        "and the sample noise about linearly, so counting wins again at 800 nm.",
        "",
        "Near 20 A: " + "; ".join(row("20A", k) for k in ks) + ".",
        "Near 4 A: " + "; ".join(row("4A", k) for k in ks) + ".",
        "",
        "Caveats: the scene water has density fluctuations at 8 to 25 A about twice those of liquid water (scene "
        "README), so solvent noise near 20 A is likely too high; it stays well below crowding there. Crowding comes "
        "from a procedural cell (250 mg/mL macromolecules in the cytoplasm, generic protein pool, random placement, "
        "pure POPC membranes) and is averaged over the 1000 A field, which includes the nuclear envelope; inside a "
        "window around the 20S proteasome target it is within a factor of two of the field average.",
        "",
        "Adequate error (the definition the ladder and the grid use): N_max = P_noise / P_err in the band. "
        "Single tomogram near 20 A: adequate if N_max >= 1, error below the noise of one tilt (each tilt fills "
        "its own central section in 3D, so per-tilt dose is the right comparison). Subtomogram averaging near "
        "4 A: noise averages down as 1/N over N particles, an error that repeats in every copy does not, so "
        "the model is adequate if N_max exceeds the number of particles averaged. P_noise is counting noise "
        "only, which is conservative: solvent and crowding raise the floor.",
        "",
        "Not simulated: beam damage, beam-induced motion and charging; detector DQE, MTF and coincidence loss "
        "(divide counting noise by DQE(q)); unfiltered imaging (inelastic electrons add counts with little "
        "signal). Mismatch between model and experiment in defocus, tilt, alignment and thickness behaves like "
        "noise in one image but does not average down.",
    ])
    backup = "\n".join([
        "Finite dose: counts per detector pixel are Poisson with mean D <I> a^2 (a = pixel size), so the "
        "variance equals the mean and the noise power of the contrast image is 1/(D <I>). One noiseless forward "
        "run gives the image at every dose.",
        "Images: 300 kV, energy filtered, 3 um underfocus measured at the lamella mid-plane, 10 mrad aperture, "
        "3.9 A pixels, 56 nm field with the outer nuclear membrane and the edge of the mid-plane vesicle. "
        f"Left: noiseless; right: the same image Poisson sampled at {args.dose:g} e/A^2, the dose of one tilt. "
        "A whole tilt series is typically 100 to 150 e/A^2, often near 120 e/A^2. Thicker lamellae also lose "
        "the vesicle under crowding.",
        "Crossover dose: D* = 1/(<I_zlp> (P_solvent + P_crowding)). Below D*, counting noise dominates and "
        "more dose helps; above D*, the sample itself dominates.",
        "Near 20 A: " + ", ".join(f"{t[k]:g} nm {num['20A']['crossover_dose'][k]:g}" for k in range(len(t))) + " e/A^2.",
        "Near 4 A: " + ", ".join(f"{t[k]:g} nm {num['4A']['crossover_dose'][k]:g}" for k in range(len(t))) + " e/A^2.",
        "Detector DQE below one raises counting noise by 1/DQE(q) and moves the crossover up by the same factor.",
    ])
    (TALK / f"notes_{args.tag}.json").write_text(json.dumps(dict(main_notes=main, backup_notes=backup), indent=1))
    print(json.dumps(num, indent=1))


if __name__ == "__main__":
    main()
