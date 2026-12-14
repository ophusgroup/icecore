"""Cost of dose fractionation for one 100 nm lamella of cell1000 (4096^2 pixels of 0.244 A, 2.5 A slices).

    python fig_cost.py

Measured on mallard (one NVIDIA L40S, 32 CPU threads) with frames.py on 50 A of cell1000 at 4096^2
(talk/motion RUN_PLAN.md; summary in $ICECORE_DATA/talk/motion/mallard/cell1000_smoke_cuda/summary.json):
per slice and state 0.031 s potential, 0.0065 s transmission, 0.0040 s wave step; moving and sorting the atoms
43 ns per atom and state on the CPU. Scene stream: the water is generated at about 9 s per 127 A chunk on
32 threads (orchestrator, 13 December), 9 chunks for 100 nm, about 90 s with the solutes.
Frames per tilt: 10, as in Tuijtel et al. 2024 (Sci. Adv. 10:eadk6285). A tilt series of 41 tilts is counted
as 41 untilted lamellae, which is a lower bound (tilted paths are longer).
Potential methods: the measured potential time is icefwd's lookup table (B-spline spread, one FFT per species,
tabulated v_Z(q)). The sample-potential and forward sessions timed one 2.5 A water slice at 0.25 A pixels on the
Mac GPU (M3 Max, MPS; Talks/2026_CZI_cryoET/sample_potential/potential_cost_mps.json): a real-space table read per
pixel took 7 to 17 times the lookup table (256 A and 1024 A footprints), direct integration along z about 150 to
300 times. Those ratios are applied to the L40S potential time here, so those bars are scaled, not run; the
whiskers span the range.
Writes motion/fig_cost.png and cost_model.json.
"""
from __future__ import annotations

import json

import common as C

import matplotlib.pyplot as plt  # noqa: E402

N_SLICES = 400
ATOMS = 9.9e7                     # 100 nm of cell1000, counted while streaming (9.9e6 per 100 A)
T_SCENE = 90.0                    # s, 100 nm streamed once, water generated
FRAMES = 10
SMOKE = C.CACHE / "mallard" / "cell1000_smoke_cuda" / "summary.json"


def per_state():
    d = json.loads(SMOKE.read_text())
    t, n = d["timings_s"], d["states"] * 20
    gpu = {k: t[k] / n * N_SLICES for k in ("potential", "transmission", "multislice")}
    cpu = t["displace"] / d["states"] / d["atoms"] * ATOMS
    return dict(**gpu, move_and_sort=cpu, total=sum(gpu.values()) + cpu)


METHODS = [("lookup table", 1.0, 1.0, 1.0, True),                 # name, ratio (central, low, high), measured
           ("real-space table", (7.4 * 17.0) ** 0.5, 7.4, 17.0, False),
           ("direct integration", (150.0 * 300.0) ** 0.5, 150.0, 300.0, False)]


def main():
    C.apply()
    st = per_state()
    P, rest = st["potential"], st["total"] - st["potential"]
    tilt = lambda F, r: T_SCENE + F * (rest + r * P)                  # noqa: E731
    cases = [("Static\nlookup table", tilt(1, 1.0), None, True)]
    for name, r, lo, hi, measured in METHODS:
        cases.append((f"{FRAMES} frames\n{name}", tilt(FRAMES, r), (tilt(FRAMES, lo), tilt(FRAMES, hi)), measured))
    series = {"41 tilts static, lookup table": 41 * tilt(1, 1.0) / 3600,
              f"41 tilts of {FRAMES} frames, lookup table": 41 * tilt(FRAMES, 1.0) / 3600,
              f"41 tilts of {FRAMES} frames, scene read again per frame": 41 * FRAMES * tilt(1, 1.0) / 3600}
    model = dict(machine="mallard, one L40S, 32 threads", per_state_s=st, scene_stream_s=T_SCENE, frames=FRAMES,
                 one_tilt_minutes={c[0].replace("\n", ", "): c[1] / 60 for c in cases},
                 one_tilt_range_minutes={c[0].replace("\n", ", "): [v / 60 for v in c[2]] for c in cases if c[2]},
                 ratio_frames_to_static=tilt(FRAMES, 1.0) / tilt(1, 1.0), series_hours=series,
                 potential_ratios={m[0]: m[1:4] for m in METHODS})
    (C.HERE / "cost_model.json").write_text(json.dumps(model, indent=1))
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    y = list(range(len(cases)))[::-1]
    for yy, (lab, v, rng, measured) in zip(y, cases):
        m = v / 60
        if measured:
            ax.barh(yy, m, color=C.BLUE, height=0.6)
        else:
            ax.barh(yy, m, color="white", edgecolor=C.BLUE, hatch="///", lw=1.5, height=0.6)
            ax.errorbar(m, yy, xerr=[[m - rng[0] / 60], [rng[1] / 60 - m]], fmt="none", ecolor=C.INK, capsize=5, lw=1.3)
        txt = f"{m:.1f} min" if m < 10 else f"{m:.0f} min" if m < 60 else f"{m / 60:.1f} h"
        xt = (rng[1] / 60 if rng else m) * 1.15
        ax.text(xt, yy, txt, va="center", fontsize=15, color=C.INK)
    ax.set_yticks(y)
    ax.set_yticklabels([c[0] for c in cases], fontsize=15)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 3000)
    ax.set_ylim(-0.5, len(cases) + 0.3)               # headroom for the legend above the first bar
    ax.set_xticks([1, 10, 100, 1000])
    ax.set_xticklabels(["1", "10", "100", "1000"])
    ax.minorticks_off()
    ax.set_xlabel("Time for one tilt of a 100 nm lamella (minutes)")
    ax.set_title("Counts scene build, potentials, absorptive multislice;\n4096² pixels of 0.244 Å, 2.5 Å slices",
                 fontsize=14, pad=8)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=C.BLUE, label="Measured, one L40S GPU"),
                       Patch(facecolor="white", edgecolor=C.BLUE, hatch="///", label="Scaled by time ratios on an M3 Max GPU")],
              loc="upper right", fontsize=13, frameon=False)
    C.save(fig, "fig_cost.png")
    print(json.dumps(model, indent=1))


if __name__ == "__main__":
    main()
