"""Check methods fft and int3d of projection_methods.py against abTEM itself, on a small block of the benchmark cell.

    ~/data/icecore/forward/bin/py check_abtem.py ours      # writes the atoms and our slices
    <abTEM python> check_abtem.py abtem                    # abTEM infinite and finite on the same atoms, compares

62.5 A wide, 20 A thick (protein and water of the 250 A crop), 5 A of vacuum on both faces, 12 slices of 2.5 A,
256^2 pixels of 0.244 A, Kirkland factors, CPU. All slices are compared inside the 2/3-Nyquist band.
"""
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path.home() / "data/icecore/talk/sample_potential/abtem_check"
F, N, DZ, NS = 62.5, 256, 2.5, 12
BANDS = {"20A": (1 / 25, 1 / 16), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}


def ours():
    import torch
    import potential_models as PM
    import projection_methods as P3
    from icefwd.potential import BONDING_PRESETS, Grid, SliceBuilder
    a = PM.gather(250.0, 1000.0)
    P = np.concatenate([a["pos_s"], a["pos_w"]]).astype(np.float64)
    Z = np.concatenate([a["Z_s"], a["Z_w"]]).astype(int)
    k = (np.abs(P[:, 0] - 125) < F / 2) & (np.abs(P[:, 1] - 125) < F / 2) & (np.abs(P[:, 2] - 4000) < 10) & \
        np.isin(Z, (1, 6, 7, 8, 15, 16))
    P, Z = P[k], Z[k]
    P[:, :2] -= 125 - F / 2
    P[:, 2] -= 3990 - 5.0
    g = Grid(N, F, device="cpu")
    els = (1, 6, 7, 8, 15, 16)
    sb = SliceBuilder(g, 300e3, els, False, None, bonding=BONDING_PRESETS["none"])
    st = P3.Stamp(N, g.dx, els, g.antialias, "cpu")
    K = PM.zsplit_kernels(g)
    sl = np.floor(P[:, 2] / DZ).astype(int)
    sub = np.clip(((P[:, 2] - sl * DZ) / (DZ / PM.SUB)).astype(int), 0, PM.SUB - 1)
    fft, stamp, i3 = np.zeros((NS, N, N)), np.zeros((NS, N, N)), np.zeros((NS + 8, N, N // 2 + 1), complex)
    idx = {c: i for i, c in enumerate(PM.INT_SPECIES)}
    for s in range(NS):
        m = sl == s
        if not m.any():
            continue
        xy, z = P[m, :2].astype(np.float32), Z[m].astype(np.uint8)
        fft[s] = sb.real(sb.spectra(xy, z)["V"]).numpy()
        stamp[s] = st.build(xy, z).numpy()
        ch = np.array([idx[c] for c in z]) * PM.SUB + sub[m]
        gr, pr = PM.deposit_channels(g, xy, ch, len(PM.INT_SPECIES) * PM.SUB)
        Fk = torch.fft.rfft2(gr).numpy()
        for mi in range(2 * PM.PAD + 1):
            i3[s + mi - PM.PAD + 4] += (Fk * K[mi][pr.numpy()]).sum(0)
    i3 = np.fft.irfft2(i3[4:4 + NS], s=(N, N))
    np.savez(OUT / "ours.npz", P=P, Z=Z, fft=fft, stamp=stamp, int3d=i3)
    print(len(Z), "atoms", np.unique(Z, return_counts=True))


def abtem():
    import time
    import warnings
    warnings.filterwarnings("ignore")
    import ase
    import abtem as ab
    d = np.load(OUT / "ours.npz")
    atoms = ase.Atoms(numbers=d["Z"], positions=d["P"], cell=[F, F, NS * DZ], pbc=True)
    ab.config.set({"device": "cpu", "precision": "float64"})
    V, t = {}, {}
    for pr in ("infinite", "finite"):
        t0 = time.perf_counter()
        V[pr] = np.asarray(ab.Potential(atoms, gpts=N, slice_thickness=DZ, projection=pr, parametrization="kirkland")
                           .build(lazy=False).array)
        t[pr] = time.perf_counter() - t0
    qx, qy = np.fft.fftfreq(N, F / N), np.fft.rfftfreq(N, F / N)
    q = np.hypot(qx[:, None], qy[None])
    ft = lambda x: np.fft.rfft2(x)                             # noqa: E731
    res = dict(atoms=len(atoms), seconds=t, pairs={})
    for a, b in (("abtem infinite", "fft"), ("abtem finite", "int3d"), ("abtem infinite", "stamp"),
                 ("abtem finite", "fft"), ("int3d", "fft")):
        A = ft(V[a.split()[1]]) if a.startswith("abtem") else ft(d[a])
        B = ft(d[b])
        r = {}
        for nm, (lo, hi) in BANDS.items():
            m = (q >= lo) & (q < hi)
            r[nm] = dict(error_power=float((np.abs(A - B)[:, m] ** 2).sum() / (np.abs(B)[:, m] ** 2).sum()),
                         amplitude_ratio=float((A * B.conj())[:, m].real.sum() / (np.abs(B)[:, m] ** 2).sum()),
                         projected_error_power=float((np.abs((A - B).sum(0))[m] ** 2).sum() / (np.abs(B.sum(0))[m] ** 2).sum()))
        r["mean_ratio"] = float(A[:, 0, 0].real.sum() / B[:, 0, 0].real.sum())
        res["pairs"][f"{a} / {b}"] = r
        print(f"{a:15s} / {b:6s}", {k: (f"{v['error_power']:.1e} amp {v['amplitude_ratio']:.4f} proj {v['projected_error_power']:.1e}"
                                         if isinstance(v, dict) else round(v, 5)) for k, v in r.items()})
    print("abTEM CPU seconds", t)
    (OUT / "abtem_check.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"ours": ours, "abtem": abtem}[sys.argv[1]]()
