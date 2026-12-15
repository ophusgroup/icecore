"""Image tiles for the two pass line slides (pass_line.py).

    ~/data/icecore/env/scene/bin/python fig_pass_line.py

tiles_eps_*.png     one 200 nm tilt of the benchmark cell (absorptive multislice, run cell1000mip_rowc, ribosome at
                    the center) with its shot noise, and the same image with an error of 10, 30 and 100% of that shot
                    noise added as white noise.
tiles_avg_*.png     20S proteasome (protein piece, all atoms with H, exit wave) as an average of N copies: image with
                    the shot noise of N tilts of 3 e/A^2 behind 100 nm of ice, and that image minus the noise-free
                    image of the approximate model (one bead per residue).
All images: 300 kV, 3 um underfocus at the mid-plane, 10 mrad aperture. The proteasome images have the CTF phases
flipped so the protein is white, and are low-passed at 6 A; the cell tiles are low-passed at 10 A.
Prints the numbers used on the slides.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
from icefwd.optics import Optics, propagator  # noqa: E402

DATA = Path.home() / "data/icecore"
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/pass_line"
OUT.mkdir(exist_ok=True)
DOSE, L_NM = 3.0, 280.0
EPS = (0.0, 0.1, 0.3, 1.0)
NS = (1, 100, 10000)
OPT = Optics()
num = {}


def tile(a, v, name, px=700):
    im = np.clip(0.5 + 0.5 * a / v, 0, 1)
    Image.fromarray((255 * im).astype(np.uint8)).resize((px, px), Image.LANCZOS).save(OUT / name)


def freq(n, dx):
    q1 = np.fft.fftfreq(n, dx)
    return np.hypot(q1[:, None], q1[None])


# ------------------------------------------------------------------ what an error of 10, 30, 100% looks like
root = DATA / "forward/runs/cell1000mip_rowc"
A = np.load(root / "analysis.npz")
img = np.load(root / "images/r5_t2000.npy").astype(np.float64)
n = img.shape[0]
dx = 1000.0 / n
shot = json.loads((root / "grid.json").read_text())["shot_psd"][3]            # A^2, 200 nm, one 3 e/A^2 tilt
img = np.roll(img, [int(round(n / 2 - A["target"][i] / dx)) for i in (0, 1)], axis=(0, 1))
rng = np.random.default_rng(7)
s0 = rng.normal(0, math.sqrt(shot) / dx, img.shape)
s1 = rng.normal(0, math.sqrt(shot) / dx, img.shape)
lp = np.exp(-math.log(2) * (freq(n, dx) * 10.0) ** 2)
W = int(round(500 / dx))
c = slice(n // 2 - W // 2, n // 2 + W // 2)
ims = [np.fft.ifft2(np.fft.fft2(img + s0 + math.sqrt(e) * s1) * lp).real[c, c].T[::-1] for e in EPS]
v = 3 * ims[0].std()
for e, a in zip(EPS, ims):
    tile(a - a.mean(), v, f"tiles_eps_{round(100 * e)}.png")
clean = np.fft.ifft2(np.fft.fft2(img) * lp).real[c, c].T[::-1]
tile(clean - clean.mean(), v, "tiles_eps_clean.png")
num["eps"] = {f"{e:g}": dict(less_dose_pct=100 * e / (1 + e), thicker_nm=L_NM * math.log(1 + e)) for e in EPS}

# ------------------------------------------------------------------ one copy against an average of N
d = np.load(DATA / "talk/protein/box_proteasome_20S_n1024_L256.npz")
err = np.load(DATA / "talk/protein/box_proteasome_20S_n1024_L256_errors.npz")
info = json.loads(str(d["info"]))
n, dx, box = info["n"], info["dx"], info["box"]
q = freq(n, dx)
H = OPT.transfer(q, 1 / box) * propagator(q, -info["z1"], 300e3)


def contrast(w):
    psi = np.fft.ifft2(np.fft.fft2(w) * H)
    i = np.abs(psi) ** 2
    return i / i.mean() - 1


exact, approx = contrast(d["all"]), contrast(d["beads"])
pn = 1 / (DOSE * float(err["zlp"]))                                           # A^2, 100 nm, one tilt
flip = np.sign(np.sin(OPT.chi(q)))
lp = 1 / (1 + np.exp((q - 1 / 6.0) / 0.006))
show = lambda a: np.fft.ifft2(np.fft.fft2(a) * flip * lp).real                # noqa: E731
m = int(round(216 / dx))
c = slice(n // 2 - m // 2, n // 2 + m // 2)
sig = show(exact)[c, c]
rng = np.random.default_rng(11)
for N in NS:
    noise = rng.normal(0, math.sqrt(pn / N) / dx, exact.shape)
    a = show(exact + noise)[c, c]
    r = show(exact + noise - approx)[c, c]
    tile(a - np.median(a), 3 * a.std() if N == 1 else 2.6 * sig.std(), f"tiles_avg_{N}.png")
    tile(r - r.mean(), 3 * r.std(), f"tiles_res_{N}.png")
num["beads_error_over_shot"] = {b: float(err[f"band{b}_beads"]) for b in ("20A", "7A", "3A")}
num["shot_100nm_A2"] = pn
(Path(__file__).parent / "pass_line.json").write_text(json.dumps(num, indent=1))
print(json.dumps(num, indent=1))

# ------------------------------------------------------------------ shot noise against thickness
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "Arial", "font.size": 16, "mathtext.fontset": "stix"})
fig, ax = plt.subplots(figsize=(4.3, 4.45))
t = np.linspace(0, 820, 300)
ax.plot(t, np.exp(t / L_NM), color="#8C1515", lw=2.6, zorder=2)
tb = np.array([25, 50, 100, 200, 400, 800])
nb = DOSE * np.array(json.loads((root / "grid.json").read_text())["shot_psd"])     # measured, benchmark lamellae
ax.plot(tb, nb, "o", color="k", ms=8, zorder=3)
ax.axhline(1, color="#999999", lw=1.2, ls="--", zorder=1)
ax.text(815, 1.35, "no sample", ha="right", va="bottom", color="#777777", fontsize=14)
ax.text(30, 13.6, "exp($t$ / $L$)\n$L$ = 280 nm", color="#8C1515", fontsize=17, va="center", linespacing=1.3)
ax.annotate(f"{nb[3]:.1f}×", (200, nb[3]), (-6, 11), textcoords="offset points",
            ha="center", fontsize=16, fontweight="bold")
ax.annotate(f"{nb[5]:.1f}×", (800, nb[5]), (-12, 0), textcoords="offset points",
            ha="right", va="center", fontsize=16, fontweight="bold")
ax.set(xlim=(0, 830), ylim=(0, 19.5), xticks=(0, 200, 400, 600, 800), yticks=(0, 5, 10, 15))
ax.set_xlabel("Lamella thickness $t$ (nm)")
ax.set_ylabel("Shot noise power, no sample = 1")
ax.set_title("Shot noise grows with thickness", fontsize=17, fontweight="bold", pad=10)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "shot_noise.png", dpi=250)
