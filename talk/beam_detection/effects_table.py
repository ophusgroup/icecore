"""Collect every effect into one ranked table of P_err / P_count near 20 A and near 4 A.

    python effects_table.py

Inputs: effects/effects_t<t>.json (effects.py), dof.json (depth_of_field.py), geometry.json (geometry.py), all in
$ICECORE_DATA/talk/beam_detection. Effects that act on the finished image are applied here to the band-limited
signal spectrum of the reference image (P_sig(q) from effects.py), ring by ring:
    detector MTF        P_err(q) = (1 - MTF(q))^2 P_sig(q)
    anisotropic mag.    P_err(q) = <2 [1 - J0(2 pi q |u(r)|)]>_field P_sig(q),  |u| = (eta / 2) r about the centre
    coincidence loss    P_err = L^2 P_sig            (contrast scaled by 1 - L)
    no objective ap.    P_err = (B / (I + B))^2 P_sig  (electrons outside 10 mrad as a uniform background B)
    filter slit         P_err = (B / (I + B))^2 P_sig  with B / I = g t / lambda_in (single losses inside the slit)
The counting noise of one tilt is P_count = 1 / (D <I>), D = 3 e/A^2. Thicknesses: 100, 200 and 400 nm.

Writes effects_table.json and prints the table.
"""
from __future__ import annotations

import json
import math

import numpy as np
from scipy.special import j0

import common as cm

T_SHOW = (1000, 2000, 4000)


def band_mean(q, y, band):
    lo, hi = cm.BANDS[band]
    m = (q >= lo) & (q < hi)
    return float(np.mean(y[m]))


def mag_factor(q, eta=cm.MAG_ANISO, field=cm.FIELD_A, n=64):
    """<2 [1 - J0(2 pi q (eta/2) r)]> over a square field of side `field` about its centre."""
    x = (np.arange(n) + 0.5) / n * field - field / 2
    r = np.sqrt(x[:, None] ** 2 + x[None, :] ** 2).ravel()
    u = 0.5 * eta * r
    return np.array([np.mean(2 * (1 - j0(2 * np.pi * qq * u))) for qq in q])


def mtf(q, pixel=cm.PIXEL_DET_A):
    f = np.clip(q * 2 * pixel, 0, 1)         # fraction of detector Nyquist
    return np.interp(f, cm.DET_F, cm.DET_MTF)


def main():
    dof = json.loads((cm.CACHE / "dof.json").read_text())
    geo = json.loads((cm.CACHE / "geometry.json").read_text())
    rows = {}
    for t in T_SHOW:
        r = json.loads((cm.CACHE / "effects" / f"effects_t{t}.json").read_text())
        pc = r["P_count"]
        q = np.array(r["q"])
        ps = np.array(r["psd_sig"])
        e = r["errors"]

        def put(key, v20, v4):
            rows.setdefault(key, {})[str(t)] = {"20A": v20, "4A": v4}

        put("ctf", e["ctf_off"]["20A"] / pc, e["ctf_off"]["4A"] / pc)
        gr = geo["gradient"][str(t)]
        put("gradient", gr["20A"]["series_mean"], gr["4A"]["series_mean"])
        p60 = geo["path60"].get(str(t))
        if p60:
            put("path", p60["20A"], p60["4A"])
        put("cs", e["cs_off"]["20A"] / pc, e["cs_off"]["4A"] / pc)
        d = dof[str(t)]
        put("dof", d["20A"]["err_over_sig"] * r["P_sig"]["20A"] / pc, d["4A"]["err_over_sig"] * r["P_sig"]["4A"] / pc)
        put("astig", e["astig"]["20A"] / pc, e["astig"]["4A"] / pc)
        put("beam_tilt", e["beam_tilt"]["20A"] / pc, e["beam_tilt"]["4A"] / pc)
        put("spatial", e["spatial_exact"]["20A"] / pc, e["spatial_exact"]["4A"] / pc)
        put("temporal", e["temporal_exact"]["20A"] / pc, e["temporal_exact"]["4A"] / pc)
        # image-level effects
        mt = mtf(q)
        put("mtf", band_mean(q, (1 - mt) ** 2 * ps, "20A") / pc, band_mean(q, (1 - mt) ** 2 * ps, "4A") / pc)
        mf = mag_factor(q)
        put("mag", band_mean(q, mf * ps, "20A") / pc, band_mean(q, mf * ps, "4A") / pc)
        L = cm.COINCIDENCE_LOSS
        put("coincidence", L ** 2 * r["P_sig"]["20A"] / pc, L ** 2 * r["P_sig"]["4A"] / pc)
        survive = r["I_total_ms_in"] / r["I_total_ms"]          # zero-loss fraction of the elastic wave
        B = survive - r["I_ap"]                                 # zero-loss electrons outside the aperture
        f = (B / (r["I_ap"] + B)) ** 2
        put("aperture", f * r["P_sig"]["20A"] / pc, f * r["P_sig"]["4A"] / pc)
        b = cm.SLIT_INELASTIC_FRACTION * t / cm.INEL_MFP_A
        f = (b / (1 + b)) ** 2
        put("slit", f * r["P_sig"]["20A"] / pc, f * r["P_sig"]["4A"] / pc)
        rows.setdefault("_meta", {})[str(t)] = {"P_count": pc, "P_sig": r["P_sig"], "mean_I": r["mean_I"],
                                                "aperture_B_over_I": B / r["I_ap"], "slit_B_over_I": b}
    out = {"rows": rows, "params": {k: getattr(cm, k) for k in (
        "E0", "DEFOCUS", "CS", "CC", "APERTURE_MRAD", "DE_FWHM", "ALPHA_MRAD", "ASTIG_A", "BEAM_TILT_MRAD",
        "FIELD_A", "TILT_MAX_DEG", "TILT_STEP_DEG", "DOSE_PER_TILT", "NMAX_MULTISLICE", "PIXEL_DET_A", "MAG_ANISO",
        "INEL_MFP_A", "COINCIDENCE_LOSS", "SLIT_INELASTIC_FRACTION", "DET_F", "DET_MTF")},
        "focal_spread_A": cm.focal_spread(), "mean_path_factor": geo["mean_path_factor"]}
    (cm.CACHE / "effects_table.json").write_text(json.dumps(out, indent=1))
    print(f"{'effect':12s} " + "  ".join(f"{t / 10:.0f}nm 20A   4A   " for t in T_SHOW))
    for k, v in rows.items():
        if k.startswith("_"):
            continue
        print(f"{k:12s} " + "  ".join(f"{v[str(t)]['20A']:8.2g} {v[str(t)]['4A']:8.2g}" if str(t) in v else " " * 17
                                      for t in T_SHOW))
    for t in T_SHOW:
        print(t, rows["_meta"][str(t)])


if __name__ == "__main__":
    main()
