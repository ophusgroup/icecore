"""United-atom hydrogens against explicit hydrogens.

    python scripts/hydrogen_study.py --scene-root <snapshot> [--thick 250 1000]

Two samples are cut from the same cell scene about the mid-plane: atomic water alone, and the
macromolecules alone (proteins and nucleic acids, no lipids, no water). Each is run through
multislice (0.2441 A pixels, 2.5 A slices, band-limit absorptive term) twice:
  explicit      every hydrogen is an atom
  united atom   no hydrogen atoms; a water is one scatterer at its oxygen with the
                orientation-averaged potential v_O(q) + 2 v_H(q) sinc(2 pi q r_OH), and the
                hydrogens bonded to a heavy atom add n_H v_H(q) sinc(2 pi q r) at that atom, all in
                one channel with r = 1.06 A (the mean X-H bond length of the scene macromolecules)
Outputs: runs/hydrogen_study/*.npz (exit waves and timings) and figs/hydrogen_study.png, the
relative error power |psi_UA - psi_ex|^2 / |psi_ex - <psi_ex>|^2 versus spatial frequency.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch

from icefwd import metrics as M
from icefwd import physics as ph
from icefwd import style
from icefwd.ladder import LadderConfig
from icefwd.paths import RUNS
from icefwd.potential import BONDED_H, WATER_UA, Grid, SliceBuilder, sync, water_codes
from icefwd.realscene import RealScene

OUT = RUNS / "hydrogen_study"
FIG = Path(__file__).resolve().parents[1] / "figs"


def ua_atoms(pos, Z, nh, water, per_element=False):
    """United-atom deposit list from a hydrogen-free stream with attached-H counts. The bonded
    hydrogens go into one channel at a mean bond length (per_element: one channel per element)."""
    if water:
        return pos[:, :2], np.full(len(Z), WATER_UA, np.int64), None
    h = nh > 0
    xy = np.concatenate([pos[:, :2], pos[h, :2]])
    hc = BONDED_H + Z[h].astype(np.int64) if per_element else np.full(int(h.sum()), BONDED_H, np.int64)
    code = np.concatenate([Z.astype(np.int64), hc])
    w = np.concatenate([np.ones(len(Z), np.float32), nh[h].astype(np.float32)])
    return xy, code, w


def run(sc, sample, thick, n, dz=2.5, z_mid=4000.0):
    g = Grid(n, sc.footprint)
    dev = g.device
    lam = ph.wavelength(300e3)
    species = sorted(set(LadderConfig.species) | {WATER_UA, BONDED_H} | {BONDED_H + z for z in (6, 7, 8, 15, 16)})
    sb = SliceBuilder(g, 300e3, species, True, None)
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * dz) * g.antialias(g.q_full), dtype=torch.complex64)
    tmax = max(thick)
    z0, z1 = z_mid - tmax / 2, z_mid + tmax / 2
    water = sample == "water"
    kw = dict(solutes=not water, water=water, water_seed=sc.water_seed, lipids=False)
    # explicit and united-atom streams of the same lamella
    ex = sc.sc.iter_slabs(z0, z1, dz, **kw)
    ua = sc.sc.iter_slabs(z0, z1, dz, hydrogens=False, attached_h=True, **kw)
    psi = {"ex": torch.ones((n, n), dtype=torch.complex64, device=dev),
           "ua": torch.ones((n, n), dtype=torch.complex64, device=dev)}
    t_pot = {"ex": 0.0, "ua": 0.0}
    atoms = {"ex": 0, "ua": 0}
    out = {}
    s = 0
    for (za, zb, pe, Ze), (_, _, pu, Zu, nh) in zip(ex, ua):
        Ze = water_codes(Ze) if water else Ze             # explicit water gets the bonding correction too
        for key, (xy, code, w) in (("ex", (pe[:, :2], Ze, None)), ("ua", ua_atoms(pu, Zu, nh, water))):
            sync(dev)
            t = time.perf_counter()
            spec = sb.spectra(xy, code, weights=w)
            sync(dev)
            t_pot[key] += time.perf_counter() - t
            atoms[key] += len(code) if w is None else int(len(Zu))
            psi[key] = torch.fft.ifft2(torch.fft.fft2(psi[key] * sb.transmission(spec)) * prop)
        s += 1
    sync(dev)
    out[f"{int(tmax)}"] = {k: v.cpu().numpy() for k, v in psi.items()}
    return out, dict(t_pot=t_pot, atoms=atoms, slices=s, dx=g.dx, n=n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--n", type=int, default=4096)
    ap.add_argument("--thick", type=float, nargs="+", default=[250.0, 1000.0])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--plot-only", action="store_true")
    ap.add_argument("--out", default=None, help="run folder under runs/ (default hydrogen_study); also names the figure")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = RUNS / args.out
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.plot_only:
        sc = RealScene(args.scene, args.seed, water_cache=False, root=args.scene_root)
        for sample in ("water", "macromolecules"):
            for t in args.thick:
                f = OUT / f"{sample}_t{int(t)}.npz"
                if f.exists():
                    continue
                t0 = time.time()
                waves, info = run(sc, sample, [t], args.n)
                w = waves[f"{int(t)}"]
                np.savez(f, ex=w["ex"], ua=w["ua"], info=json.dumps(info))
                print(f"{sample} {t / 10:g} nm: {time.time() - t0:.0f} s, potential ex {info['t_pot']['ex']:.1f} s"
                      f" ua {info['t_pot']['ua']:.1f} s, atoms ex {info['atoms']['ex']:,} ua {info['atoms']['ua']:,}",
                      flush=True)
    plot(args)


def plot(args):
    style.apply()
    fig, ax = plt.subplots(figsize=(11, 6.5))
    colors = {"water": style.CAT[0], "macromolecules": style.CAT[1]}
    dash = {min(args.thick): "-", max(args.thick): "--"}
    summary = {}
    for sample in ("water", "macromolecules"):
        for t in args.thick:
            f = OUT / f"{sample}_t{int(t)}.npz"
            if not f.exists():
                continue
            d = np.load(f)
            info = json.loads(str(d["info"]))
            ex, ua = d["ex"], d["ua"]
            n, dx = ex.shape[0], info["dx"]
            style.set_grid(n, dx, 2.5)
            idx, qc, _ = M.ring_bins(n, dx, nbins=300, q_max=0.5)
            nb = len(qc)
            err = M.radial_psd(ua - ex, dx, idx, nb)
            sig = M.radial_psd(ex - ex.mean(), dx, idx, nb)
            rel = err / sig
            frc = M.frc(ua - ua.mean(), ex - ex.mean(), idx, nb)
            ax.plot(qc, rel, dash.get(t, "-"), color=colors[sample], lw=2.5,
                    label=f"{'Water' if sample == 'water' else 'Proteins and RNA'}, {t / 10:g} nm")
            summary[f"{sample}_{int(t)}"] = dict(
                rel_err_at={f"{r}A": float(np.interp(1 / r, qc, rel)) for r in (20, 8, 4)},
                frc_at={f"{r}A": float(np.interp(1 / r, qc, frc)) for r in (20, 8, 4)},
                potential_s=info["t_pot"], atoms=info["atoms"],
                speedup_potential=info["t_pot"]["ex"] / max(info["t_pot"]["ua"], 1e-9))
    for r in (20, 8, 4):
        ax.axvline(1 / r, color=style.AXIS, lw=1.5, zorder=0)
        ax.text(1 / r, 1.02, f"{r} Å", transform=ax.get_xaxis_transform(), ha="center", fontsize=15, color=style.INK2)
    ax.set_yscale("log")
    ax.set_xlim(0, 0.5)
    ax.set_xlabel("Spatial frequency (1/Å)")
    ax.set_ylabel("Error power / signal power")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=15, frameon=False)
    fig.subplots_adjust(bottom=0.18)
    fig.text(0.01, 0.0, "United-atom vs explicit hydrogens, multislice exit wave, 300 kV. Signal: exit-wave power "
             "of each sample alone (for water, its own solvent noise).", fontsize=12, color=style.INK2)
    style.save(fig, FIG / f"{OUT.name}.png")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
