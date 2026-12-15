"""Convergence of the multislice reference in slice thickness and pixel size, over the shot noise of one tilt.

    ~/data/icecore/env/scene/bin/python fig_convergence_slide.py [SLICE_TAG]

Inputs (64 Å column of water with ubiquitin at the mid-plane, multislice with the band-limit
absorptive term, 300 kV):
  pixel size:      $ICECORE_DATA/forward/runs/pixel_study/engine_dx*_abs1_seed0_dz2.5.npz
                   (forward/scripts/pixel_study.py), reference 0.05 Å pixels, 2.5 Å slices
  slice thickness: $ICECORE_DATA/talk/physics_ladder/slice_<SLICE_TAG>_dz*.npz (slice_waves.py, default
                   tag mip: corrected water, slices 0.625 to 40 Å, lamellae 24 to 800 nm),
                   reference 0.625 Å slices, 0.25 Å pixels
  cost:            $ICECORE_DATA/talk/physics_ladder/slice_cost_dz_F1024.json (slice_cost_dz.py, L40S):
                   seconds for one 200 nm image (as the grid quotes), 1024 Å field, for each slice (at 0.25 Å pixels) and each
                   pixel (at 2.5 Å slices); without it, the older Mac per-slice table
                   $ICECORE_DATA/forward/runs/slice_cost_F1024.json
Images are formed from the exit-wave coefficients with a 10 mrad aperture and 3 µm underfocus
(icefwd.optics.Optics), as in forward/scripts/fig_pixel_study.py. The error is the power of the
contrast difference averaged over a band (20, 7 and 3 Å, talk/deck/CONVENTIONS.md), divided by the shot
noise power of one tilt, 1/(D <I_zlp>) at D = 3 e/Å², where <I_zlp> is the intensity inside the aperture
times exp(-t / 395 nm), the zero-loss attenuation used for the ladder. The plot shows, for each setting
and band, the largest error over lamellae from 25 to 800 nm, against the 10% pass line.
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
SLICE_TAG = sys.argv[1] if len(sys.argv) > 1 else "mip"
BANDS = S.BANDS
opt = Optics()


def load(pattern, regex):
    runs = {}
    for f in sorted(pattern):
        runs[float(re.search(regex, f.name).group(1))] = dict(np.load(f))
    return runs


def thicknesses(run):
    return sorted(int(k[2:]) for k in run if k.startswith("c_"))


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
        for t in thicknesses(ref):
            ca, _ = contrast(on_ref(r, r[f"c_{t}"]))
            cb, mean_i = contrast(ref[f"c_{t}"])
            shot = 1.0 / (DOSE * mean_i * np.exp(-t / LAMBDA_IN))
            d = np.abs(np.fft.fft2(ca - cb)) ** 2 * area ** 2 / L ** 2
            for b, m in rings.items():
                res[b].append(float(d[m].mean() / shot))
        out[key] = res
    return out


pix_runs = load((DATA / "forward/runs/pixel_study").glob("engine_dx*_abs1_seed0_dz2.5.npz"), r"dx([\d.]+)_abs")
slc_runs = load((DATA / "talk/physics_ladder").glob(f"slice_{SLICE_TAG}_dz*.npz"), r"dz([\d.]+)\.npz")
assert slc_runs, f"no slice_{SLICE_TAG}_dz*.npz"
slc_meta = json.loads(str(slc_runs[0.625]["meta"]))
pix = errors(pix_runs, 0.05)
slc = errors(slc_runs, 0.625)
# L40S times from slice_cost_dz.py (the Mac table is no longer quoted anywhere)
rows = json.loads((DATA / "talk/physics_ladder/slice_cost_dz_F1024.json").read_text())
cost_slice = {r["dz"]: r["s_800nm"] / 4 for r in rows if r["kind"] == "dz"}      # 200 nm image
cost_pix = {r["pixel"]: r["s_800nm"] / 4 for r in rows if r["kind"] == "pixel"}
cost_dev = rows[0]["gpu"] or rows[0]["device"]
assert "L40S" in cost_dev, cost_dev
# potential per slice = fixed part (one FFT per species channel) + deposit per atom, for the full-cell estimate
dzr = [r for r in rows if r["kind"] == "dz"]
pot_ns_per_atom, pot_ms_fixed = np.polyfit([r["atoms_per_slice"] for r in dzr], [r["potential"] for r in dzr], 1)
pot_ns_per_atom *= 1e6
(S.OUT / "convergence_summary.json").write_text(json.dumps(
    {"pixel": {str(k): v for k, v in pix.items()}, "slice": {str(k): v for k, v in slc.items()},
     "s_200nm_F1024_slice": {str(k): v for k, v in cost_slice.items()},
     "s_200nm_F1024_pixel": {str(k): v for k, v in cost_pix.items()}, "cost_device": cost_dev,
     "potential_ns_per_atom": pot_ns_per_atom, "potential_ms_per_slice_fixed": pot_ms_fixed,
     "slice_tag": SLICE_TAG, "slice_bonding": slc_meta.get("bonding", "none"),
     "thickness_A_slice": thicknesses(slc_runs[0.625]), "thickness_A_pixel": thicknesses(pix_runs[0.05])},
    indent=1))


GPU_SHORT = cost_dev.replace("NVIDIA ", "")


def secs(v):
    return f"{v:.2g}" if v < 10 else f"{v:.0f}"


S.apply(14)
fig, axs = plt.subplots(1, 2, figsize=(8.3, 3.7), sharey=True)
for ax, data, xlabel, chosen in ((axs[0], slc, "Slice thickness (Å)", 2.5), (axs[1], pix, "Pixel size (Å)", 0.25)):
    xs = sorted(data)
    ax.axvline(chosen, color="#d9d9d9", lw=10, zorder=0, solid_capstyle="butt")
    S.error_axis(ax, 1e-8, 10, label=(ax is axs[0]))
    for b in S.BAND_KEYS:
        ax.plot(xs, [max(data[x][b]) for x in xs], "-", marker=S.BAND_MARKER[b], color=S.BAND_COLOR[b], ms=5.5,
                label=S.BAND_LABEL[b])
    ax.set_xscale("log")
    ax.minorticks_off()
    ax.set_xlabel(xlabel)
    # the grey band marks the benchmark setting (2.5 Å slices, 0.244 Å pixels)
    ax.text(chosen, 2.0, "benchmark", ha="center", va="bottom", fontsize=11, color=S.INK2)
axs[0].text(3.15, S.PASS * 1.3, S.PASS_LABEL, fontsize=11, color=S.INK, va="bottom")
dz = sorted(slc)
axs[0].set_xticks(dz)
axs[0].set_xticklabels([f"{d:g}" for d in dz])
axs[0].set_xlim(dz[0] / 1.35, dz[-1] * 1.35)
px_t = [0.0625, 0.125, 0.25, 0.5, 1.0]
axs[1].set_xticks(px_t)
axs[1].set_xticklabels(["1/16", "1/8", "1/4", "1/2", "1"])
axs[1].set_xlim(0.05, 1.25)
# cost along the top of each panel: seconds for one 200 nm image, 1024 Å field
for ax, cost, xs in ((axs[0], cost_slice, dz), (axs[1], cost_pix, px_t)):
    for x in xs:
        if x in cost:
            ax.text(x, 1.02, secs(cost[x]), ha="center", va="bottom", fontsize=12, color=S.INK2,
                    transform=ax.get_xaxis_transform())
    ax.text(0.5, 1.12, f"seconds: water only, one 200 nm image, one {GPU_SHORT}", transform=ax.transAxes,
            ha="center", fontsize=11,
            color=S.INK2)
if not cost_slice:
    for x in dz:
        axs[0].text(x, 1.02, f"{int(2000 / x)}", ha="center", va="bottom", fontsize=12, color=S.INK2,
                    transform=axs[0].get_xaxis_transform())
    axs[0].texts[-len(dz) - 1].set_text("slices per 200 nm image")
# in the slice panel: lower right there covers neither a line nor the grey band (Colin, v18 review)
axs[0].legend(loc="lower right", fontsize=12, handlelength=1.6, borderaxespad=0.2, labelspacing=0.3)
fig.subplots_adjust(wspace=0.08, left=0.1, right=0.99, bottom=0.15, top=0.85)
fig.savefig(S.OUT / "convergence.png")
for name, data in (("slice", slc), ("pixel", pix)):
    for x in sorted(data):
        print(name, x, {b: f"{max(data[x][b]):.1e}" for b in BANDS})
