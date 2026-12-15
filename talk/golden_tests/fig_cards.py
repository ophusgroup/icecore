"""Nine small pictures for the cards of the golden tests slide, all from our own tests and runs.

    PYTHONPATH=~/repos/icecore/forward:~/repos/abTEM:~/repos/abTEM/.venv/lib/python3.12/site-packages \
        ~/repos/tempest/.venv/bin/python fig_cards.py [--out DIR]

potential   Fourier transform of one O atom on the grid against the Kirkland factor
flux        exit and absorbed electrons against thickness, benchmark cell (aperture_effect.json, no aperture)
thin        image of weak cosine phase gratings against 2 eps sin(chi)
codes       phase of the exit wave of 20 A of water and protein, our code, abTEM, and the difference
slices      largest error over the shot noise of one tilt against slice thickness (convergence_summary.json)
pixels      the same against pixel size
zeroloss    exp(-t / L): L = 322 nm measured (Rice 2018), 344 nm calculated, ice, 14 mrad, 20 eV slit
mip         measured mean inner potentials
protein     simulated average of a 20S proteasome (tile of the pass line slide); the measured one is missing
"""
import argparse
import contextlib
import io
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import golden_values as gv
from icefwd import physics as ph
from icefwd.optics import Optics
from icefwd.potential import Grid, SliceBuilder

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
RUN = Path.home() / "data/icecore/forward/runs/cell1000mip_rowc/aperture_effect.json"
BLUE, INK, GREY, ORANGE, GREEN = "#2279DE", "#1A1A1A", "#8A8F98", "#F2702D", "#00805F"
W, H = 1.85, 1.34
plt.rcParams.update({"font.family": "Arial", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.8, "axes.edgecolor": GREY, "axes.labelsize": 10.5, "axes.labelpad": 2,
                     "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "xtick.color": "#444444", "ytick.color": "#444444",
                     "savefig.dpi": 400, "savefig.transparent": True})


def clean(a):
    a.set_xticks(a.get_xticks(), [f"{v:g}" for v in a.get_xticks()])


def axes(left=0.20, bottom=0.335, right=0.925, top=0.97):
    f = plt.figure(figsize=(W, H))
    return f, f.add_axes([left, bottom, right - left, top - bottom])


