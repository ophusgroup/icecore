"""Numbers for the backup slide "Beam Effects: Model Choices Over a Tilt Series", from saved data only.

    python beam_ladder.py [--analysis FILE] [--thickness 1000] [--compare FILE]

Error = error power / shot noise power of one tilt (3 e/A^2, energy filtered), band means over the
20, 7 and 3 A bands of talk/deck/CONVENTIONS.md, as on every slide. Tilt series: 41 tilts of 3 e/A^2,
10 frames each; tilt n spans doses 3(n-1) to 3n, "last tilt" is tilt 41 (120 to 123 e/A^2).

Inputs (no new simulation):
* forward analysis.npz of the corrected-water 100 nm benchmark (cell1000mip_rowc, rung 5, 3 um underfocus at the
  mid-plane, two water seeds): per q bin, the shot noise of one tilt, psd_signal (what both water seeds share:
  proteins and mean water) and psd_solvent (one seed's water texture, PSD((c1 - c2)/sqrt 2)).
* compare.json of the first-tilt motion run (cell1000_t1000_first, 100 nm, one L40S): measured tilt-1 errors.
* cost_model.json (fig_cost.py): seconds per tilt.

Damage, "none" against the Grant and Grigorieff envelope (analytic): the signal fades as
A(q, N) = mean over the 10 frames of exp(-N_f / 2 Ne(q)), Ne(q) = 0.245 q^-1.665 + 2.81 e/A^2 (critical dose:
the dose that leaves 1/e of the amplitude ... of exp(-N/2Ne), i.e. 1/e^(1/2) per Ne), so leaving damage out costs
psd_signal (1 - A)^2. Applied to the shared signal only, not to the water texture.
Water, "same water every tilt" (estimate): water atoms diffuse with mean square 1.1 A^2 per e/A^2 in 3D
(0.37 per axis; McMullan 2015), so the water texture at q keeps a correlation c = exp(-2 pi^2 q^2 0.37 dN) after a
dose dN. This keeps the structure of the liquid (the texture power stays psd_solvent); two independent draws are
the limit c = 0. A static draw made at dose 0, against the mean of the 10 frames of tilt n (frame doses N_f), costs
psd_solvent [1 - 2 mean_f c(N_f) + mean_fg c(|N_f - N_g|)]: "same water every tilt" at tilt n, and at n = 1 also
"new water per tilt" (stationary estimate, to set beside the per-atom run of compare.json).
Writes beam_ladder.json.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import common as C
from motion_model import critical_exposure

BANDS = {"20A": (1 / 25, 1 / 16), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}
S_AXIS = 0.37            # A^2 per e/A^2 per axis (1.1 in 3D)
DOSE, FRAMES, TILTS = 3.0, 10, 41


def frame_doses(tilt):
    return DOSE * (tilt - 1) + DOSE * (np.arange(FRAMES) + 0.5) / FRAMES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default=str(C.DATA / "forward" / "runs" / "cell1000mip_rowc" / "analysis.npz"))
    ap.add_argument("--thickness", type=int, default=1000, help="A; the slide uses the 100 nm lamella")
    ap.add_argument("--compare", default=str(C.CACHE / "mallard" / "cell1000_t1000_first" / "compare.json"))
    args = ap.parse_args()
    a = np.load(args.analysis)
    t = args.thickness
    q = a["q"]
    shot = float(a[f"shot_{t}"])
    sig, sol = a[f"psd_signal_{t}"], a[f"psd_solvent_{t}"]
    ref = a[f"psd_ref_{t}"]
    i_t = list(a["thicknesses"]).index(float(t))

    def band(psd):
        return {b: float(psd[(q >= lo) & (q < hi)].mean() / shot) for b, (lo, hi) in BANDS.items()}

    # band means from the per-bin spectra must match the stored band values (same rings)
    check = {b: (band(sig)[b], float(a[f"band_{b}_signal"][i_t] / a[f"band_{b}_shot"][i_t])) for b in BANDS}

    Ne = critical_exposure(q)
    env = lambda tilt: np.mean([np.exp(-N / (2 * Ne)) for N in frame_doses(tilt)], axis=0)   # noqa: E731
    damage_none = {f"tilt_{n}": band(sig * (1 - env(n)) ** 2) for n in (1, 2, 3, 5, 10, 20, TILTS)}
    damage_none_whole_image_tilt1 = band(ref * (1 - env(1)) ** 2)    # as compare.py, water texture included
    damage_first_tilt_over_10pct = {b: next((n for n in range(1, TILTS + 1)
                                              if band(sig * (1 - env(n)) ** 2)[b] >= 0.1), None) for b in BANDS}

    corr = lambda dN: np.exp(-2 * math.pi ** 2 * q ** 2 * S_AXIS * dN)          # noqa: E731

    def static_vs_frames(n, n0=0.0):
        """Water texture drawn at dose n0, against the mean of the 10 frames of tilt n (stationary estimate)."""
        Nf = frame_doses(n)
        return sol * (1 - 2 * np.mean([corr(N - n0) for N in Nf], axis=0)
                      + np.mean([[corr(abs(x - y)) for y in Nf] for x in Nf], axis=(0, 1)))
    same_water = {f"tilt_{n}": band(static_vs_frames(n)) for n in (1, 2, 3, 5, 10, 20, TILTS)}
    two_draws_decorrelation = {f"tilt_{n}": band(2 * sol * (1 - corr(DOSE * (n - 1)))) for n in (2, 3, 10, TILTS)}
    first_over = {}
    for b in BANDS:
        first_over[b] = next((n for n in range(1, TILTS + 1) if band(static_vs_frames(n))[b] >= 0.1), None)
    within = static_vs_frames(1)
    centers = {"20A": 1 / 20, "7A": 1 / 7, "3A": 1 / 3}
    one_over_e = {b: 1 / (2 * math.pi ** 2 * k ** 2 * S_AXIS) for b, k in centers.items()}

    # local in-plane motion (Kong et al. 2026, lamellae, after full-frame alignment): a smooth field, so within one
    # patch of 100 to 200 nm everything (protein and water) shifts together. Estimate: the patch drifts A in a
    # straight line over the 10 frames of a tilt, random direction; a static tilt aligned to the mean position.
    th = np.linspace(0, math.pi, 64, endpoint=False)
    def local_drift(A):
        u = A * ((np.arange(FRAMES) + 0.5) / FRAMES - 0.5)
        ph = np.exp(2j * math.pi * q[:, None, None] * np.cos(th)[None, :, None] * u[None, None, :]).mean(axis=2)
        return ref * (np.abs(ph - 1) ** 2).mean(axis=1)
    local_motion = {f"{A}A_per_tilt": band(local_drift(A)) for A in (1, 2, 6, 20)}

    cmp = json.loads(Path(args.compare).read_text())
    M = cmp["models"]
    cost = json.loads((C.HERE / "cost_model.json").read_text())
    out = dict(
        source=dict(analysis=args.analysis, thickness_A=t, compare=args.compare),
        band_check_signal=check,
        signal=band(sig), water_texture=band(sol), two_water_draws=band(2 * sol),
        critical_dose_band_centre={b: float(critical_exposure(k)) for b, k in centers.items()},
        amplitude_left={f"N_{N}": {b: float(math.exp(-N / (2 * critical_exposure(k)))) for b, k in centers.items()}
                        for N in (3, 9, 30, 120)},
        damage_none_vs_envelope=damage_none, damage_first_tilt_over_10pct=damage_first_tilt_over_10pct,
        damage_none_vs_envelope_whole_image_tilt1=damage_none_whole_image_tilt1,
        damage_none_vs_envelope_compare_tilt1=cmp["envelope_vs_static"],
        measured_tilt1=dict(damage_none=M["damage"]["aligned_vs_static"], damage_envelope=M["damage"]["aligned_vs_envelope"],
                            water_static=M["water"]["aligned_vs_static"], tilt2=M["bend2"]["aligned_vs_static"],
                            tilt10=M["bend10"]["aligned_vs_static"], charge=M["charge"]["aligned_vs_static"]),
        same_water_every_tilt=same_water, same_water_first_tilt_over_10pct=first_over,
        tilt1_water_vs_tilt_n_water_2draw_form=two_draws_decorrelation,
        water_dose_to_1_over_e=one_over_e,
        water_within_tilt_stationary_estimate=band(within),
        local_motion_linear_drift_estimate=local_motion,
        cost_s=dict(static=cost["one_tilt_s"]["static"], frames=cost["one_tilt_s"]["10 frames"],
                    make_water=cost["atoms_s"]["made_once_per_series_estimate"], per_frame=cost["per_frame_s"]["total"]),
    )
    (C.HERE / "beam_ladder.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
