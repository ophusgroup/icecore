"""Smoke test of water streaming in a scene: python water_scene_test.py NAME"""
import sys, time
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from cellscene import Scene, MASS, AMU_A3_TO_G_CM3

sc = Scene.load(sys.argv[1])
t0 = time.time()
tot = 0
for z0, z1, pos, Z in sc.iter_slabs(3900.0, 4100.0, 20.0):
    tot += len(Z)
    dens = MASS[Z].sum() / (sc.Lx * sc.Ly * (z1 - z0)) * AMU_A3_TO_G_CM3
    print(f"slab {z0:7.1f}-{z1:7.1f}: atoms {len(Z):9d}  H {np.mean(Z==1):.3f} C {np.mean(Z==6):.3f} N {np.mean(Z==7):.3f} O {np.mean(Z==8):.3f} P {np.mean(Z==15):.4f} "
          f" z range {pos[:,2].min():8.2f} {pos[:,2].max():8.2f}  density {dens:.3f} g/cm3", flush=True)
print(f"total {tot} atoms in {time.time()-t0:.1f} s")
for r in sc.log.get("water_chunks", []):
    print(r)
