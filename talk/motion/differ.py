"""Where the atom-level model and the image-level envelope differ, from closed-form expressions.

    python differ.py [--water-rate S] [--tilt-mrad T] [--thickness 1000] [--frames 8] [--dose 3]

* Damage of the solutes. The jump model in motion_model.py is calibrated so that its mean Fourier
  amplitude equals the Grant and Grigorieff envelope E(q, N) = exp(-N / 2 Ne(q)). The mean image
  therefore agrees with the envelope by construction (single scattering). The power the envelope
  removes, |F|^2 (1 - E^2), is not lost in the atom-level model: it becomes a diffuse background that
  differs for every copy of a molecule.
* Water. With a Gaussian walk of S A^2 per e/A^2 per axis, the solvent pattern of frame i and frame j
  correlates as exp(-2 pi^2 S |N_i - N_j| q^2). The solvent noise power of the frame sum is the static
  value times R(q) = (1/F^2) sum_ij exp(-2 pi^2 S |N_i - N_j| q^2). An image-level model has R = 1.
* Bending. A tilt change that grows linearly to T over the tilt moves a feature at height h above the
  mid-plane by h T (N / N_tilt). After one rigid shift per frame (aligned on the mid-plane), the frame sum
  of that feature is blurred by sinc(pi q h T) in amplitude.
Writes differ.json.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from motion_model import critical_exposure, frame_doses

BANDS = {"20A": 1 / 20, "4A": 1 / 4}


def water_R(q, S, doses):
    N = np.asarray(doses)
    d = np.abs(N[:, None] - N[None, :])
    return float(np.exp(-2 * math.pi ** 2 * S * d * q * q).mean())


def bend_amp(q, h, T_rad):
    return float(np.sinc(q * h * T_rad))          # numpy sinc(x) = sin(pi x)/(pi x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--water-rate", type=float, nargs="+", default=[0.1, 1.0, 10.0], help="A^2 per e/A^2 per axis")
    ap.add_argument("--tilt-mrad", type=float, nargs="+", default=[0.1, 1.0, 10.0])
    ap.add_argument("--thickness", type=float, default=1000.0)
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--dose", type=float, default=3.0)
    args = ap.parse_args()
    doses = frame_doses(args.dose, args.frames)
    out = dict(frames=args.frames, dose=args.dose, thickness_A=args.thickness, bands={})
    for b, q in BANDS.items():
        r = {"GG_amplitude_first_tilt": float(np.mean([math.exp(-N / (2 * critical_exposure(q))) for N in doses])),
             "GG_amplitude_after_60": float(math.exp(-60 / (2 * critical_exposure(q)))),
             "critical_exposure": float(critical_exposure(q))}
        r["water_R"] = {str(S): water_R(q, S, doses) for S in args.water_rate}
        r["bend_amp_face"] = {str(T): bend_amp(q, args.thickness / 2, T * 1e-3) for T in args.tilt_mrad}
        r["tilt_for_half_amplitude_at_face_mrad"] = float(1.8955 / (math.pi * q * args.thickness / 2) * 1e3)
        out["bands"][b] = r
    Path(__file__).with_name("differ.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
