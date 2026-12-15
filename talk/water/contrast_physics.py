"""Why protein contrast is too high in continuum water: the undeflected beam is too strong.

    /Users/cophus/repos/tempest/.venv/bin/python contrast_physics.py

Protein contrast is the interference of the wave scattered by the protein with the undeflected beam. Water molecules
scatter electrons out of the undeflected beam (elastic scattering); a uniform potential scatters none, so in continuum
water the beam stays too strong. Contrast is the image over its mean, so the expected contrast ratio is
    (P0_b / I_b) / (P0_c / I_c),   P0 = |<psi>|^2 of the exit wave (rung 5), I = mean zero-loss intensity,
with b = continuum water (cell1000mip_rowb) and c = atomic water (cell1000mip_rowc, seed 1). It is compared with the
measured ratio 1/H of continuum_error.py. Reads the forward exit waves (read-only); writes contrast_physics.json.
"""
from __future__ import annotations

import json

import numpy as np

import common as C


def main():
    d = np.load(C.CACHE / "continuum_error.npz")
    b = np.load(C.FORWARD_RUNS / str(d["rowb"]) / "seed1" / "exit_waves.npz")
    c = np.load(C.FORWARD_RUNS / str(d["rowc"]) / "seed1" / "exit_waves.npz")
    out = {}
    for k, t in enumerate(d["thicknesses"]):
        T = int(t)
        P = [float(abs(z[f"ms_in_{k}"].mean(dtype=np.complex128)) ** 2) for z in (b, c)]
        I = [float(d[f"I5_{r}_{T}"]) for r in "bc"]
        out[T // 10] = dict(beam_ratio=P[0] / P[1], mean_intensity_ratio=I[0] / I[1],
                            expected=(P[0] / I[0]) / (P[1] / I[1]),
                            measured={n: 1 / float(d[f"band_{n}_H_{T}"]) for n in C.BANDS})
        r = out[T // 10]
        print(f"{T // 10:4d} nm  beam x{r['beam_ratio']:.3f}  mean intensity x{r['mean_intensity_ratio']:.3f}  "
              f"contrast expected x{r['expected']:.3f}  measured " +
              "  ".join(f"{n} x{v:.3f}" for n, v in r["measured"].items()))
    (C.CACHE / "contrast_physics.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
