"""Cost of dose fractionation for one 100 nm lamella of cell1000 (4096^2 pixels of 0.244 A, 2.5 A slices).

    python fig_cost.py

Per state (one potential build, transmission and wave step for 400 slices): the per-slice timings of the
forward session at 0.25 A pixels (forward/runs/slice_cost_F1024.json, M3 Max GPU). Scene stream: 100 A of
cell1000 with the water cache took 7.4 s on this Mac under load (13 December, load average 100),
so 74 s for 100 nm. Atom displacement: 22 ns per atom and frame (numba, test_motion.py --numba), 1.0e8 atoms.
A tilt series of 41 tilts is counted as 41 untilted lamellae, which is a lower bound (tilted paths are longer).
Writes motion/fig_cost.png and cost_model.json.
"""
from __future__ import annotations

import json

import common as C

import matplotlib.pyplot as plt  # noqa: E402

N_SLICES = 400
ATOMS = 9.9e7                     # 100 nm of cell1000, counted while streaming (9.9e6 per 100 A)
T_SCENE = 74.0                    # s, 100 nm streamed once from the water cache
T_DISP = 22e-9 * ATOMS            # s per frame


def per_state():
    rows = json.loads((C.FORWARD_RUNS / "slice_cost_F1024.json").read_text())
    r = next(r for r in rows if r["n"] == 4096)
    ms = r["potential"] + r["transmission"] + r["wave_step"]
    return dict(potential=r["potential"] * N_SLICES / 1e3, transmission=r["transmission"] * N_SLICES / 1e3,
                wave=r["wave_step"] * N_SLICES / 1e3, total=ms * N_SLICES / 1e3, atoms_per_slice=r["atoms_per_slice"])


def main():
    C.apply()
    st = per_state()
    s = st["total"]
    one_static = T_SCENE + s
    one_tilt = lambda F: T_SCENE + (1 + F) * s + F * T_DISP          # noqa: E731
    naive = lambda F: F * one_static                                  # noqa: E731
    cases = [
        ("One static image", one_static / 60),
        ("One tilt in 8 frames", one_tilt(8) / 60),
        ("41 tilts, static", 41 * one_static / 60),
        ("41 tilts of 8 frames", 41 * one_tilt(8) / 60),
        ("41 tilts of 8 frames, scene\nstreamed once per frame", 41 * naive(8) / 60),
    ]
    model = dict(per_state_s=st, scene_stream_s=T_SCENE, displace_per_frame_s=T_DISP,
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
