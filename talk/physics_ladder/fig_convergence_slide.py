"""Convergence of the multislice reference in slice thickness and pixel size, in units of shot noise.

    ~/data/icecore/env/scene/bin/python fig_convergence_slide.py

Inputs (64 Å column of water with ubiquitin at the mid-plane, multislice with the band-limit
absorptive term, 300 kV):
  pixel size:      $ICECORE_DATA/forward/runs/pixel_study/engine_dx*_abs1_seed0_dz2.5.npz
                   (forward/scripts/pixel_study.py), reference 0.05 Å pixels, 2.5 Å slices
  slice thickness: $ICECORE_DATA/talk/physics_ladder/slice_dz*.npz (slice_waves.py),
                   reference 0.625 Å slices, 0.25 Å pixels
  cost:            $ICECORE_DATA/forward/runs/slice_cost_F1024.json (seconds per slice, 1024 Å field)
Images are formed from the exit-wave coefficients with a 10 mrad aperture and 3 µm underfocus
(icefwd.optics.Optics), as in forward/scripts/fig_pixel_study.py. The error is the power of the
contrast difference averaged over a band, divided by the shot-noise power 1/(D <I_zlp>) at
D = 3 e/Å², where <I_zlp> is the intensity inside the aperture times exp(-t / 395 nm), the
zero-loss attenuation used for the ladder.
"""
import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
from icefwd.optics import Optics  # noqa: E402

DATA = Path.home() / "data/icecore"
L, N_IMG, DOSE, LAMBDA_IN = 64.0, 160, 3.0, 3950.0
TH = [250, 500, 1000, 2000, 4000, 8000]
SHOW = {250: S.RUNG_COLOR[1], 8000: S.INK}
BANDS = {"20A": (1 / 25.0, 1 / 16.0), "4A": (1 / 5.0, 1 / 3.2)}
opt = Optics()


def load(pattern, regex):
    runs = {}
    for f in sorted(pattern):
        runs[float(re.search(regex, f.name).group(1))] = dict(np.load(f))
    return runs


def errors(runs, ref_key):
    ref = runs[ref_key]
    hx, hy = ref["hx"], ref["hy"]
    q = np.hypot(hx, hy) / L
    H = opt.transfer(q, 1 / L)
    idx = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(hx, hy))}
    fq = np.fft.fftfreq(N_IMG, d=L / N_IMG)
    qq = np.hypot(fq[:, None], fq[None, :])
    rings = {b: (qq >= lo) & (qq < hi) for b, (lo, hi) in BANDS.items()}
    area = (L / N_IMG) ** 2

    def on_ref(r, c):
        if len(c) == len(hx) and np.array_equal(r["hx"], hx):
            return c
        out = np.zeros(len(hx), complex)
        for a, b, v in zip(r["hx"], r["hy"], c):
            i = idx.get((int(a), int(b)))
            if i is not None:
                out[i] = v
        return out

    def contrast(c):
        F = np.zeros((N_IMG, N_IMG), complex)
        F[hx % N_IMG, hy % N_IMG] = c * H * N_IMG ** 2
        img = np.abs(np.fft.ifft2(F)) ** 2
        return img / img.mean() - 1, img.mean()

    out = {}
    for key, r in runs.items():
        if key == ref_key:
            continue
        res = {b: [] for b in BANDS}
        for t in TH:
            ca, _ = contrast(on_ref(r, r[f"c_{t}"]))
            cb, mean_i = contrast(ref[f"c_{t}"])
            shot = 1.0 / (DOSE * mean_i * np.exp(-t / LAMBDA_IN))
            d = np.abs(np.fft.fft2(ca - cb)) ** 2 * area ** 2 / L ** 2
            for b, m in rings.items():
                res[b].append(float(d[m].mean() / shot))
        out[key] = res
    return out


pix = errors(load((DATA / "forward/runs/pixel_study").glob("engine_dx*_abs1_seed0_dz2.5.npz"), r"dx([\d.]+)_abs"), 0.05)
slc = errors(load((DATA / "talk/physics_ladder").glob("slice_dz*.npz"), r"dz([\d.]+)\.npz"), 0.625)
cost = {c["pixel"]: c["potential"] + c["transmission"] + c["wave_step"]
        for c in json.loads((DATA / "forward/runs/slice_cost_F1024.json").read_text())}   # ms per slice