def potential(out):
    L, n, Z = 24.0, 192, 8
    g = Grid(n, L, device="cpu")
    sb = SliceBuilder(g, gv.E, species=(Z,), bandlimit_absorption=False)
    v = sb.real(sb.spectra(np.array([[L / 2, L / 2]]), np.array([Z], np.uint8))["V"]).numpy().astype(float)
    Vq = np.abs(np.fft.fft2(v)[0, :n // 2]) * g.dx ** 2
    q = np.arange(n // 2) / L
    qq = np.linspace(0, 1.3, 200)
    f, a = axes(left=0.14)
    a.plot(qq, ph.projected_potential_ft(Z, qq), color=GREY, lw=2)
    m = q <= 1.28
    a.plot(q[m][::3], Vq[m][::3], "o", color=BLUE, ms=4)
    a.set(xlim=(0, 1.3), ylim=(0, None), yticks=[], xticks=[0, 0.5, 1], xlabel="frequency (1/Å)", ylabel="f (q)")
    a.text(0.50, 0.82, "table", color="#666666", transform=a.transAxes)
    a.text(0.50, 0.60, "simulated", color=BLUE, transform=a.transAxes)
    clean(a)
    f.savefig(out / "potential.png")
    print("potential, worst dot", np.max(np.abs(Vq[m] / ph.projected_potential_ft(Z, q[m]) - 1)))


def flux(out):
    r = [x for x in json.loads(RUN.read_text())["results"] if x["focal_spread_A"] == 0]
    for x in r:
        print(x["aperture"], [round(k["kept"], 3) for k in x["rows"]])
    row = [x for x in r if x["aperture"].lower().startswith("none") or x["aperture_mrad"] is None or x["aperture_mrad"] > 20][0]
    t, k = np.array([0, 25, 50, 100, 200, 400, 800.]), np.array([1] + [x["kept"] for x in row["rows"]])
    tt = np.linspace(0, 800, 200)
    kk = np.exp(np.interp(tt, t, np.log(k)))
    f, a = axes(left=0.14)
    a.fill_between(tt, 0, kk, color=BLUE, alpha=0.75, lw=0)
    a.fill_between(tt, kk, 1, color="#C9CDD3", lw=0)
    a.axhline(1, color=INK, lw=1.6)
    a.set(xlim=(0, 800), ylim=(0, 1.04), yticks=[0, 1], xticks=[0, 400, 800], xlabel="thickness (nm)")
    a.text(55, 0.13, "exit", color="white", weight="bold")
    a.text(330, 0.62, "absorbed", color="#333333", weight="bold")
    f.savefig(out / "flux.png")


def thin(out):
    L, n, eps = 400.0, 1024, 1e-4
    x = np.arange(n) * L / n
    q1 = np.fft.fftfreq(n, L / n)
    opt = Optics()
    H_ = opt.transfer(np.abs(q1)[:, None], q1[1] - q1[0])[:, 0]
    qs, amp = np.arange(1, 37) / L, []
    for q0 in qs:
        psi = np.exp(1j * eps * np.cos(2 * np.pi * q0 * x))
        I = np.abs(np.fft.ifft(np.fft.fft(psi) * H_)) ** 2
        amp.append(2 * np.mean((I - 1) * np.cos(2 * np.pi * q0 * x)) / (2 * eps))
    qq = np.linspace(0, 0.0915, 900)
    ref = np.array([math.sin(opt.chi(np.array(q))) for q in qs])
    print("thin, worst dot", np.max(np.abs(np.array(amp) - ref)))
    f, a = axes(left=0.14)
    a.plot(qq, np.sin(opt.chi(qq)), color=GREY, lw=1.8)
    a.plot(qs, amp, "o", color=BLUE, ms=3.2)
    a.set(xlim=(0, 0.0915), ylim=(-1.15, 1.15), yticks=[], xticks=[0, 0.04, 0.08], xlabel="frequency (1/Å)", ylabel="contrast")
    clean(a)
    f.savefig(out / "thin.png")


def codes(out):
    import abtem
    import tests.test_golden as tg
    from ase import Atoms
    from icefwd.ladder import LadderConfig, run_lamellae
    from icefwd.standin import ArrayScene
    abtem.config.set({"precision": "float64", "device": "cpu"})
    L, Hz, n, dz = 24.0, 20.0, 480, 2.5
    pos, Z = tg._mixed_box(L, Hz, seed=1)
    with contextlib.redirect_stderr(io.StringIO()):
        pot = abtem.Potential(Atoms(numbers=Z, positions=pos, cell=[L, L, Hz], pbc=True), gpts=n, parametrization="kirkland",
                              projection="infinite", slice_thickness=[dz] * 8)
        ref = np.asarray(abtem.PlaneWave(energy=gv.E).multislice(pot).compute().array)
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(Hz,), slice_A=dz, z_mid=Hz / 2, bandlimit_absorption=False,
                       inelastic=None, species=tuple(np.unique(Z)), slab_A=dz, device="cpu")
    mine = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)["exit_waves"]["ms"][0].numpy().astype(complex)
    q = np.hypot(*np.meshgrid(np.fft.fftfreq(n, L / n), np.fft.fftfreq(n, L / n)))
    lp = [np.angle(np.fft.ifft2(np.fft.fft2(w) * (q < 0.5))) for w in (mine, ref)]
    d = (lp[0] - lp[0].mean()) - (lp[1] - lp[1].mean())
    print("codes, rms difference / rms phase", d.std() / lp[0].std())
    v = 2.5 * lp[0].std()
    f = plt.figure(figsize=(W, H))
    s = 0.31
    for i, (im, t) in enumerate(((lp[0] - lp[0].mean(), "code 1"), (lp[1] - lp[1].mean(), "code 2"), (d, "difference"))):
        a = f.add_axes([0.01 + i * 0.337, 0.22, s, s * W / H])
        a.imshow(im.T, cmap="gray", vmin=-v, vmax=v, interpolation="bilinear")
        a.set(xticks=[], yticks=[])
        for sp in a.spines.values():
            sp.set(visible=True, color=GREY, lw=0.8)
        a.set_title(t, fontsize=9.5, pad=3)
    f.savefig(out / "codes.png")


def converge(out):
    c = json.loads((TALK / "physics_ladder/convergence_summary.json").read_text())
    for key, name, use, lab, ticks in (("slice", "slices", 2.5, "slice thickness (Å)", [1.25, 10, 80]),
                                       ("pixel", "pixels", 0.25, "pixel size (Å)", [0.1, 0.25, 1])):
        x = np.array(sorted(float(k) for k in c[key]))
        x = x[x >= (1.2 if key == "slice" else 0.1)]
        k = {float(s): v for s, v in c[key].items()}
        y = np.array([max(max(k[v][b]) for b in ("20A", "7A", "3A")) for v in x])
        f, a = axes(left=0.335)
        a.axhline(0.1, color=INK, lw=1, ls=(0, (3, 2)))
        a.plot(x, y, "-", color=GREY, lw=1.6)
        a.plot(x, y, "o", color=GREY, ms=3.5)
        i = list(x).index(use)
        a.plot(x[i], y[i], "o", color=BLUE, ms=7)
        print(name, "error at", use, y[i])
        a.set(xscale="log", yscale="log", ylim=(1e-6, 1.5), xticks=ticks, yticks=[1e-5, 1e-3, 1e-1], xlabel=lab)
        a.set_xticks([], minor=True)
        a.set_yticks([], minor=True)
        a.set_xticklabels([f"{t:g}" for t in ticks])
        a.set_yticklabels(["0.001%", "0.1%", "10%"])
        a.text(x[0], 0.17, "pass line", fontsize=9.5, color=INK)
        a.text(x[i] * 1.25, y[i] * 0.10, f"{use:g} Å", color=BLUE, weight="bold")
        f.savefig(out / f"{name}.png")


def zeroloss(out):
    t = np.linspace(0, 600, 200)
    f, a = axes(left=0.14)
    a.plot(t, np.exp(-t / 322), color=BLUE, lw=2.2)
    a.plot(t, np.exp(-t / 344), color=INK, lw=1.4, ls=(0, (3, 1.6)))
    a.set(xlim=(0, 600), ylim=(0, 1.02), yticks=[0, 1], xticks=[0, 300, 600], xlabel="thickness (nm)")
    a.text(225, 0.82, "measured", color=BLUE)
    a.text(225, 0.64, "calculated", color=INK)
    f.savefig(out / "zeroloss.png")


def mip(out):
    f, a = axes(left=0.37)
    for y, (v, e, lab) in enumerate(((None, None, "protein"), (3.5, 1.2, "ice"), (4.48, 0.19, "liquid\nwater"))):
        if v:
            a.errorbar(v, y, xerr=e, fmt="o", color=BLUE, ms=5, capsize=3, lw=1.8)
        else:
            a.text(3.6, y, "none found", color=ORANGE, ha="center", va="center", fontsize=9.5)
    a.set(xlim=(2, 5.2), ylim=(-0.55, 2.5), xticks=[2, 3, 4, 5], yticks=[0, 1, 2], xlabel="volts")
    a.set_yticklabels(["protein", "ice", "water"])
    a.tick_params(axis="y", length=0)
    f.savefig(out / "mip.png")


def protein(out, tile):
    im = plt.imread(tile)
    f = plt.figure(figsize=(W, H))
    s = 0.46
    for i, t in enumerate(("simulated", "measured")):
        a = f.add_axes([0.02 + i * 0.5, 0.12, s, s * W / H])
        a.set(xticks=[], yticks=[])
        if i == 0:
            a.imshow(im, cmap="gray")
        for sp in a.spines.values():
            sp.set(visible=True, color=GREY if i == 0 else ORANGE, lw=0.8 if i == 0 else 1.4, ls="-" if i == 0 else (0, (3, 2)))
        if i:
            a.text(0.5, 0.5, "needed", color=ORANGE, ha="center", va="center", transform=a.transAxes)
        a.set_title(t, fontsize=10, pad=3)
    f.savefig(out / "protein.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=TALK / "golden_tests/cards")
    ap.add_argument("--tile", type=Path, required=True, help="image of the averaged 20S proteasome")
    z = ap.parse_args()
    z.out.mkdir(parents=True, exist_ok=True)
    potential(z.out); flux(z.out); thin(z.out); converge(z.out); zeroloss(z.out); mip(z.out); protein(z.out, z.tile)
    codes(z.out)
