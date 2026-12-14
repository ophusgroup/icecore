"""Overview figure for a slide (2:1), beam direction left to right:

    python slide_figure.py NAME [--replot]

Top: atomic model coloured by component (a 30 nm section, water not drawn), with labels above it.
Middle: projected mass of the same section in grey.  Bottom: the slab cut into 21 slices, each projected along
the beam and viewed at an angle; the middle slice is centred on the mid-plane.
Every panel is drawn at one image pixel per figure pixel, so nothing is resampled.
Writes figs/<NAME>_slide.png.
"""
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numba as nb
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from scipy.ndimage import gaussian_filter

from cellscene import MASS, Scene

name = sys.argv[1]
sc = Scene.load(name)
figs = Path(__file__).parent / "figs"
W, H = 3200, 1600                       # figure pixels (16 x 8 inches at 200 dpi)
X0 = 95                                 # left edge of the strips
SW = 2900                               # strip width in pixels = Lz
s = SW / sc.Lz                          # pixels per Angstrom
SH = int(round(sc.Lx * s))              # strip height = Lx
n_sl = 21                               # slices; odd, so that one slice is centred on the mid-plane
sec = 300.0                             # section thickness (A) for the strips
yc = sc.ves[0][1]
XS = 30.0                               # shift along x (A) so the periodic boundary does not cut the nucleus
S2 = 1.18                               # the slices are drawn a little larger than the strips
SH2 = int(round(SH * S2))               # slice height (x) in pixels
PW = int(SW / n_sl) - 6                 # slice width (foreshortened y): the slices almost touch
SHEAR = int(0.22 * SH2)                 # vertical shear of a slice in pixels

CATS = [("membranes", "#E08A00"), ("chromatin", "#C42E1E"), ("ribosomes", "#1F5FBF"), ("microtubule", "#11915F"),
        ("actin", "#7B2D8E"), ("proteasomes", "#00A6B8"), ("soluble proteins", "#8A8A8A")]


@nb.njit(cache=True)
def splat(img, col, row, w):
    """Bilinear deposit of weights w at (col, row) into img[row, col]; points outside are dropped."""
    nr, nc = img.shape
    for i in range(col.shape[0]):
        c0 = int(np.floor(col[i]))
        r0 = int(np.floor(row[i]))
        fc = col[i] - c0
        fr = row[i] - r0
        for dr in range(2):
            rr = r0 + dr
            if rr < 0 or rr >= nr:
                continue
            wr = fr if dr else 1.0 - fr
            for dc in range(2):
                cc = c0 + dc
                if cc < 0 or cc >= nc:
                    continue
                img[rr, cc] += w[i] * wr * (fc if dc else 1.0 - fc)


cache = figs / f"{name}_slide_{n_sl}.npz"
if "--replot" in sys.argv and cache.exists():
    d = np.load(cache)
    strips, slices = d["strips"], d["slices"]
else:
    t0 = time.time()
    n_inst = len(sc.inst_t)
    cat = np.full(n_inst + 1, 6, np.int8)
    for i in range(n_inst):
        tn = sc.types[sc.inst_type[i]]
        if "ribosome" in tn:
            cat[i] = 2
        elif "nucleosome" in tn:
            cat[i] = 1
        elif sc.inst_role[i] == "microtubule":
            cat[i] = 3
        elif tn.startswith("actin_filament"):
            cat[i] = 4
        elif "proteasome" in tn:
            cat[i] = 5
    cat[n_inst] = 0                                         # lipids
    strips = np.zeros((len(CATS), SH, SW))
    slices = np.zeros((n_sl, SH2 + SHEAR, PW))
    dz = sc.Lz / n_sl
    for k in range(n_sl):
        pos, Z, ids = sc.solute_atoms(k * dz, (k + 1) * dz, with_ids=True)
        w = MASS[Z]
        c = cat[np.minimum(ids, n_inst)]
        x, y, z = (pos[:, a].astype(np.float64) for a in range(3))
        x = (x + XS) % sc.Lx
        m = np.abs((y - yc + 0.5 * sc.Ly) % sc.Ly - 0.5 * sc.Ly) < sec / 2
        for j in range(len(CATS)):
            mj = m & (c == j)
            splat(strips[j], z[mj] * s - 0.5, (SH - 0.5) - x[mj] * s, w[mj])
        splat(slices[k], y / sc.Ly * (PW - 1), (SH2 + SHEAR - 1) - (x * s * S2 + SHEAR * y / sc.Ly), w)
        print(f"slice {k + 1}/{n_sl}  {len(Z)} solute atoms  {time.time() - t0:.0f} s", flush=True)
    np.savez_compressed(cache, strips=strips.astype(np.float32), slices=slices.astype(np.float32))