(S.OUT / "convergence_summary.json").write_text(json.dumps(
    {"pixel": {str(k): v for k, v in pix.items()}, "slice": {str(k): v for k, v in slc.items()},
     "ms_per_slice_F1024": {str(k): v for k, v in cost.items()}, "thickness_A": TH}, indent=1))

S.apply(14)
fig, axs = plt.subplots(1, 2, figsize=(8.3, 3.9), sharey=True)
ls = {"20A": "-", "4A": "--"}
for ax, data, xlabel, chosen in ((axs[0], slc, "Slice thickness (Å)", 2.5), (axs[1], pix, "Pixel size (Å)", 0.25)):
    xs = sorted(data)
    ax.axvline(chosen, color="#c9c9c9", lw=9, zorder=0, solid_capstyle="butt")
    ax.axhline(1.0, color=S.INK, lw=1.4, ls="--", zorder=1)
    ax.axhline(1e-4, color=S.INK2, lw=1.3, ls=":", zorder=1)  # average of 1e4 particles (noise slide, proposed)
    for b in BANDS:
        for t, col in SHOW.items():
            i = TH.index(t)
            ax.plot(xs, [data[x][b][i] for x in xs], ls[b], marker="o", color=col, ms=4.5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.minorticks_off()
    ax.set_xlabel(xlabel)
axs[0].set_ylabel("Error / shot noise")
axs[0].set_ylim(1e-7, 3)
axs[0].set_yticks([1e-6, 1e-4, 1e-2, 1])
axs[0].set_yticklabels([r"$10^{-6}$", r"$10^{-4}$", r"$10^{-2}$", "1"])
for ax in axs:
    ax.yaxis.grid(False)
axs[0].text(1.0, 0.75, "one tilt, 3 e/Å²", fontsize=11, color=S.INK, va="top")
axs[0].text(1.0, 1.4e-4, r"average of $10^4$ particles", fontsize=11, color=S.INK2, va="bottom")
dz = sorted(slc)
axs[0].set_xticks(dz)
axs[0].set_xticklabels([f"{d:g}" for d in dz])
axs[0].set_xlim(0.95, 6.5)
px_t = [0.0625, 0.125, 0.25, 0.5, 1.0]
axs[1].set_xticks(px_t)
axs[1].set_xticklabels(["1/16", "1/8", "1/4", "1/2", "1"])
axs[1].set_xlim(0.05, 1.25)
# cost along the top of each panel
for x in dz:
    axs[0].text(x, 1.9, f"{int(8000 / x)}", ha="center", va="bottom", fontsize=11, color=S.INK2)
axs[0].text(0.5, 1.13, "slices for 800 nm", transform=axs[0].transAxes, ha="center", fontsize=11, color=S.INK2)
for x in sorted(cost):
    axs[1].text(x, 1.9, f"{cost[x] / 1000:.2g}", ha="center", va="bottom", fontsize=11, color=S.INK2)
axs[1].text(0.5, 1.13, "seconds per slice, 1024 Å field", transform=axs[1].transAxes, ha="center", fontsize=11, color=S.INK2)
h = [plt.Line2D([], [], color=SHOW[250], lw=2.2, label="25 nm"), plt.Line2D([], [], color=SHOW[8000], lw=2.2, label="800 nm"),
     plt.Line2D([], [], color=S.INK2, lw=2.2, ls="-", label="near 20 Å"), plt.Line2D([], [], color=S.INK2, lw=2.2, ls="--", label="near 4 Å")]
axs[0].legend(handles=h, loc="center", bbox_to_anchor=(0.5, 0.66), fontsize=11, ncol=2, handlelength=1.6, columnspacing=1.0)
fig.subplots_adjust(wspace=0.08, left=0.1, right=0.99, bottom=0.15, top=0.86)
fig.savefig(S.OUT / "convergence.png")
for name, data in (("slice", slc), ("pixel", pix)):
    for x in sorted(data):
        print(name, x, {b: np.round(np.array(data[x][b])[[0, 5]], 6).tolist() for b in BANDS})
