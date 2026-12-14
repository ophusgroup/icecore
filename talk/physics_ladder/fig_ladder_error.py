"""Error of each approximate rung against multislice, in units of shot noise, vs thickness.

    ~/data/icecore/env/scene/bin/python fig_ladder_error.py [TAG]

Reads $ICECORE_DATA/forward/runs/TAG/analysis.npz (forward/scripts/analyze_ladder.py) and
cost_table.json (forward/scripts/cost_benchmark.py). The error of a rung is the power of
its contrast image minus the multislice contrast image, averaged over a resolution band;
we divide it by the shot-noise power 1/(D <I_zlp>) at D = 3 e/Å² per tilt, so a value of 1
means the model error is as large as the counting noise in one tilt image.

Thresholds follow the noise slide (noise-slide-notes.md, 2026-12-13, proposed and not yet
confirmed by Colin): a single tomogram needs error below the counting noise of one tilt
(line at 1, judged near 20 Å); a subtomogram average of N particles needs error below 1/N of
it, since noise averages down and model error does not (line at 1e-4 for N = 1e4, judged
near 4 Å). The full-field error is an upper bound on the error of the target alone.
"""
N_AVG = 1e4
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
S.apply(14)
A = np.load(S.RUNS / TAG / "analysis.npz")
t = np.asarray(A["thicknesses"]) / 10
fig, axs = plt.subplots(1, 2, figsize=(6.7, 3.25), sharey=True)
for ax, band in zip(axs, ("20A", "4A")):
    shot = A[f"band_{band}_shot"]
    ax.axhline(1.0, color=S.INK, lw=1.4, ls="--")
    if band == "4A":
        ax.axhline(1 / N_AVG, color=S.INK2, lw=1.3, ls=":")
    ax.plot(t, A[f"band_{band}_solvent"] / shot, color="#9a9a9a", lw=5, alpha=0.45, solid_capstyle="round")
    for r in (1, 2, 3):
        ax.plot(t, A[f"band_{band}_err_r{r}"] / shot, "-o", color=S.RUNG_COLOR[r], ms=4.5)
    S.thickness_axis(ax)
    ax.set_yscale("log")
    ax.set_ylim(3e-5, 4)
    ax.minorticks_off()
    ax.set_title(S.BAND_NAME[band], pad=4)
    ax.set_xlabel("Lamella thickness (nm)")
axs[0].set_ylabel("Error / shot noise")
axs[0].set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
axs[0].set_yticklabels([r"$10^{-4}$", r"$10^{-3}$", r"$10^{-2}$", "0.1", "1"])
axs[0].text(22, 1.3, "one tilt, 3 e/Å²", fontsize=11, color=S.INK, va="bottom")
axs[1].text(22, 1.3, "one tilt", fontsize=11, color=S.INK, va="bottom")
axs[1].text(980, 1 / N_AVG * 1.4, r"average of $10^4$ particles", fontsize=11, color=S.INK2, va="bottom", ha="right")
axs[0].text(22, 0.32, "solvent noise", fontsize=11, color="#7a7a7a", ha="left", va="bottom")
fig.subplots_adjust(wspace=0.08, left=0.12, right=0.99, bottom=0.17, top=0.9)
fig.savefig(S.OUT / "ladder_error.png")

# compute cost per rung for the sketch labels
cost = json.loads((S.RUNS / TAG / "cost_table.json").read_text())
row = max(cost["rows"], key=lambda r: r["thickness_nm"])
summary = {"tag": TAG, "n": cost["n"], "pixel": cost["pixel"], "footprint": cost["footprint"],
           "device": cost["device"], "thickness_nm": row["thickness_nm"],
           "wall_s": {r: row[f"rung{r}_s"] for r in range(1, 6)}}
for band in ("20A", "4A"):
    shot = A[f"band_{band}_shot"]
    summary[f"ratio_{band}"] = {r: (A[f"band_{band}_err_r{r}"] / shot).tolist() for r in (1, 2, 3, 5)}
    summary[f"solvent_ratio_{band}"] = (A[f"band_{band}_solvent"] / shot).tolist()
(S.OUT / "ladder_summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary["wall_s"]), summary["n"], summary["device"])
for band in ("20A", "4A"):
    for r in (1, 2, 3, 5):
        print(band, r, np.round(summary[f"ratio_{band}"][r], 4))
