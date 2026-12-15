"""Collect every effect into one ranked table of P_err / P_count near 20 A and near 4 A.

    python effects_table.py

Inputs: effects/effects_t<t>.json (effects.py), dof.json (depth_of_field.py), geometry.json (geometry.py), all in
$ICECORE_DATA/talk/beam_detection. Effects that act on the finished image are applied here to the band-limited
signal spectrum of the reference image (P_sig(q) from effects.py), ring by ring:
    detector MTF        P_err(q) = (1 - MTF(q))^2 P_sig(q)
    anisotropic mag.    P_err(q) = <2 [1 - J0(2 pi q |u(r)|)]>_field P_sig(q),  |u| = (eta / 2) r about the centre
                        (mag_particle: the same over one aligned particle box, PARTICLE_A, about its centre)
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

        def put(key, f):
            rows.setdefault(key, {})[str(t)] = {b: float(f(b)) for b in cm.BANDS}

        ps_sig = r["P_sig"]
        put("ctf", lambda b: e["ctf_off"][b] / pc)
        gr = geo["gradient"][str(t)]
        put("gradient", lambda b: gr[b]["series_mean"])
        p60 = geo["path60"].get(str(t))
        if p60:
            put("path", lambda b: p60[b])
        put("cs", lambda b: e["cs_off"][b] / pc)
        d = dof[str(t)]
        put("dof", lambda b: d[b]["err_over_sig"] * ps_sig[b] / pc)
        put("astig", lambda b: e["astig"][b] / pc)
        put("beam_tilt", lambda b: e["beam_tilt"][b] / pc)
        put("spatial", lambda b: e["spatial_exact"][b] / pc)
        put("temporal", lambda b: e["temporal_exact"][b] / pc)
        # image-level effects
        mt = mtf(q)
        put("mtf", lambda b: band_mean(q, (1 - mt) ** 2 * ps, b) / pc)
        mf = mag_factor(q)
        put("mag", lambda b: band_mean(q, mf * ps, b) / pc)
        # the same distortion about the centre of each particle, after per-particle alignment removes its shift
        mfp = mag_factor(q, field=cm.PARTICLE_A)
        put("mag_particle", lambda b: band_mean(q, mfp * ps, b) / pc)
        L = cm.COINCIDENCE_LOSS
        put("coincidence", lambda b: L ** 2 * ps_sig[b] / pc)
        survive = r["I_total_ms_in"] / r["I_total_ms"]          # zero-loss fraction of the elastic wave
        B = survive - r["I_ap"]                                 # zero-loss electrons outside the aperture
        fa = (B / (r["I_ap"] + B)) ** 2
        put("aperture", lambda b: fa * ps_sig[b] / pc)
        bs = cm.SLIT_INELASTIC_FRACTION * t / cm.INEL_MFP_A
        fs = (bs / (1 + bs)) ** 2
        put("slit", lambda b: fs * ps_sig[b] / pc)
        # slit sweep of energy_filter.py (not in the ranked chart): a 20 eV slit and no filter against the 15 eV model
        ef = cm.CACHE / f"energy_filter_t{t}.json"
        if ef.exists():
            sl = json.loads(ef.read_text())["slits"]
            put("slit_20eV", lambda b: sl["20"]["err"][b])
            put("no_filter", lambda b: sl["none"]["err"][b])
        b = bs
        rows.setdefault("_meta", {})[str(t)] = {"P_count": pc, "P_sig": r["P_sig"], "mean_I": r["mean_I"],
                                                "aperture_B_over_I": B / r["I_ap"], "slit_B_over_I": b}
    out = {"rows": rows, "params": {k: getattr(cm, k) for k in (
        "E0", "DEFOCUS", "CS", "CC", "APERTURE_MRAD", "DE_FWHM", "ALPHA_MRAD", "ASTIG_A", "BEAM_TILT_MRAD",
        "FIELD_A", "TILT_MAX_DEG", "TILT_STEP_DEG", "DOSE_PER_TILT", "PASS_LINE", "BANDS", "PIXEL_DET_A", "MAG_ANISO",
        "INEL_MFP_A", "COINCIDENCE_LOSS", "SLIT_INELASTIC_FRACTION", "DET_F", "DET_MTF")},
        "focal_spread_A": cm.focal_spread(), "mean_path_factor": geo["mean_path_factor"]}
    (cm.CACHE / "effects_table.json").write_text(json.dumps(out, indent=1))
    print(f"{'effect':12s} " + "  ".join(f"{t / 10:.0f}nm " + " ".join(f"{b:>7s}" for b in cm.BANDS) for t in T_SHOW))
    for k, v in rows.items():
        if k.startswith("_"):
            continue
        print(f"{k:12s} " + "  ".join(" ".join(f"{v[str(t)][b]:7.2g}" for b in cm.BANDS) if str(t) in v else " " * 24
                                      for t in T_SHOW))
    for t in T_SHOW:
        print(t, rows["_meta"][str(t)])


if __name__ == "__main__":
    main()
