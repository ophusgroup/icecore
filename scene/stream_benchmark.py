"""Stream a whole scene slab by slab and record the time and atom count of every slab.

    python stream_benchmark.py NAME [--dz 2.5] [--cache] [--thickness 8000]

Writes figs/<NAME>_stream.json (summary), figs/<NAME>_stream.png and, next to the scene, stream_slabs.npy
with one row per slab: z0, z1, atoms, seconds, mass (Da).
"""
import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cellscene import AMU_A3_TO_G_CM3, MASS, Scene


def arg(flag, default):
    return float(sys.argv[sys.argv.index(flag) + 1]) if flag in sys.argv else default


name = sys.argv[1]
dz = arg("--dz", 2.5)
sc = Scene.load(name, water_cache="--cache" in sys.argv)
z0, z1 = sc.lamella(arg("--thickness", sc.Lz))
figs = Path(__file__).parent / "figs"
rows = []
elem = np.zeros(64)
t_start = t = time.time()
for za, zb, pos, Z in sc.iter_slabs(z0, z1, dz):
    cnt = np.bincount(Z, minlength=64)
    elem += cnt
    now = time.time()
    rows.append((za, zb, len(Z), now - t, float(cnt @ MASS)))
    t = now
    if len(rows) % 200 == 0:
        print(f"z = {zb:7.1f} A  {len(rows)} slabs  {elem.sum():.3e} atoms  {now - t_start:7.0f} s", flush=True)
rows = np.array(rows)
total = time.time() - t_start
np.save(sc.folder / "stream_slabs.npy", rows)
gen = sc.log.get("water_chunks", [])
out = dict(scene=name, footprint_A=[sc.Lx, sc.Ly], z_range_A=[z0, z1], dz_A=dz, slabs=int(len(rows)), atoms=int(rows[:, 2].sum()),
           seconds=total, atoms_per_second=float(rows[:, 2].sum() / total), atoms_per_slab_mean=float(rows[:, 2].mean()),
           atoms_per_slab_min=int(rows[:, 2].min()), atoms_per_slab_max=int(rows[:, 2].max()),
           seconds_per_slab_mean=float(rows[:, 3].mean()), seconds_per_slab_max=float(rows[:, 3].max()),
           density_g_cm3=float(rows[:, 4].sum() / (sc.Lx * sc.Ly * (z1 - z0)) * AMU_A3_TO_G_CM3),
           water_chunks_generated=len(gen), water_from_disk_cache=bool(sc.water_cache and len(gen) == 0),
           water_molecules_per_second=float(sum(g["molecules_bulk"] for g in gen) / max(sum(g["seconds_generate"] for g in gen), 1e-9)) if gen else None,
           seconds_generate_water=float(sum(g["seconds_generate"] for g in gen)), seconds_carve_water=float(sum(g["seconds_carve"] for g in gen)),
           atom_fraction={s: float(elem[z] / elem.sum()) for z, s in ((1, "H"), (6, "C"), (7, "N"), (8, "O"), (15, "P"), (16, "S"))})
(figs / f"{name}_stream.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

zc = 0.5 * (rows[:, 0] + rows[:, 1]) / 10
fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
ax[0].plot(zc, rows[:, 2] / 1e6, "k-", lw=0.8)
ax[0].set_ylabel(f"atoms per {dz:g} A slab (millions)")
ax[1].plot(zc, rows[:, 4] / (sc.Lx * sc.Ly * (rows[:, 1] - rows[:, 0])) * AMU_A3_TO_G_CM3, "k-", lw=0.8)
ax[1].set_ylabel("density (g/cm$^3$)")
ax[2].plot(zc, np.cumsum(rows[:, 3]) / 60, "k-")
ax[2].set_ylabel("elapsed time (min)")
for a in ax:
    a.set_xlabel("z (nm)")
fig.suptitle(f"{name}: {out['atoms']:.3e} atoms streamed in {total / 60:.1f} min ({'water read from disk' if out['water_from_disk_cache'] else 'water generated on the fly'})", fontsize=10)
fig.tight_layout()
fig.savefig(figs / f"{name}_stream.png", dpi=120)
