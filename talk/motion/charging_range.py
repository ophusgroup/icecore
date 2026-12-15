"""How much charge makes charging matter? Image error against charge, for a smooth lens and for trapped point charges.

    /Users/cophus/repos/tempest/.venv/bin/python charging_range.py

Starts from the 100 nm exit wave of the benchmark cell (100 nm field, absorptive multislice), adds the phase of the
charge, images at 3 um underfocus, and compares with the image without charge: band mean of the error power over the
shot noise power of one 3 e/A^2 tilt.
* lens: uniform charge over the field (charging.py), in multiples of the charge measured in thin ice in holes
  (Russo and Henderson 2018, focal length 60 mm). Centred, so the rigid shift is zero.
* local: n single charges per A^2 at independent random positions. Phase power spectrum n (sigma e / (4 pi^2 eps0 eps_r q^2))^2,
  with eps_r = 3.1, the permittivity of ice when the molecules cannot turn. Opposite charges close together would cancel
  at long range; that is not included, so this is an upper bound for a given number of charges.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import fft as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "forward"))
import charging as ch  # noqa: E402
from icefwd import metrics as M  # noqa: E402
from icefwd.optics import Optics  # noqa: E402

DATA = Path.home() / "data/icecore"
BANDS = {"20A": (1 / 25.0, 1 / 16.0), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}
EPS_R, DOSE, T = 3.1, 3.0, 1000.0


def main(wave_file):
    d = np.load(wave_file)
    psi = sf.ifft2(d["spec"], workers=8)            # wave at the mid-plane (talk/beam_detection/prep_waves.py)
    n, dx = psi.shape[0], float(d["dx_crop"])
    assert float(d["thickness"]) == T
    print(wave_file, n, dx, "mean |psi|^2", float((np.abs(psi) ** 2).mean()))
    f = np.fft.fftfreq(n, d=dx)
    q = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)
    opt = Optics()
    H = opt.transfer(q, 1.0 / (n * dx))

    def image(w):
        return np.abs(sf.ifft2(sf.fft2(w, workers=8) * H, workers=8)) ** 2

    I0 = image(psi)
    mean = float(I0.mean())
    shot = 1.0 / (DOSE * mean)
    c0 = I0 / mean - 1

    def err(phase):
        I = image(psi * np.exp(1j * phase.astype(np.float32)))
        p = np.abs(sf.fft2(I / I.mean() - 1 - c0, workers=8)) ** 2 * dx * dx / (n * n)
        return {b: float(p[(q >= lo) & (q < hi)].mean()) / shot for b, (lo, hi) in BANDS.items()}

    s0 = 1e-5 * ch.lens_focal_length_A(1e-5) / 60e7               # charge per A^2 of a 60 mm lens
    out = {"mean_I": mean, "charge_60mm_e_per_A2": s0, "eps_r": EPS_R, "lens": {}, "local": {}}
    for m in (1, 3, 10, 20, 30, 100):
        out["lens"][m] = err(ch.phase_map(n, n * dx, s0 * m))
        print("lens x", m, {b: f"{v:.2e}" for b, v in out["lens"][m].items()}, flush=True)
    rng = np.random.default_rng(1)
    white = sf.fft2(rng.standard_normal((n, n)), workers=8)       # unit PSD field
    qq = np.where(q > 0, q, 1)
    a = ch.sigma() * ch.s_over_eps0(1.0) / (4 * math.pi ** 2 * qq ** 2) / EPS_R
    a[q < 1 / 500.0] = 0                                          # nothing beyond half the field
    for nd in (1e-4, 1e-3, 1e-2, 1e-1, 1.0):
        ph = np.real(sf.ifft2(white * a * math.sqrt(nd) / dx, workers=8))
        out["local"][nd] = err(ph)
        print("local n/A^2", nd, "rms phase", round(float(ph.std()), 3), {b: f"{v:.2e}" for b, v in out["local"][nd].items()}, flush=True)
    # density that reaches 10% in each band, and what it means
    for b in BANDS:
        x, y = np.log(list(out["local"])), np.log([v[b] for v in out["local"].values()])
        nn = float(np.exp(np.interp(np.log(0.1), y, x)))
        ev = DOSE * T / 3950.0
        xl, yl = np.log(list(out["lens"])), np.log([v[b] for v in out["lens"].values()])
        out.setdefault("reach_10pct", {})[b] = dict(n_per_A2=nn, per_nm3=nn / T * 1e3, fraction_of_losses_one_tilt=nn / ev,
                                                   fraction_of_losses_41_tilts=nn / ev / 41, lens_factor=float(np.exp(np.interp(np.log(0.1), yl, xl))))
    print(json.dumps(out["reach_10pct"], indent=1))
    (DATA / "talk/motion/charging_range.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
