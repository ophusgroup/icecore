"""Cost of dose fractionation for one tilt of a 100 nm lamella of cell1000 (4096^2 pixels of 0.244 A, 2.5 A slices).

    python fig_cost.py [--run DIR] [--make-s 90]

Why 10 frames do not cost 10 static tilts: in a tilt series the atoms are made once and every tilt reads them back;
only moving them, the potential and the multislice repeat for each frame. One tilt costs  read + F x frame,  so
10 frames over a static tilt is (read + 10 frame) / (read + frame): 5.7x with the timed read. If the atoms were
made again for every tilt (90 s), the same formula gives 2.5x (notes only).

Per frame (timed): the full mallard run cell1000_t1000_first (one NVIDIA L40S, CPU threads of the same workstation;
$ICECORE_DATA/talk/motion/mallard/cell1000_t1000_first/summary.json), 61 states (6 motion models x 10 frames + the
static wave) through all 400 slices: stage time over 61. Moving and sorting the atoms runs on the CPU (numba),
potential (lookup table), transmission and wave step on the GPU.
Atoms read once per tilt: the run's "scene" stage, 16 s, water read from its cache plus the proteins (timed, untilted).
Atoms made once per tilt series: about 90 s (estimate: water at the timed rate of about 9 s per 127 A chunk on
32 CPU threads, 9 chunks, plus the proteins; orchestrator, 13 December).
Only workstation numbers (FEEDBACK v07: no Mac numbers). Writes motion/fig_cost.png and cost_model.json
(ratio_frames_to_static is read by fig_motion_error.py and talk/synthesis/grid_numbers.py).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import common as C

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

FRAMES = 10
TILTS = 41


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(C.CACHE / "mallard" / "cell1000_t1000_first"))
    ap.add_argument("--make-s", type=float, default=90.0, help="making the atoms of 100 nm once per series (estimate)")
    args = ap.parse_args()
    d = json.loads((Path(args.run) / "summary.json").read_text())
    t, n = d["timings_s"], d["states"]
    stages = dict(move_atoms_cpu=t["displace"] / n, potential=t["potential"] / n,
                  transmission=t["transmission"] / n, multislice=t["multislice"] / n)
    frame = sum(stages.values())
    make, read = args.make_s, t["scene"]
    tilt = lambda a, F: a + F * frame                                        # noqa: E731
    static, frames, reread = tilt(read, 1), tilt(read, FRAMES), FRAMES * tilt(read, 1)
    model = dict(machine="one L40S GPU, CPU threads of the same workstation",
                 source=str(Path(args.run) / "summary.json"), frames=FRAMES,
                 per_frame_s=dict(**stages, total=frame),
                 atoms_s=dict(read_once_per_tilt_timed=read, made_once_per_series_estimate=make),
                 one_tilt_s={"static": static, f"{FRAMES} frames": frames,
                              f"{FRAMES} frames, atoms read each frame": reread},
                 ratio_frames_to_static=frames / static,
                 ratio_frames_to_static_atoms_made_every_tilt=tilt(make, FRAMES) / tilt(make, 1),
                 series_hours={f"{TILTS} tilts static": (make + TILTS * static) / 3600,
                               f"{TILTS} tilts of {FRAMES} frames": (make + TILTS * frames) / 3600},
                 series_note="atoms made once (90 s), then read for every tilt; tilts counted as untilted",
                 per_slice_step_ms=1000 * (stages["transmission"] + stages["multislice"]) / 400)
    (C.HERE / "cost_model.json").write_text(json.dumps(model, indent=1))

    C.apply()
    GREYC, BLUEC = "#c9c9c9", C.BLUE
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    rows = [("Static tilt", [("a", read), ("f", frame)]),
            (f"{FRAMES} frames", [("a", read)] + [("f", frame)] * FRAMES),
            (f"{FRAMES} frames, atoms\nread every frame", [("a", read), ("f", frame)] * FRAMES)]
    y = list(range(len(rows)))[::-1]
    for yy, (lab, segs) in zip(y, rows):
        x0 = 0.0
        for kind, w in segs:
            ax.barh(yy, w, left=x0, height=0.58, color=GREYC if kind == "a" else BLUEC, edgecolor="white", lw=0.8)
            x0 += w
        ratio = x0 / static
        short = lambda v: f"{v:.1f}".removesuffix(".0")                   # noqa: E731
        txt = f"{x0:.0f} s" + ("" if lab.startswith("Static") else f"  ({short(ratio)}×)")
        ax.text(x0 + 6, yy, txt, va="center", fontsize=15, color=C.INK)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=15)
    ax.set_xlim(0, 450)
    ax.set_ylim(-0.5, len(rows) - 0.5)
    ax.set_xlabel("Time for one tilt, 100 nm lamella (seconds)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.legend(handles=[Patch(color=GREYC, label=f"Read atoms, once per tilt: {read:.0f} s (CPU)"),
                       Patch(color=BLUEC, label=f"Each frame: move atoms, potential, multislice: {frame:.0f} s (one L40S)")],
              loc="lower right", bbox_to_anchor=(1.0, 1.0), fontsize=13, frameon=False)   # above the bars
    C.save(fig, "fig_cost.png")
    print(json.dumps(model, indent=1))


if __name__ == "__main__":
    main()
