"""Static atoms against frozen phonons: how much thermal vibration moves the benchmark images.

    python scripts/phonon_effect.py --scene-root <snapshot> [--thick 1000 2000] [--u 0.05 0.12:0.16]
                                    [--configs 12] [--n 4096] [--out phonon_effect]

The benchmark uses static atoms: one configuration, isolated-atom (Kirkland) scattering factors
and no Debye-Waller factor, so it has no thermal diffuse scattering (TDS). Here row (c) (atomic
proteins in atomic water), one water seed, is run through rungs 4 (multislice) and 5 (absorptive
multislice) once with static atoms and then for N frozen-phonon configurations: every atom
(water, protein, ions) gets an independent Gaussian displacement of rms u in each of x, y and z
(Einstein model, as abTEM's FrozenPhonons sigmas). Each --u case is "u" (every atom) or
"u_heavy:u_H" (hydrogens, in water and in macromolecules, get u_H; every other atom u_heavy). The frozen-phonon image is the incoherent
mean of the N configuration images.

For each u, rung and thickness it reports, in the three resolution bands:
  fp_over_shot      error power of the frozen-phonon mean against the static image, over the shot
                    noise power of one tilt, 1 / (D <I_zlp>) with <I_zlp> the static rung-5 mean
  single_over_shot  the same for one configuration on its own
  bias_over_shot    the part of fp_over_shot that stays as N grows: fp - var / N, with var the
                    configuration-to-configuration variance estimated from the N configurations
and the mean intensity inside the 10 mrad aperture (transmission), static and frozen-phonon:
the change is the TDS moved outside the aperture. Contrast is c = I / <I> - 1 of each image.
The wall time of each configuration gives the cost: N configurations cost N times one run.
Writes runs/<out>/phonon_effect.json.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np

from icefwd import metrics as M
from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.potential import BONDED_H, BONDING_MODE, WATER_H, InelasticModel, default_device
from icefwd.realscene import RealScene


class ThermalScene:
    """A scene whose atoms are displaced by independent Gaussians of rms u per Cartesian axis:
    u_H for hydrogens (element 1, water H, bonded-H codes), u_heavy for every other atom.
    The displacements depend only on (seed, config, slab index), so a configuration is the same
    whichever lamellae are run."""

    def __init__(self, base, u_heavy: float, u_H: float, config: int, seed: int = 20261215):
        self.base, self.config, self.seed = base, int(config), int(seed)
        self.u_heavy, self.u_H = float(u_heavy), float(u_H)
        self.footprint = base.footprint

    def iter_slabs(self, z0, z1, slab_A):
        for i, (pos, Z) in enumerate(self.base.iter_slabs(z0, z1, slab_A)):
            if len(Z):
                rng = np.random.default_rng([self.seed, self.config, i])
                z = np.asarray(Z)
                is_h = (z == 1) | (z == WATER_H) | ((z >= BONDED_H) & (z < BONDED_H + 100))
                u = np.where(is_h, self.u_H, self.u_heavy).astype(np.float32)[:, None]
                pos = pos + u * rng.standard_normal(size=pos.shape).astype(np.float32)
                pos[:, :2] %= np.float32(self.footprint)
            yield pos, Z


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--thick", type=float, nargs="+", default=[1000.0, 2000.0])
    ap.add_argument("--u", nargs="+", default=["0.05", "0.12:0.16"],
                    help='rms displacement per axis (A): "u" for every atom or "u_heavy:u_H"')
    ap.add_argument("--configs", type=int, default=12)
    ap.add_argument("--n", type=int, default=4096)
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--out", default="phonon_effect")
    args = ap.parse_args()
    out_dir = RUNS / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    base = RealScene(args.scene, args.seed, root=args.scene_root)
    F = base.footprint
    th = sorted(args.thick)
    optics = Optics()
    dev = default_device()
    cfg = LadderConfig(n=args.n, extent=F, thicknesses_A=tuple(th), inelastic=InelasticModel(),
                       projections=False, waves=("ms", "ms_in"))
    rungs = (4, 5)
    dx = F / args.n
    idx, qc, _ = M.ring_bins(args.n, dx, nbins=300, q_max=max(hi for _, hi in M.BANDS.values()) * 1.05)
    nb = len(qc)

    def bands(c):
        p = M.radial_psd(c, dx, idx, nb)
        return np.array([M.band_mean(p, qc, lo, hi) for lo, hi in M.BANDS.values()])

    def run(scene):
        t0 = time.time()
        res = run_lamellae(scene, cfg, progress=False)
        im = images(res, optics, device=dev, rungs=rungs)
        out = {k: v.cpu().numpy().astype(np.float64) for k, v in im.items()}
        del res, im
        return out, time.time() - t0

    static, w_static = run(base)
    print(f"static: {w_static:.0f} s", flush=True)
    keys = sorted(static)
    m_s = {k: float(static[k].mean()) for k in keys}
    c_s = {k: static[k] / m_s[k] - 1 for k in keys}
    shot = {t: 1.0 / (args.dose * m_s[(5, t)]) for t in th}
    sig = {k: bands(c_s[k]) for k in keys}

    results = []
    for spec in args.u:
        u_heavy, u_H = (float(x) for x in (spec.split(":") if ":" in spec else (spec, spec)))
        N = args.configs
        csum = {k: np.zeros_like(c_s[k]) for k in keys}
        msum = {k: 0.0 for k in keys}
        psum = {k: np.zeros(len(M.BANDS)) for k in keys}
        walls = []
        for j in range(N):
            im, w = run(ThermalScene(base, u_heavy, u_H, j))
            walls.append(w)
            for k in keys:
                m = float(im[k].mean())
                c = im[k] / m - 1
                msum[k] += m
                csum[k] += c
                psum[k] += bands(c - c_s[k])
            del im
            print(f"u = {spec} A, configuration {j + 1}/{N}: {w:.0f} s", flush=True)
        rows = []
        for k in keys:
            r, t = k
            e_fp = bands(csum[k] / N - c_s[k])
            e_one = psum[k] / N
            var = N / (N - 1) * (e_one - e_fp)
            bias = e_fp - var / N
            m_fp = msum[k] / N
            rows.append(dict(
                rung=r, thickness_nm=t / 10, shot_noise_power=shot[t],
                transmission_static=m_s[k], transmission_fp=m_fp,
                transmission_change_pct=100 * (m_fp / m_s[k] - 1),
                signal_static_over_shot=dict(zip(M.BANDS, (sig[k] / shot[t]).tolist())),
                fp_over_shot=dict(zip(M.BANDS, (e_fp / shot[t]).tolist())),
                single_over_shot=dict(zip(M.BANDS, (e_one / shot[t]).tolist())),
                bias_over_shot=dict(zip(M.BANDS, (bias / shot[t]).tolist())),
                var_over_shot=dict(zip(M.BANDS, (var / shot[t]).tolist()))))
        results.append(dict(case=spec, u_A=u_heavy, u_H_A=u_H, configs=N, wall_s=walls, wall_one_s=float(np.median(walls)),
                            cost_s=float(np.sum(walls)), rows=rows))
        for row in rows:
            f = lambda d: {b: float(f"{x:.2g}") for b, x in d.items()}  # noqa: E731
            print(f"u = {spec} A, rung {row['rung']}, {row['thickness_nm']:g} nm: transmission "
                  f"{row['transmission_static']:.4f} -> {row['transmission_fp']:.4f} "
                  f"({row['transmission_change_pct']:+.3f}%); FP mean / shot {f(row['fp_over_shot'])}; "
                  f"bias / shot {f(row['bias_over_shot'])}; one config / shot {f(row['single_over_shot'])}",
                  flush=True)
        out = dict(scene=args.scene, seed=args.seed, n=args.n, pixel=dx, dose=args.dose, bands=M.BANDS,
                   bonding_mode=BONDING_MODE, thicknesses_nm=[t / 10 for t in th], rungs=list(rungs),
                   aperture_mrad=optics.aperture_mrad,
                   wall_static_s=w_static, displacement="Gaussian, rms u per Cartesian axis (u_A for heavy atoms, u_H_A for "
                   "hydrogens), every atom independent (Einstein model)", results=results)
        (out_dir / "phonon_effect.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
