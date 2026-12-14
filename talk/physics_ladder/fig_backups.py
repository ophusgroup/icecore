"""Failure-mode figures for the backup slides on the individual forward models.

    ~/data/icecore/env/scene/bin/python fig_backups.py [TAG]

backup_weak_phase.png   rms projected phase inside the 10 mrad aperture vs thickness (from the
                        projected potentials in runs/TAG/seed*/lamella.npz), and the band error of
                        the weak phase image against the strong phase image (images r1, r2), in
                        units of the counting noise of one 3 e/Å² tilt (analysis.npz).
backup_strong_phase.png CTF envelope sinc(lambda q^2 t / 2) of scatterers spread evenly through a
                        lamella of thickness t, which a single projection plane leaves out.
backup_multislice.png   fraction of electrons scattered elastically once and more than once
                        (Poisson statistics, elastic_mfp_ice.json, scene water with interference).
backup_inelastic.png    mean intensity inside the aperture without and with the zero-loss
                        attenuation (rungs 4 and 5, analysis.npz), and the estimated error of
                        our model against a 20 eV slit (inelastic_leak.py, run it first).
"""
import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
from icefwd.optics import Optics  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
root = S.RUNS / TAG
A = np.load(root / "analysis.npz")
summ = json.loads(next(root.glob("seed*/summary.json")).read_text())
lam_npz = np.load(next(root.glob("seed*/lamella.npz")))
n, dx, sigma = summ["n"], summ["dx"], summ["sigma"]
L = n * dx
TH = [int(t) for t in summ["thicknesses"]]
t_nm = np.array(TH) / 10
opt = Optics()
S.apply(14)
out = {}

# ------------------------------------------------------------------ weak phase
qx = np.fft.fftfreq(n, d=dx)
qy = np.fft.rfftfreq(n, d=dx)
qq = np.hypot(qx[:, None], qy[None, :])
ap = (qq < opt.q_aperture) & (qq > 0)
w = np.ones_like(qq)
w[:, 1:-1] = 2.0                                   # rfft: interior columns stand for two coefficients
rms_phase = []
for k in range(len(TH)):
    V = lam_npz[f"V_{k}"]
    p2 = (np.abs(sigma * V) ** 2 * w)[ap].sum() / n ** 4     # mean square of sigma*V_p(r), aperture band
    rms_phase.append(math.sqrt(p2))
area = dx * dx


def band_ratio(img_a, img_b, band, k):
    d = np.abs(np.fft.fft2(img_a - img_b))   # the saved images are contrast images, I/<I> - 1
    d = d ** 2 * area ** 2 / L ** 2
    q2 = np.hypot(qx[:, None], qx[None, :])
    lo, hi = {"20A": (1 / 25, 1 / 16), "4A": (1 / 5, 1 / 3.2)}[band]
    m = (q2 >= lo) & (q2 < hi)
    return float(d[m].mean() / A[f"band_{band}_shot"][k])


nl = {b: [band_ratio(np.load(root / "images" / f"r1_t{t}.npy"), np.load(root / "images" / f"r2_t{t}.npy"), b, k)
          for k, t in enumerate(TH)] for b in ("20A", "4A")}
out["weak_phase"] = {"rms_phase_rad": rms_phase, "r1_vs_r2_over_shot": nl}
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.3))
ax = axs[0]
ax.plot(t_nm, rms_phase, "-o", color=S.RUNG_COLOR[1])
ax.axhline(1.0, color=S.INK2, lw=1.2, ls=":")
S.thickness_axis(ax)
ax.set_yscale("log")
ax.minorticks_off()
ax.set_yticks([0.1, 0.3, 1, 3])
ax.set_yticklabels(["0.1", "0.3", "1", "3"])
ax.set_ylabel("rms phase (rad)")
ax.set_xlabel("Lamella thickness (nm)")
ax = axs[1]
ax.axhline(1.0, color=S.INK, lw=1.4, ls="--")
for b, ls in (("20A", "-"), ("4A", "--")):
    ax.plot(t_nm, 1 / np.asarray(nl[b]), ls, marker="o", color=S.RUNG_COLOR[1],
            label={"20A": "near 20 Å", "4A": "near 4 Å"}[b])
