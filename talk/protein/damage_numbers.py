"""Numbers for the backup slide "Sample: Radiation Damage, Ice and Protein": analytic estimates and reused values.

    python damage_numbers.py        (tempest venv, PYTHONPATH as make_all.sh)

Writes $ICECORE_DATA/talk/protein/damage.json. No simulation is run here.

Reused, not recomputed (talk/motion, beam_ladder.json and cost_model.json, from the motion session's L40S run):
the 20S proteasome signal in the 100 nm lamella per band (error / shot noise of one tilt), the water texture power,
the damage envelope amplitudes, "no damage" against the envelope at tilt 1 and 41, the envelope against atom
jumps at tilt 1, and the costs (34 s static tilt on one L40S; 10 frames 5.7x; new water about 3x).

Estimates made here (all labelled estimate on the slide):
- Specific damage: Asp/Glu carboxyls (C + 2 O each) and Met/Cys sulfur removed at random with probability
  p = 1 - exp(-N / Dc). Dc = 50 e/A^2 at 300 kV, read from Bartesaghi et al. 2014 (Glu/Asp density 10 to 26% lower
  in maps from 30 than from 10 e/A^2; for maps that average frames from 0 to N this needs Dc of about 30 to 100).
  Sulfur loss has no measured dose in cryo-EM; it is given the same Dc. Expected error power of one copy:
  A^2 S [p(1 - p) I + p^2 Ccoh], with S the 20S signal, A the envelope amplitude, I the share of the 20S
  scattering power (sum of f^2) in the removed atoms, and Ccoh the coherent share: (sum f / sum f)^2 at 20 A, where the
  removed atoms follow the molecule's shape, and I at 7 and 3 A. Lobato form factors, averaged over each band.
- Ice thinning: 100 A per 170 e/A^2 at 300 keV (Wright et al. 2006, as cited by McMullan et al. 2015). The water
  left out is a layer dt of random texture, so the error is (dt / t) x the water texture power of the 100 nm lamella.
- Bubble onset at 300 kV: published onsets at 100 and 120 keV scaled by the inelastic cross section, taken as
  proportional to 1 / beta^2.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

import common as C

MOTION = Path(__file__).resolve().parents[1] / "motion"
LOBATO = Path.home() / "repos/abTEM/abtem/parametrizations/data/lobato.json"
BANDS = {"20A": (16.0, 25.0), "7A": (5.6, 8.75), "3A": (2.4, 3.75)}
DOSE_PER_TILT = 3.0          # e/A^2, as the forward benchmark and the motion ladder (41 tilts, about 120 e/A^2)
TILTS = {"tilt_1": 3.0, "tilt_41": 120.0}
DC_CARBOXYL = 50.0           # e/A^2 at 300 kV, estimate from Bartesaghi 2014 (range 30 to 100)
THIN_A_PER_E = 100.0 / 170.0  # A of ice per e/A^2 at 300 keV (Wright 2006 via McMullan 2015)
T_ICE = 1000.0


def lobato_f2(symbols):
    """Band means of f(q) and f(q)^2 (2D annulus weights) for each element."""
    P = json.loads(LOBATO.read_text())
    out = {}
    for el in symbols:
        a, b = (np.asarray(x) for x in P[el])
        res = {}
        for band, (d0, d1) in BANDS.items():
            q = np.linspace(1 / d1, 1 / d0, 400)
            g2 = q[:, None] ** 2
            f = np.sum(a * (2 + b * g2) / (1 + b * g2) ** 2, axis=1)
            w = q / q.sum()
            res[band] = (float(np.sum(w * f)), float(np.sum(w * f * f)))
        out[el] = res
    return out


def beta2(kev):
    g = 1 + kev / 510.999
    return 1 - 1 / g ** 2


def main():
    L = json.loads((MOTION / "beam_ladder.json").read_text())
    cost = json.loads((MOTION / "cost_model.json").read_text())
    from icefwd.realscene import RealScene
    sc = RealScene("cell1000", 1, water_cache=False, root=str(C.SNAPSHOT)).sc
    Z = sc.template("proteasome_20S")["Z"].astype(np.int64)
    names = [str(x) for x in sc.template_beads("proteasome_20S")["name"]]          # one bead per residue
    n_asp, n_glu, n_met, n_cys = (names.count(r) for r in ("ASP", "GLU", "MET", "CYS"))
    sym = {1: "H", 6: "C", 7: "N", 8: "O", 16: "S", 17: "Cl", 12: "Mg", 19: "K"}
    counts = {sym[int(z)]: int(np.sum(Z == z)) for z in np.unique(Z)}
    ff = lobato_f2(counts)
    tot = {b: (sum(counts[e] * ff[e][b][0] for e in counts), sum(counts[e] * ff[e][b][1] for e in counts))
           for b in BANDS}
    n_carb = n_asp + n_glu
    groups = {"carboxyl": {"C": n_carb, "O": 2 * n_carb}, "sulfur": {"S": n_met + n_cys}, "hydrogen": {"H": counts["H"]}}
    share = {}
    for g, comp in groups.items():
        share[g] = {}
        for b in BANDS:
            f1 = sum(n * ff[e][b][0] for e, n in comp.items()) / tot[b][0]
            f2 = sum(n * ff[e][b][1] for e, n in comp.items()) / tot[b][1]
            # 20 A: the signal is the molecule's shape, so a random subset of atoms adds almost nothing on top of
            # the coherent loss; 7 and 3 A: atoms count as independent scatterers (an upper bound at 7 A)
            share[g][b] = dict(incoherent=0.0 if b == "20A" else f2, coherent=f1 ** 2 if b == "20A" else f2,
                               power_share=f2)
    S = L["signal"]
    A = {"tilt_1": L["amplitude_left"]["N_3"], "tilt_41": L["amplitude_left"]["N_120"]}
    spec = {}
    for t, N in TILTS.items():
        p = 1 - math.exp(-N / DC_CARBOXYL)
        spec[t] = {"p": p}
        for b in BANDS:
            e_one = e_sys = 0.0
            for g in ("carboxyl", "sulfur"):
                I, Cc = share[g][b]["incoherent"], share[g][b]["coherent"]
                e_one += A[t][b] ** 2 * S[b] * (p * (1 - p) * I + p * p * Cc)
                e_sys += A[t][b] ** 2 * S[b] * p * p * Cc
            spec[t][b] = e_one
            spec[t][b + "_systematic"] = e_sys
    thin = {t: {"dt_A": THIN_A_PER_E * N, **{b: THIN_A_PER_E * N / T_ICE * L["water_texture"][b] for b in BANDS}}
            for t, N in TILTS.items()}
    k300 = beta2(300.0)
    bub = dict(t7_onset_120kev=51.0, t7_gap_factor=3.0, leapman_onset_100kev=100.0,
               t7_onset_300kv=51.0 * k300 / beta2(120.0), leapman_onset_300kv=100.0 * k300 / beta2(100.0),
               bubble_diameter_nm_leapman=40.0)
    out = dict(
        counts=counts, residues=len(names), n_asp=n_asp, n_glu=n_glu, n_met=n_met, n_cys=n_cys, disulfides=0,
        carboxyl_residue_frac=n_carb / len(names), share=share, signal=S, water_texture=L["water_texture"],
        Ne=L["critical_dose_band_centre"], amplitude=A, dc_carboxyl=DC_CARBOXYL, dose_per_tilt=DOSE_PER_TILT,
        none_vs_env={t: L["damage_none_vs_envelope"][t] for t in TILTS},
        env_vs_jumps_tilt1=L["measured_tilt1"]["damage_envelope"],
        first_tilt_over_10pct=L["damage_first_tilt_over_10pct"],
        specific=spec, thinning=thin, bubbles=bub,
        cost=dict(static_s=cost["one_tilt_s"]["static"], frames_x=cost["ratio_frames_to_static"],
                  water_x=(cost["atoms_s"]["made_once_per_series_estimate"] + cost["one_tilt_s"]["static"])
                  / cost["one_tilt_s"]["static"]),
    )
    (C.OUT / "damage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("share",)}, indent=1))
    print(json.dumps(share, indent=1))


if __name__ == "__main__":
    main()
