"""Backup figure: error of partial coherence and of the focus change through the lamella, on the shared error axes.

    python fig_incoherence.py

Reads the radial error spectra of effects.py (exact incoherent sums: 3 defocus values for the energy spread, 3 x 3
illumination tilts for the measured 2 urad), of spatial_sum.py (15 x 15 tilts for the 50 and 100 urad of simulators,
where 3 x 3 is not converged at 3 A) and the focus-through-thickness ratio of depth_of_field.py, for the 200 nm
lamella at 3 um underfocus. Same axes as fig_aberrations.py (common.error_axes).
Output: beam_detection/fig_incoherence.png
"""
from __future__ import annotations

import json

import numpy as np

import common as cm

CURVES = [("temporal_exact", "0.7 eV, X-FEG", cm.INK, "-"),
          ("temporal_exact_cfeg", "0.3 eV, cold FEG", cm.INK, ":"),
          (f"spatial_exact_{cm.ALPHA_MRAD}", "2 µrad, measured", cm.GREEN, "-"),
          ("spatial_exact_0.05", "50 µrad, InSilicoTEM", cm.BLUE, "-"),
          ("spatial_exact_0.1", "100 µrad, Parakeet", cm.PURPLE, "-")]


def main():
    plt = cm.apply_style()
    r = json.loads((cm.CACHE / "effects" / "effects_t2000.json").read_text())
    q, pc, rad = np.array(r["q"]), r["P_count"], r["radial_err"]
    sp = json.loads((cm.CACHE / "effects" / "spatial_t2000.json").read_text())["runs"]
    for a in ("0.05", "0.1"):
        rad[f"spatial_exact_{a}"] = sp[a]["radial_err"]
    fig, ax = cm.error_figure()
    for k, lab, c, ls in CURVES:
        qc, y = cm.band_smooth(q, np.array(rad[k]) / pc)
        ax.plot(1 / qc, y, color=c, ls=ls, label=lab)
    # focus change through the 200 nm lamella (projection against a CTF per slab), scaled to the rung 5 (absorptive multislice) signal
    d = json.loads((cm.CACHE / "dof.json").read_text())["2000"]["radial"]
    qs, ps = cm.band_smooth(q, np.array(r["psd_sig"]) / pc)
    _, de = cm.band_smooth(d["q"], d["err"])
    _, dsig = cm.band_smooth(d["q"], d["sig"])
    ax.plot(1 / qs, de / dsig * ps, color=cm.ORANGE, label="Focus through the lamella")
    cm.error_legend(ax)
    cm.save_fixed(fig, "fig_incoherence.png")


if __name__ == "__main__":
    main()
