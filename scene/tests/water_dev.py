"""Development test: g_OO(r) and speed of the fast water generator for a few settings.

usage: water_dev.py L "n_steps=40,r3cut=3.75" "n_steps=80" ...
"""
import sys, time, json
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import water as W
from analysis import gr_periodic_xy, coordination

ref = np.load("/Users/cophus/data/icecore/scene/ref/tricor_lda_O_gr.npz")


def metrics(pos, L, z0, z1, n_dens):
    r, gr = gr_periodic_xy(pos, L, L, z0, z1, rmax=10.0, dr=0.05, n_dens=n_dens)
    ip = np.argmax(gr[: int(3.4 / 0.05)])
    imin = ip + np.argmin(gr[ip: int(4.0 / 0.05)])
    i2 = int(3.8 / 0.05) + np.argmax(gr[int(3.8 / 0.05): int(5.5 / 0.05)])
    cn = coordination(pos, L, L, 3.25)
    dmin = coordination(pos, L, L, 3.25, return_min=True)
    return r, gr, dict(peak_r=r[ip], peak_g=gr[ip], min_r=r[imin], min_g=gr[imin], peak2_r=r[i2], peak2_g=gr[i2], cn=cn.mean(), frac4=np.mean(cn == 4), dmin=dmin)


def main():
    L = float(sys.argv[1])
    for spec in sys.argv[2:]:
        kw = {}
        for item in spec.split(","):
            k, v = item.split("=")
            kw[k] = float(v) if "." in v or "e" in v else int(v)
        g = W.WaterGenerator(L, L, seed=1, **kw)
        g.chunk_oxygens(0, n_steps=2)  # compile
        t = time.time()
        pos, gid = g.chunk_oxygens(3)
        dt = time.time() - t
        z0, z1 = 3 * g.chunk_dz, 4 * g.chunk_dz
        r, gr, m = metrics(pos, L, z0, z1, g.n_dens)
        zex = np.abs(pos[:, 2] - np.clip(pos[:, 2], z0, z1)).max()
        print(f"{spec:45s} N={len(pos):8d} {len(pos)/dt:9.0f} mol/s | peak {m['peak_r']:.2f} {m['peak_g']:.2f} | min {m['min_r']:.2f} {m['min_g']:.2f} | "
              f"2nd {m['peak2_r']:.2f} {m['peak2_g']:.2f} | CN {m['cn']:.2f} f4 {m['frac4']:.2f} dmin {m['dmin']:.2f} zex {zex:.1f}", flush=True)
        np.save("/Users/cophus/data/icecore/scene/ref/dev_gr_" + spec.replace(",", "_").replace("=", "") + ".npy", np.c_[r, gr])
    i = np.argmax(ref["g"][:70])
    print(f"tricor CRN reference: peak {ref['r'][i]:.2f} {ref['g'][i]:.2f}; second 4.43 1.83; min 3.13 0.03; CN 4.05 f4 0.96")


if __name__ == "__main__":
    main()