S.thickness_axis(ax)
ax.set_yscale("log")
ax.set_ylim(0.5, 1e3)
ax.minorticks_off()
ax.set_yticks([1, 10, 100, 1000])
ax.set_yticklabels(["1", "10", r"$10^2$", r"$10^3$"])
ax.text(22, 1.2, "one tilt, 3 e/Å²", fontsize=11, color=S.INK, va="bottom")
ax.set_ylabel(r"$N_{\mathrm{max}}$ = noise / error")
ax.set_title("Weak phase against strong phase", fontsize=13, pad=4)
ax.set_xlabel("Lamella thickness (nm)")
ax.legend(loc="upper right", fontsize=11)
fig.subplots_adjust(wspace=0.42, left=0.1, right=0.99, bottom=0.17, top=0.9)
fig.savefig(S.OUT / "backup_weak_phase.png")

# ------------------------------------------------------------------ strong phase: depth of field
# Scatterers spread uniformly over a thickness t, each with its own defocus, transfer
# sin(chi_mid) * sinc(lambda q^2 t / 2) on average. A projection applies sin(chi_mid) with no envelope.
lamb = opt.wavelength
q = np.linspace(0, 0.3, 1500)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
for lo, hi in ((1 / 25, 1 / 16), (1 / 5, 1 / 3.2)):
    ax.axvspan(lo, hi, color="#eeeeee", zorder=0)
ax.axhline(1.0, color=S.RUNG_COLOR[2], lw=2.2, label="projection, any t")
for t, col in zip((1000, 2000, 4000, 8000), (S.BLUE_RAMP[0], S.BLUE_RAMP[1], S.BLUE_RAMP[2], S.INK)):
    ax.plot(q, np.sinc(lamb * q * q * t / 2), color=col, lw=2.0, label=f"{t // 10} nm")
ax.axhline(0, color=S.AXIS, lw=0.8)
ax.set_xlabel("Spatial frequency (1/Å)")
ax.set_ylabel("CTF envelope")
ax.set_xlim(0, 0.3)
ax.set_ylim(-0.3, 1.25)
ax.set_yticks([0, 0.5, 1])
ax.text(np.mean((1 / 25, 1 / 16)), 1.1, "20 Å", ha="center", fontsize=12, color=S.INK2)
ax.text(np.mean((1 / 5, 1 / 3.2)), 1.1, "4 Å", ha="center", fontsize=12, color=S.INK2)
ax.set_xticks([0, 0.1, 0.2, 0.3])
ax.set_xticklabels(["0", "0.1", "0.2", "0.3"])
ax.legend(loc="center left", fontsize=11, bbox_to_anchor=(1.0, 0.5), handlelength=1.4)
fig.subplots_adjust(left=0.12, right=0.74, bottom=0.17, top=0.97)
fig.savefig(S.OUT / "backup_strong_phase.png")
out["strong_phase"] = {"first_zero_nm": {"20A": 2 * 400 / lamb / 10, "4A": 2 * 16 / lamb / 10}}

# ------------------------------------------------------------------ multislice: plural scattering
mfp = json.loads((S.OUT / "elastic_mfp_ice.json").read_text())["with_interference"]
RHO = 0.94                     # g/cm³, the scene and forward model (talk/deck/CONVENTIONS.md)
lam_all = mfp[f"mfp_total_nm_at_{RHO}"]
lam_out = mfp[f"mfp_beyond_10mrad_nm_at_{RHO}"]
lam_ind = json.loads((S.OUT / "elastic_mfp_ice.json").read_text())["independent"][f"mfp_total_nm_at_{RHO}"]
lam_in_ap = 1 / (1 / lam_all - 1 / lam_out)
tt = np.geomspace(20, 1000, 200)
fig, ax = plt.subplots(figsize=(6.4, 3.3))
for lam_e, ls, lab in ((lam_all, "-", "all angles"), (lam_in_ap, "--", "inside 10 mrad")):
    m = tt / lam_e
    ax.plot(tt, m * np.exp(-m), ls, color=S.RUNG_COLOR[3], label=f"once, {lab}")
    ax.plot(tt, 1 - np.exp(-m) * (1 + m), ls, color=S.INK, label=f"twice or more, {lab}")
