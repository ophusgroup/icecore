"""Quick-look images of a scene:  python quicklook.py NAME [--water]

Writes figs/<NAME>_lamellae.png (projected mass for each lamella thickness, 2 A pixels)
and figs/<NAME>_side_xz.png (side view of a 300 A thick section in y).
"""
import sys, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cellscene import Scene, MASS, _accum2d

name = sys.argv[1]
water = "--water" in sys.argv
tag = "" if not water else "_water"
sc = Scene.load(name, water_cache=water)
figs = Path(__file__).parent / "figs"
figs.mkdir(exist_ok=True)
zc = 0.5 * sc.Lz
pix = 2.0
thick = [250, 500, 1000, 2000, 4000, 8000]
t0 = time.time()
# nested lamellae: accumulate shells from the mid-plane outwards
edges = [0] + [t / 2 for t in thick]
img = None
imgs = []
lam_file = figs / f"{name}_lamellae{tag}.npy"
if "--replot" in sys.argv and lam_file.exists():
    imgs = list(np.load(lam_file))
    edges = [0]
for a, b in zip(edges[:-1], edges[1:]):
    part = sc.project(zc - b, zc - a, pix, water=water) + sc.project(zc + a, zc + b, pix, water=water)
    img = part if img is None else img + part
    imgs.append(img.copy())
    print(f"lamella {2*b/10:.0f} nm: mean projected mass {img.mean()/pix**2:.2f} Da/A^2  ({time.time()-t0:.0f} s)", flush=True)
if "--replot" not in sys.argv or not lam_file.exists():
    np.save(lam_file, np.array(imgs, np.float32))

fig, axs = plt.subplots(2, 3, figsize=(15, 10.4))
for ax, im, t in zip(axs.ravel(), imgs, thick):
    lo, hi = np.percentile(im, [0.5, 99.7])
    f = max(1, int(np.ceil(im.shape[0] / 520)))      # bin to about the panel size, then let matplotlib antialias
    imb = im[:im.shape[0] // f * f, :im.shape[1] // f * f].reshape(im.shape[0] // f, f, im.shape[1] // f, f).mean((1, 3))
    lo, hi = np.percentile(imb, [0.5, 99.7])
    ax.imshow(imb.T, cmap="gray_r", vmin=lo, vmax=hi, origin="lower", extent=[0, sc.Lx / 10, 0, sc.Ly / 10], interpolation="antialiased")
    ax.set_title(f"{t/10:.0f} nm lamella", fontsize=14)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)")
fig.suptitle(f"{name}: projected mass along the beam, {'solutes + water' if water else 'solutes only (no water yet)'}, 2 A pixels", fontsize=15)
fig.tight_layout()
fig.savefig(figs / f"{name}_lamellae{tag}.png", dpi=110)

# side views: 30 nm sections in y; long (beam) axis vertical, beam enters at the top
ref = [i for i, r in enumerate(sc.inst_role) if r == "reference"]
sec = 300.0
cuts = [("mid-plane vesicle", sc.ves[0][1]), ("reference ribosome", sc.inst_t[ref[0], 1] if ref else 0.5 * sc.Ly)]
side_file = figs / f"{name}_side_xz{tag}.npy"
if "--replot" in sys.argv and side_file.exists():
    sides = np.load(side_file)
else:
    sides = np.zeros((len(cuts), int(round(sc.Lx / 4.0)), int(np.ceil(sc.Lz / 4.0))), np.float32)
    z = 0.0
    while z < sc.Lz:               # one pass through the volume for both sections
        z1 = min(z + 127.0, sc.Lz)
        pos, Z = sc.atoms(z, z1, water=water, lamella=(0.0, sc.Lz))
        w = MASS[Z]
        for k, (_, yc) in enumerate(cuts):
            dy = (pos[:, 1] - yc + 0.5 * sc.Ly) % sc.Ly - 0.5 * sc.Ly
            m = np.abs(dy) < sec / 2
            img = np.zeros(sides.shape[1:])
            _accum2d(img, pos[m, 0], pos[m, 2], w[m], sides.shape[1] / sc.Lx, 0.25, 0.0, 0.0, True, False)
            sides[k] += img
        z = z1
    np.save(side_file, sides)
w_in = 4.6
fig, axs = plt.subplots(1, len(cuts), figsize=(len(cuts) * (w_in + 0.9) + 0.6, w_in * sc.Lz / sc.Lx + 1.6), sharey=True)
for ax, side, (label, yc) in zip(axs, sides, cuts):
    lo, hi = np.percentile(side, [0.5, 99.8])
    ax.imshow(side.T, cmap="gray_r", vmin=lo, vmax=hi, origin="upper", extent=[0, sc.Lx / 10, sc.Lz / 10, 0], interpolation="antialiased", aspect="equal")
    for t in thick[:-1]:
        for s in (-1, 1):
            ax.axhline((zc + s * t / 2) / 10, color="tab:red", lw=0.7, alpha=0.7)
        if ax is axs[-1]:
            ax.text(sc.Lx / 10 + 1.5, (zc - t / 2) / 10, f"{t/10:.0f} nm", color="tab:red", fontsize=9, va="center")
    ax.set_xlabel("x (nm)")
    ax.set_title(f"section through the {label}\n(y = {yc/10:.0f} nm, {sec/10:.0f} nm thick)", fontsize=10)
axs[0].set_ylabel("z (nm), beam direction: electrons travel downward")
fig.suptitle(f"{name} side views, {'solutes + water' if water else 'solutes only'}; nucleus at low x, cytoplasm at high x; red = lamella faces", fontsize=10)
fig.tight_layout(rect=[0, 0, 1, 0.975])
fig.savefig(figs / f"{name}_side_xz{tag}.png", dpi=110)
print("done", time.time() - t0)