# ---------------------------------------------------------------- images
strips = np.array([gaussian_filter(a, 0.8) for a in strips.astype(np.float64)])
slices = np.array([gaussian_filter(a, 0.7) for a in slices.astype(np.float64)])
rgbc = np.array([matplotlib.colors.to_rgb(c) for _, c in CATS])
absorb = np.zeros((SH, SW, 3))
for j in range(len(CATS)):
    ref = np.percentile(strips[j][strips[j] > 0], 97) if (strips[j] > 0).any() else 1.0
    absorb += (strips[j] / ref)[:, :, None] * (1.0 - rgbc[j])[None, None, :] * (1.6 if j else 2.2)
colour = np.exp(-absorb)
tot = strips.sum(0)
lo, hi = np.percentile(tot, [1.0, 99.7])
grey = 1.0 - np.clip((tot - lo) / (hi - lo), 0, 1) ** 0.9
grey = np.repeat(grey[:, :, None], 3, 2)

# slices: parallelogram mask, common grey scale
cc, rr = np.meshgrid(np.arange(PW), np.arange(SH2 + SHEAR))
top = (SHEAR - SHEAR * cc / (PW - 1))                      # row of the top edge in each column
mask = (rr >= top) & (rr <= top + SH2 - 1)
vals = slices[:, mask]
lo, hi = np.percentile(vals, [1.0, 99.6])
sl_rgb = []
for k in range(n_sl):
    g = 1.0 - np.clip((slices[k] - lo) / (hi - lo), 0, 1) ** 0.9
    im = np.ones((SH2 + SHEAR, PW, 4))
    im[:, :, :3] = g[:, :, None]
    im[:, :, 3] = mask
    sl_rgb.append(im)

# ---------------------------------------------------------------- layout (pixels from the top)
Y_LEG, Y_CALL = 52, 150
Y1 = 222                    # top of the coloured strip
Y2 = Y1 + SH + 40           # top of the grey strip
Y3 = Y2 + SH + 66           # top of the slices
fig = plt.figure(figsize=(W / 200, H / 200), dpi=200)
fig.patch.set_facecolor("white")


def fx(px):
    return px / W


def fy(py):
    return 1.0 - py / H


def line(x0, y0, x1, y1, **kw):
    kw.setdefault("color", "0.25")
    kw.setdefault("lw", 0.8)
    fig.add_artist(Line2D([fx(x0), fx(x1)], [fy(y0), fy(y1)], transform=fig.transFigure, **kw))


fig.figimage(colour, X0, H - Y1 - SH, origin="upper", zorder=1)
fig.figimage(grey, X0, H - Y2 - SH, origin="upper", zorder=1, vmin=0, vmax=1)
for y in (Y1, Y2):
    fig.add_artist(Polygon([[fx(X0), fy(y)], [fx(X0 + SW), fy(y)], [fx(X0 + SW), fy(y + SH)], [fx(X0), fy(y + SH)]],
                           closed=True, fill=False, ec="0.2", lw=0.8, transform=fig.transFigure, zorder=3))

# legend: coloured names in one row above the model
xs = X0 + 20 + np.cumsum([0] + [70 + 21 * len(nm) + 70 for nm, _ in CATS[:-1]]) * (SW - 60 - 21 * len(CATS[-1][0]) - 70) / sum(70 + 21 * len(nm) + 70 for nm, _ in CATS[:-1])
for (nm, col), x in zip(CATS, xs):
    fig.add_artist(Polygon([[fx(x), fy(Y_LEG + 14)], [fx(x + 34), fy(Y_LEG + 14)], [fx(x + 34), fy(Y_LEG - 20)], [fx(x), fy(Y_LEG - 20)]],
                           closed=True, fc=col, ec="none", transform=fig.transFigure))
    fig.text(fx(x + 48), fy(Y_LEG), nm, color=col, fontsize=15, va="center", ha="left", weight="bold")