S.thickness_axis(ax)
ax.set_xlim(20, 1000)
ax.set_ylim(0, 0.45)
ax.set_ylabel("Fraction of electrons")
ax.set_xlabel("Lamella thickness (nm)")
ax.legend(loc="upper left", fontsize=11)
fig.subplots_adjust(left=0.13, right=0.98, bottom=0.17, top=0.97)
fig.savefig(S.OUT / "backup_multislice.png")
out["multislice"] = {"density_g_cm3": RHO, "mfp_elastic_independent_nm": lam_ind, "mfp_elastic_nm": lam_all, "mfp_beyond_10mrad_nm": lam_out, "mfp_inside_10mrad_nm": lam_in_ap,
                     "p2plus_all_400nm": 1 - math.exp(-400 / lam_all) * (1 + 400 / lam_all),
                     "p2plus_inside_400nm": 1 - math.exp(-400 / lam_in_ap) * (1 + 400 / lam_in_ap)}

# ------------------------------------------------------------------ inelastic: zero-loss intensity
I4 = np.array([float(A[f"mean_I4_{t}"]) for t in TH])
I5 = np.array([float(A[f"mean_I5_{t}"]) for t in TH])
LEAK = json.loads((S.OUT / "inelastic_leak.json").read_text())
fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.3))
ax = axs[0]
ax.plot(t_nm, I4, "-o", color=S.INK, label="elastic")
ax.plot(t_nm, I5, "-o", color=S.RUNG_COLOR[5], label="zero-loss")
S.thickness_axis(ax)
ax.set_ylim(0, 1.05)
ax.set_ylabel("Intensity inside aperture")
ax.set_xlabel("Lamella thickness (nm)")
ax.legend(loc="lower left", fontsize=11)
ax = axs[1]
ax.axhline(1.0, color=S.INK, lw=1.4, ls="--")
for bnd, ls in (("20A", "-"), ("4A", "--")):
    ax.plot(LEAK["thickness_nm"], 1 / np.asarray(LEAK[f"ratio_{bnd}"]), ls, marker="o", color=S.RUNG_COLOR[5],
            label={"20A": "near 20 Å", "4A": "near 4 Å"}[bnd])
S.thickness_axis(ax)
ax.set_yscale("log")
ax.set_ylim(0.3, 1e6)
ax.minorticks_off()
ax.set_yticks([1, 1e2, 1e4, 1e6])
ax.set_yticklabels(["1", r"$10^2$", r"$10^4$", r"$10^6$"])
ax.text(22, 1.4, "one tilt, 3 e/Å²", fontsize=11, color=S.INK, va="bottom")
ax.set_ylabel(r"$N_{\mathrm{max}}$ = noise / error")
ax.set_xlabel("Lamella thickness (nm)")
ax.set_title("20 eV slit against our model, estimate", fontsize=13, pad=4)
ax.legend(loc="upper right", fontsize=11)
fig.subplots_adjust(wspace=0.36, left=0.08, right=0.99, bottom=0.17, top=0.9)
fig.savefig(S.OUT / "backup_inelastic.png")
out["inelastic"] = {"I4": I4.tolist(), "I5": I5.tolist(), "noise_penalty_800nm": float(I4[-1] / I5[-1]),
                    "leak_ratio_4A": LEAK["ratio_4A"], "leak_ratio_20A": LEAK["ratio_20A"],
                    "leak_fraction_of_zl": LEAK["leak_fraction_of_zl"], "lambda_leak_nm": LEAK["lambda_leak_nm"]}
(S.OUT / "backup_summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
