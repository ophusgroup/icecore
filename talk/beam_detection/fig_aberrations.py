"""Backup figure: error of the coherent aberrations against resolution, on the shared error axes.

    python fig_aberrations.py

Reads the radial error spectra of effects.py for the 200 nm lamella (cell1000 exit wave, 3 um underfocus at the
mid-plane): each curve is one aberration left out of, or added to, the reference optics. Same axes as
fig_incoherence.py (common.error_axes). Output: beam_detection/fig_aberrations.png
"""
from __future__ import annotations

import json

import numpy as np

import common as cm

CURVES = [("cs_off", r"$C_\mathrm{s}$ left out, 2.7 mm", cm.INK, "-"),
          ("astig", "Astigmatism, 50 nm", cm.BLUE, "-"),
          ("defocus", "Defocus error, 50 nm", cm.GREEN, "-"),
          ("beam_tilt", "Beam tilt, 0.2 mrad", cm.ORANGE, "-")]


def main():
    plt = cm.apply_style()
    r = json.loads((cm.CACHE / "effects" / "effects_t2000.json").read_text())
    q, pc, rad = np.array(r["q"]), r["P_count"], r["radial_err"]
    rad["defocus"] = 0.5 * (np.array(rad["defocus_500"]) + np.array(rad["defocus_-500"]))
    fig, ax = cm.error_figure()
    for k, lab, c, ls in CURVES:
        qc, y = cm.band_smooth(q, np.array(rad[k]) / pc)
        ax.plot(1 / qc, y, color=c, ls=ls, label=lab)
    cm.error_legend(ax)
    cm.save_fixed(fig, "fig_aberrations.png")
    for b in cm.BANDS:
        print(b, {k: f"{r['errors'][k][b] / pc:.2g}" for k in ("cs_off", "astig", "beam_tilt")})


if __name__ == "__main__":
    main()