# callouts: text above the strip, leader down to its top edge
calls = [("vesicle", sc.ves[0][2])]
mt = sc.instances_of("tubulin_dimer", "microtubule")
if len(mt):
    mm = np.abs((sc.inst_t[mt, 1] - yc + 0.5 * sc.Ly) % sc.Ly - 0.5 * sc.Ly) < sec / 2
    if mm.any():
        calls.append(("microtubule", float(sc.inst_t[mt][mm][:, 2].mean())))
rb = [i for i in range(len(sc.inst_t)) if sc.types[sc.inst_type[i]] == "ribosome_80S"
      and abs((sc.inst_t[i, 1] - yc + 0.5 * sc.Ly) % sc.Ly - 0.5 * sc.Ly) < 90
      and 620 < sc.inst_t[i, 2] * s < SW - 420]            # clear of the beam arrow and the scale bar
for target in (0.29 * sc.Lz, 0.80 * sc.Lz):
    if rb:
        i = min(rb, key=lambda j: abs(sc.inst_t[j, 2] - target))
        calls.append(("ribosome", float(sc.inst_t[i, 2])))
        rb = [j for j in rb if abs(sc.inst_t[j, 2] - sc.inst_t[i, 2]) > 1500]
calls.append(("nuclear envelope", 0.66 * sc.Lz))
for nm, z in sorted(calls, key=lambda c: c[1]):
    x = X0 + z * s
    fig.text(fx(x), fy(Y_CALL), nm, fontsize=14, ha="center", va="bottom", color="0.1")
    line(x, Y_CALL + 6, x, Y1 - 4)

# beam arrow, row labels, compartments, scale bar
fig.text(fx(X0), fy(Y_CALL - 4), "electron beam", fontsize=14, ha="left", va="bottom", color="0.1", style="italic")
fig.add_artist(matplotlib.patches.FancyArrowPatch((fx(X0), fy(Y_CALL + 26)), (fx(X0 + 300), fy(Y_CALL + 26)), transform=fig.transFigure,
                                                  arrowstyle="-|>", mutation_scale=18, color="0.1", lw=1.4))
fig.text(fx(X0 - 22), fy(Y1 + SH / 2), "atomic model", fontsize=14, rotation=90, ha="right", va="center")
fig.text(fx(X0 - 22), fy(Y2 + SH / 2), "projected mass", fontsize=14, rotation=90, ha="right", va="center")
fig.text(fx(X0 - 22), fy(Y3 + (SH2 + SHEAR) / 2), "slices", fontsize=14, rotation=90, ha="right", va="center")
lo_off, hi_off = sc.ne_offsets
xe = float(sc.ne_X(yc, sc.Lz))
for nm, xa in (("nucleus", 0.5 * max(xe + lo_off, 60.0)), ("cytoplasm", 0.5 * (xe + hi_off + sc.Lx))):
    fig.text(fx(X0 + SW + 12), fy(Y1 + SH - (xa + XS) * s), nm, fontsize=12, ha="left", va="center", color="0.25")
bar = 1000.0 * s
line(X0 + SW - bar, Y1 - 16, X0 + SW, Y1 - 16, lw=3, color="0.1")
fig.text(fx(X0 + SW - bar / 2), fy(Y1 - 26), "100 nm", fontsize=13, ha="center", va="bottom")

# slices under their z range
pitch = SW / n_sl
for k in range(n_sl):
    xl = int(round(X0 + (k + 0.5) * pitch - PW / 2))
    fig.figimage(sl_rgb[k], xl, H - Y3 - (SH2 + SHEAR), origin="upper", zorder=2)
    fig.add_artist(Polygon([[fx(xl), fy(Y3 + SHEAR)], [fx(xl + PW), fy(Y3)], [fx(xl + PW), fy(Y3 + SH2)], [fx(xl), fy(Y3 + SHEAR + SH2)]],
                           closed=True, fill=False, ec="0.2", lw=0.8, transform=fig.transFigure, zorder=3))
    fig.text(fx(X0 + (k + 0.5) * pitch), fy(Y2 + SH + 22), str(k + 1), fontsize=14, ha="center", va="top", color="0.1")
    if k:
        line(X0 + k * pitch, Y2, X0 + k * pitch, Y2 + SH + 12, lw=0.5, color="0.45", ls=(0, (4, 4)))
fig.savefig(figs / f"{name}_slide.png", dpi=200)
print("wrote", figs / f"{name}_slide.png")
