"""SUPERSEDED for the talk's pure-ice numbers (14 Dec 2026): use `talk/physics_ladder/aperture_loss_vs_angle.py`
(writes Talks/2026_CZI_cryoET/physics_ladder/aperture_loss_vs_angle.json): ice at 0.94 g/cm^3 with the scene's water
S(q), first Born, L_out = 1639 nm at 14 mrad and 1209 nm at 10 mrad; with L_in = 435 nm (20 eV slit) L = 343.8 nm at
14 mrad, 7% above Rice's 322 nm. This script's first-Born values agree (1653 nm and L = 344.4 nm at 14.1 mrad). Its
multislice values (1.68 to 1.72 µm at 14.1 mrad, L = 346 nm) are from the forward pixel study's water column with
ubiquitin, not pure ice, and are no longer quoted. Kept as the record; not rerun.

Predicted attenuation length L of the zero-loss beam through the objective aperture in vitreous ice at 300 kV,
for comparison with Rice et al., J Struct Biol 204, 38 (2018), Table 2 (which calls it the ALS coefficient).

    ~/data/icecore/env/scene/bin/python aperture_loss.py [--forward-runs DIR]

Elastic loss outside an objective aperture of semi-angle theta: first-Born cross-sections of independent O and
H atoms (Kirkland, `talk/physics_ladder/scatter_fractions.py`, imported read-only), corrected for interference
between neighboring molecules with the radial ratio (with interference / independent) that
`talk/physics_ladder/elastic_mfp_ice.py` computed on the scene's own water (saved in elastic_mfp_ice.json,
q < 1.5 1/A; the ratio is taken as 1 beyond). With an energy slit, the zero-loss coefficient combines the
inelastic mean free path: 1/L = 1/L_in + 1/L_el,out.

Rice et al. do not state the angle of their 100 um aperture. They remark that the Krios without energy filter
passes information to about 1.4 A, which is 14.1 mrad at 300 kV; we bracket the angle with 10 mrad (our
benchmark aperture) and 14.1 mrad. The multislice values come from the forward pixel study (64 A column of water
with ubiquitin, 0.05 A pixels, 25 to 800 nm), which saved the exit-wave Fourier coefficients out to 14.8 mrad.
Writes aperture_loss.json next to the slide figures.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "physics_ladder"))
from scatter_fractions import cross_section, lam  # noqa: E402

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
born = json.loads((TALK / "physics_ladder" / "elastic_mfp_ice.json").read_text())
q_r, ratio = np.array(born["radial_q"]), np.array(born["radial_ratio"])


def sigma_out(theta_mrad, interference=True):
    qc = theta_mrad * 1e-3 / lam
    s = cross_section("O", qc) + 2 * cross_section("H", qc)
    if interference:
        q = np.linspace(qc, q_r[-1], 4001)
        dsdq = np.gradient(-np.array([cross_section("O", x) + 2 * cross_section("H", x) for x in q]), q)
        s -= np.trapezoid((1 - np.interp(q, q_r, ratio)) * dsdq, q)
    return s


def mfp_nm(sig, rho):
    n_w = rho / 18.01528 * 6.02214076e23 * 1e-24
    return 1 / (n_w * sig) / 10


ap = argparse.ArgumentParser()
ap.add_argument("--forward-runs", type=Path, default=Path.home() / "data/icecore/forward/runs")
args = ap.parse_args()


def multislice_mfp_nm(npz, theta_mrad):
    z = np.load(npz)
    meta = json.loads(str(z["meta"]))
    h = np.hypot(z["hx"], z["hy"])
    keep = h <= theta_mrad * 1e-3 / meta["wavelength"] * meta["L"]
    assert theta_mrad * 1e-3 / meta["wavelength"] * meta["L"] <= h.max(), "angle beyond the saved coefficients"
    t = np.array(meta["thicknesses"])
    inside = np.array([(np.abs(z[f"c_{int(x)}"][keep]) ** 2).sum() for x in t])
    return (-t / 10 / np.log(inside)).tolist()


res = dict(source="Rice et al. 2018 Table 2 and Table 1 (read in full text, PMC6119488)",
           measured=dict(krios_no_filter_100um_nm=3329, krios_20eV_slit_100um_nm=322,
                         inelastic_15eV_nm=395, inelastic_20eV_nm=435), predicted={})
for theta in (10.0, 14.1):
    for rho in (0.93, 0.94):
        el = mfp_nm(sigma_out(theta), rho)
        el_ind = mfp_nm(sigma_out(theta, False), rho)
        res["predicted"][f"{theta}mrad_{rho}"] = dict(
            elastic_outside_nm=el, elastic_outside_independent_nm=el_ind,
            with_15eV_slit_nm=1 / (1 / 395 + 1 / el), with_20eV_slit_nm=1 / (1 / 435 + 1 / el))
# 20 eV slit prediction with the +-30 nm uncertainty of Rice's 435 nm (Table 1), at 14.1 mrad and 0.93 g/cm3
el = res["predicted"]["14.1mrad_0.93"]["elastic_outside_nm"]
res["with_20eV_slit_14.1mrad_0.93_range_nm"] = [1 / (1 / 405 + 1 / el), 1 / (1 / 465 + 1 / el)]
# elastic part implied by Rice's own numbers, 1/322 - 1/435, with their uncertainties (322 +- 6, 435 +- 30)
inv = 1 / 322 - 1 / 435
sd = ((6 / 322**2) ** 2 + (30 / 435**2) ** 2) ** 0.5
res["implied_elastic_from_322_and_435_nm"] = 1 / inv
ps = args.forward_runs / "pixel_study"
res["multislice"] = {}
for theta in (10.0, 14.1):
    ms = multislice_mfp_nm(ps / "engine_dx0.0500_abs0_seed0_dz2.5.npz", theta)
    ab = multislice_mfp_nm(ps / "abtem_dx0.0500_seed0_dz2.5.npz", theta)
    m = float(np.mean(ms))
    res["multislice"][f"{theta}mrad"] = dict(
        engine_nm=ms, abtem_nm=ab, engine_mean_nm=m,
        with_20eV_slit_nm=1 / (1 / 435 + 1 / m),
        with_20eV_slit_range_nm=[1 / (1 / 405 + 1 / m), 1 / (1 / 465 + 1 / m)])
res["implied_elastic_range_nm"] = [1 / (inv + sd), 1 / (inv - sd)]
(TALK / "golden_tests" / "aperture_loss.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
