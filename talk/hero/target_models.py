"""Projected model of each reference target alone, on the crop used by the zoom figure.

    python target_models.py TAG [--scene-root DIR] [--pixel 0.5] [--blur 2]

Reads the target list (ids, centres, rotations) from $ICECORE_DATA/talk/hero/TAG/meta.json (or, for older
renders, from the run summary), and the target atoms from the scene snapshot that the run used:
<scene_root>/templates/<type>.npz (pos, Z), placed as R @ pos + t (scene/README.md). The projection
along the beam is the atomic number summed per pixel and blurred by a Gaussian of `blur` A (sigma).
This is a guide to where the target sits, not an image: it has no optics and no water.

Writes $ICECORE_DATA/talk/hero/TAG/model_<name>.npz: proj (m x m, img[ix, iy]), pixel, x0, y0, size.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402

CROP_A = {"ribosome_80S": 450.0, "proteasome_20S": 300.0, "nucleosome": 250.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--pixel", type=float, default=0.5)
    ap.add_argument("--blur", type=float, default=2.0)
    args = ap.parse_args()
    meta = C.load_meta(args.tag)
    root = Path(args.scene_root or meta["scene_root"]).expanduser()
    if all("R" in tg for tg in meta["targets"]):          # render_images.py keeps rotation and centre
        man = {tg["id"]: tg for tg in meta["targets"]}
    else:
        summ = json.loads((Path(meta["run"]) / meta["seed"] / "summary.json").read_text())
        man = {m["id"]: m for m in summ["manifest"]}
    L = meta["extent"]
    for tg in meta["targets"]:
        m = man[tg["id"]]
        d = np.load(root / "templates" / f"{m['type']}.npz")
        R = np.asarray(m["R"], float)
        t = np.asarray(m["t"], float)
        xyz = d["pos"].astype(float) @ R.T + t
        size = CROP_A.get(tg["name"], 400.0)
        x0, y0 = tg["center"][0], tg["center"][1]
        n = int(round(size / args.pixel))
        # periodic offsets from the crop centre
        u = (xyz[:, 0] - x0 + L / 2) % L - L / 2 + size / 2
        v = (xyz[:, 1] - y0 + L / 2) % L - L / 2 + size / 2
        H, _, _ = np.histogram2d(u, v, bins=n, range=[[0, size], [0, size]], weights=d["Z"].astype(float))
        q = np.fft.fftfreq(n, d=args.pixel)
        g = np.exp(-2 * np.pi ** 2 * args.blur ** 2 * (q[:, None] ** 2 + q[None, :] ** 2))
        proj = np.fft.ifft2(np.fft.fft2(H) * g).real
        np.savez(C.cache_dir(args.tag) / f"model_{tg['name']}.npz", proj=proj.astype(np.float32), pixel=args.pixel,
                 x0=x0, y0=y0, size=size, z_range=[xyz[:, 2].min(), xyz[:, 2].max()], n_atoms=len(xyz))
        print(f"{tg['name']}: {len(xyz)} atoms, z {xyz[:, 2].min():.0f} to {xyz[:, 2].max():.0f} A, crop {size:g} A")


if __name__ == "__main__":
    main()
