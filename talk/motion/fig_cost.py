"""Cost of dose fractionation for one 100 nm lamella of cell1000 (4096^2 pixels of 0.244 A, 2.5 A slices).

    python fig_cost.py

Measured on mallard (one NVIDIA L40S, 32 CPU threads) with frames.py on 50 A of cell1000 at 4096^2
(talk/motion RUN_PLAN.md; summary in $ICECORE_DATA/talk/motion/mallard/cell1000_smoke_cuda/summary.json):
per slice and state 0.031 s potential, 0.0065 s transmission, 0.0040 s wave step; moving and sorting the atoms
43 ns per atom and state on the CPU. Scene stream: the water is generated at about 9 s per 127 A chunk on
32 threads (orchestrator, 13 December), 9 chunks for 100 nm, about 90 s with the solutes.
Frames per tilt: 10, as in Tuijtel et al. 2024 (Sci. Adv. 10:eadk6285). A tilt series of 41 tilts is counted
as 41 untilted lamellae, which is a lower bound (tilted paths are longer).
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


def main():
    C.apply()
    st = per_state()
    s = st["total"]
    one_static = T_SCENE + s
    one_tilt = lambda F: T_SCENE + (1 + F) * s                        # noqa: E731
    naive = lambda F: F * one_static                                  # noqa: E731
    cases = [
        ("One static image", one_static / 60),
        (f"One tilt in {FRAMES} frames", one_tilt(FRAMES) / 60),
        ("41 tilts, static", 41 * one_static / 60),
        (f"41 tilts of {FRAMES} frames", 41 * one_tilt(FRAMES) / 60),
        (f"41 tilts of {FRAMES} frames, scene\nstreamed once per frame", 41 * naive(FRAMES) / 60),
    ]
    model = dict(machine="mallard, one L40S, 32 threads", per_state_s=st, scene_stream_s=T_SCENE, frames=FRAMES,
                 minutes={k.replace("\n", " "): v for k, v in cases})
    (C.HERE / "cost_model.json").write_text(json.dumps(model, indent=1))
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    y = list(range(len(cases)))[::-1]
    cols = [C.GREY, C.BLUE, C.GREY, C.BLUE, C.ORANGE]
    for yy, (lab, v), c in zip(y, cases, cols):
        ax.barh(yy, v, color=c, height=0.62)
        txt = f"{v:.1f} min" if v < 60 else f"{v / 60:.1f} h"
        ax.text(v * 1.12, yy, txt, va="center", fontsize=15, color=C.INK)
    ax.set_yticks(y)
    ax.set_yticklabels([c[0] for c in cases], fontsize=15)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 3000)
    ax.set_xticks([1, 10, 100, 1000])
    ax.set_xticklabels(["1", "10", "100", "1000"])
    ax.minorticks_off()
    ax.set_xlabel("Time for one 100 nm lamella (minutes)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    C.save(fig, "fig_cost.png")
    print(json.dumps(model, indent=1))


if __name__ == "__main__":
    main()
