"""Noise-free images of every thickness of one forward run, for the hero sweep.

    python render_images.py RUN [--seed seed1] [--rung 5] [--defocus 30000] [--aperture 10]
                            [--device cpu|mps|cuda] [--tag NAME]

RUN is a run folder or a tag under $ICECORE_DATA/forward/runs (written by forward/scripts/run_ladder.py).
The image is formed from the saved exit wave exactly as forward/icefwd/ladder.py images() does for rungs
4 and 5: propagate back to the mid-plane by -t/2, apply the wave transfer function of icefwd.optics.Optics
(aperture, C_s, defocus at the mid-plane), take |psi|^2. Rung 5 (exit waves `ms_in_<i>`) is the reference:
multislice with atomic water and zero-loss attenuation, i.e. a perfect energy filter.

If the run has no exit waves but has images/r<rung>_t<A>.npy (contrast) and analysis.npz, the intensity is
rebuilt as <I> (c + 1) with <I> = analysis.npz mean_I<rung>_<t>.

Writes $ICECORE_DATA/talk/hero/<tag>/I_r<rung>_t<A>.npy (float32, incident = 1) and meta.json. With --bin b the
saved images are b x b block means (n/b x n/b); bin 2 of an 8192^2 run is 67 MB per thickness and still serves
every figure (zooms use 0.49 A pixels, the sweep 1.95 A).
Cost at 4096^2: one FFT pair per thickness, a few seconds each on a CPU.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402

FORWARD = HERE.parents[1] / "forward"


def wave_transfer(n, extent, t, optics, xp, device):
    """back-propagation to the mid-plane times H(q), as a complex64 array on the device."""
    from icefwd import physics as ph
    q = np.fft.fftfreq(n, d=extent / n)
    qf = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    lam = ph.wavelength(optics.energy_ev)
    T = optics.transfer(qf, 1.0 / extent) * np.exp(-1j * math.pi * lam * qf ** 2 * (-t / 2.0))
    T = T.astype(np.complex64)
    return xp.as_tensor(T, device=device) if xp is not None else T


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--seed", default="seed1")
    ap.add_argument("--rung", type=int, default=5, choices=(4, 5))
    ap.add_argument("--defocus", type=float, default=30000.0, help="underfocus at the mid-plane, A")
    ap.add_argument("--aperture", type=float, default=10.0, help="objective aperture semi-angle, mrad")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--tag", default=None, help="name of the output folder (default: run folder name)")
    ap.add_argument("--bin", type=int, default=1, help="save b x b block means of the images")
    ap.add_argument("--forward", default=str(FORWARD), help="path of the forward/ folder (icefwd)")
    args = ap.parse_args()

    sys.path.insert(0, args.forward)
    from icefwd.optics import Optics

    root = C.run_dir(args.run)
    sd = root / args.seed
    summ = json.loads((sd / "summary.json").read_text())
    tag = args.tag or root.name
    out = C.cache_dir(tag)
    out.mkdir(parents=True, exist_ok=True)
    n, extent, dx = summ["n"], summ["extent"], summ["dx"]
    th = summ["thicknesses"]
    optics = Optics(defocus_A=args.defocus, aperture_mrad=args.aperture)
    key = {4: "ms", 5: "ms_in"}[args.rung]

    ew_path = sd / "exit_waves.npz"
    meta = dict(tag=tag, run=str(root), seed=args.seed, rung=args.rung, n=n, extent=extent, dx=dx,
                thicknesses=th, optics=optics.as_dict(), scene=summ.get("scene"), row=summ.get("row"),
                scene_fingerprint=summ.get("scene_fingerprint"), scene_root=summ.get("scene_root"),
                files={}, mean_I={}, source={}, stored_bin=args.bin,
                made=time.strftime("%Y-%m-%d %H:%M"))
    man = summ.get("manifest") or []
    meta["targets"] = [dict(id=m["id"], name=m["name"], type=m["type"], center=m["center"], radius=m["radius"],
                            t=m["t"], R=m["R"]) for m in man if m.get("role") == "reference"]

    have_waves = ew_path.exists() and zipfile.is_zipfile(ew_path)
    if have_waves:
        ew = np.load(ew_path)
        have_waves = f"{key}_0" in ew.files
    if have_waves:
        try:
            import torch
            xp = torch
        except ImportError:
            xp = None
        st = ew_path.stat()
        meta["source"] = dict(kind="exit_waves", file=str(ew_path), size=st.st_size,
                              mtime=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
        for i, t in enumerate(th):
            t0 = time.time()
            psi = ew[f"{key}_{i}"]
            T = wave_transfer(n, extent, t, optics, xp, args.device)
            if xp is not None:
                p = xp.as_tensor(psi, device=args.device)
                I = (xp.fft.ifft2(xp.fft.fft2(p) * T).abs() ** 2).float().cpu().numpy()
            else:
                I = np.abs(np.fft.ifft2(np.fft.fft2(psi) * T)) ** 2
            name = f"I_r{args.rung}_t{int(t)}.npy"
            np.save(out / name, C.bin_image(I, args.bin).astype(np.float32))
            meta["files"][str(int(t))] = name
            meta["mean_I"][str(int(t))] = float(I.mean())
            print(f"t = {t / 10:g} nm  <I> = {I.mean():.4f}  {time.time() - t0:.1f} s", flush=True)
    else:
        A = np.load(root / "analysis.npz")
        meta["source"] = dict(kind="contrast_images", file=str(root / "images"))
        for t in th:
            c = np.load(root / "images" / f"r{args.rung}_t{int(t)}.npy")
            mI = float(A[f"mean_I{args.rung}_{int(t)}"])
            name = f"I_r{args.rung}_t{int(t)}.npy"
            np.save(out / name, C.bin_image((c + 1.0) * mI, args.bin).astype(np.float32))
            meta["files"][str(int(t))] = name
            meta["mean_I"][str(int(t))] = mI
            print(f"t = {t / 10:g} nm  <I> = {mI:.4f} (from analysis.npz)", flush=True)
    meta["summary_sha1"] = hashlib.sha1((sd / "summary.json").read_bytes()).hexdigest()[:12]
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
