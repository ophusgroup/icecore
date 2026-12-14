"""Pass values of the golden tests for the slide "Golden Tests for Correctness Validation".

    PYTHONPATH=~/repos/icecore/forward:~/repos/abTEM:~/repos/abTEM/.venv/lib/python3.12/site-packages \
        ~/repos/tempest/.venv/bin/python golden_values.py [--device cpu] [--out DIR] [--forward-runs DIR]

Level 1, code against analytic results (new checks, small grids, seconds on a CPU):
  * projected potential of one O atom against Kirkland's closed form, and its integral against 2 pi a0 e f(0)
  * free-space propagation: width of a Gaussian wave against the analytic spreading
  * transfer of a weak cosine phase grating against 2 eps sin(chi(q0))
  * mean inner potential of a water block against the isolated-atom sum, and the phase per unit thickness
Level 2, code against code: the same computations as forward/tests/test_golden.py, with the measured
errors returned instead of only asserted, plus recorded convergence results and the mean free path
check (multislice transmission against first-Born cross-sections).

Nothing here touches the full scenes. icefwd and the golden test helpers are imported read-only.
Writes golden_values.json to --out (default: the slide figure folder).
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

FORWARD = Path(__file__).resolve().parents[2] / "forward"
sys.path.insert(0, str(FORWARD))

import torch  # noqa: E402

from icefwd import physics as ph  # noqa: E402
from icefwd.optics import Optics, propagator  # noqa: E402
from icefwd.potential import Grid, SliceBuilder  # noqa: E402
from icefwd.standin import water_block  # noqa: E402

E = 300e3
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"


# ------------------------------------------------------------------ level 1
def one_atom(device):
    """One O atom off the grid nodes: recover f(q) from the grid potential and compare with Kirkland.

    The grid potential is band-limited at 2/3 Nyquist, so a pointwise comparison with the closed-form
    real-space potential mostly measures the band-limit ringing. In Fourier space the comparison is exact:
    FT[v](q) exp(2 pi i q.r0) must equal 2 pi a0 e f(q) inside the band limit. q = 0 gives the integral.
    """
    L, n, Z = 24.0, 192, 8                          # 0.125 A pixels, as in the exact-sum test
    g = Grid(n, L, device=device)
    sb = SliceBuilder(g, E, species=(Z,), bandlimit_absorption=False)
    r0 = np.array([L / 2 + 0.37 * g.dx, L / 2 + 0.81 * g.dx])
    v = sb.real(sb.spectra(r0[None, :], np.array([Z], np.uint8))["V"]).cpu().numpy().astype(np.float64)
    qx = np.fft.fftfreq(n, g.dx)
    QX, QY = np.meshgrid(qx, qx, indexing="ij")
    Vq = (np.fft.fft2(v) * g.dx ** 2 * np.exp(2j * np.pi * (QX * r0[0] + QY * r0[1])))
    ref = ph.projected_potential_ft(Z, g.q_full)
    c = g.aa_cutoff - g.aa_taper
    bands = {}
    for name, lo, hi in (("to_half", 0, 0.5 * c), ("half_to_3q", 0.5 * c, 0.75 * c), ("3q_to_limit", 0.75 * c, c)):
        m = (g.q_full >= lo) & (g.q_full < hi)
        bands[name] = float(np.sqrt(np.sum(np.abs(Vq - ref)[m] ** 2) / np.sum(ref[m] ** 2)))
    integral, integral_ref = float(v.sum() * g.dx ** 2), float(ref[0, 0])
    return dict(pixel_A=g.dx, band_limit_inv_A=c, f_q_rel_err=bands,
                rel_err_integral=abs(integral / integral_ref - 1),
                integral_V_A2=integral, integral_expected_V_A2=integral_ref)


def gaussian_propagation():
    L, n, s0 = 200.0, 1024, 1.0                     # intensity std s0 (A) per axis
    dx = L / n
    x = (np.arange(n) - n // 2) * dx
    X, Y = np.meshgrid(x, x, indexing="ij")
    psi0 = np.exp(-(X ** 2 + Y ** 2) / (4 * s0 ** 2))
    psi0 /= np.sqrt(np.sum(np.abs(psi0) ** 2))
    q = np.sqrt(np.fft.fftfreq(n, dx)[:, None] ** 2 + np.fft.fftfreq(n, dx)[None, :] ** 2)
    lam = ph.wavelength(E)
    out = []
    for z in (5000.0, 10000.0):
        psi = np.fft.ifft2(np.fft.fft2(psi0) * propagator(q, z, E))
        I = np.abs(psi) ** 2
        s_sim = math.sqrt(np.sum(I * X ** 2) / np.sum(I))
        s_ref = math.sqrt(s0 ** 2 + (lam * z / (4 * math.pi * s0)) ** 2)
        out.append(dict(z_A=z, width_A=s_sim, width_expected_A=s_ref, rel_err=abs(s_sim / s_ref - 1),
                        norm_change=abs(np.sum(I) - 1)))
    return dict(cases=out, max_rel_err=max(c["rel_err"] for c in out),
                max_norm_change=max(c["norm_change"] for c in out))


def weak_phase_grating():
    L, n, eps = 400.0, 1024, 1e-4
    dx = L / n
    x = np.arange(n) * dx
    q1 = np.fft.fftfreq(n, dx)
    q = np.sqrt(q1[:, None] ** 2 + q1[None, :] ** 2)
    opt = Optics()                                   # 3 um underfocus, Cs 2.7 mm, 10 mrad
    H = opt.transfer(q, q1[1] - q1[0])
    out = []
    for period in (20.0, 4.0):
        q0 = 1.0 / period
        psi = np.exp(1j * eps * np.cos(2 * np.pi * q0 * x))[:, None] * np.ones((1, n))
        I = np.abs(np.fft.ifft2(np.fft.fft2(psi) * H)) ** 2
        amp = 2 * np.mean((I[:, 0] - 1) * np.cos(2 * np.pi * q0 * x))
        ref = 2 * eps * math.sin(opt.chi(np.array(q0)))
        out.append(dict(period_A=period, amplitude=float(amp), expected=float(ref),
                        rel_err=float(abs(amp / ref - 1))))
    return dict(eps=eps, cases=out, max_rel_err=max(c["rel_err"] for c in out))


def mean_inner_potential(device):
    L, H, n, rho = 24.0, 20.0, 192, 0.94
    pos = water_block(L, H, rho, ("golden_mip", 0))
    Z = np.tile(np.array([8, 1, 1], np.uint8), len(pos) // 3)
    g = Grid(n, L, device=device)
    sb = SliceBuilder(g, E, species=(1, 8), bandlimit_absorption=False)
    v = sb.real(sb.spectra(pos[:, :2], Z)["V"]).cpu().numpy().astype(np.float64)
    V0 = float(v.mean() / H)
    f0 = {z: float(ph.scattering_factor(z, np.array([0.0]))[0]) for z in (1, 8)}
    nO = len(pos) // 3
    V0_box = 2 * math.pi * ph.A0_E * nO * (f0[8] + 2 * f0[1]) / (L * L * H)
    per_molecule = 2 * math.pi * ph.A0_E * (f0[8] + 2 * f0[1])          # V A^3
    V0_094 = ph.water_number_density(0.94) * per_molecule
    V0_liquid = ph.water_number_density(0.997) * per_molecule            # 25 C
    sig = ph.interaction_parameter(E)
    return dict(V0_box=V0, V0_box_expected=V0_box, rel_err=abs(V0 / V0_box - 1),
                V0_isolated_atoms_094=V0_094, V0_isolated_atoms_0997=V0_liquid,
                sigma_rad_per_V_A=sig, phase_mrad_per_A_094=1e3 * sig * V0_094,
                thickness_for_2pi_nm_094=2 * math.pi / (sig * V0_094) / 10,
                measured_liquid_water_V=4.48, measured_liquid_water_err_V=0.19,
                measured_source="Yesibolati et al., PRL 124, 065502 (2020), abstract read",
                isolated_over_measured=V0_liquid / 4.48 - 1,
                n_sigma=(V0_liquid - 4.48) / 0.19)


# ------------------------------------------------------------------ level 2
def code_against_code():
    """The computations of forward/tests/test_golden.py, returning the errors they assert on."""
    import abtem
    import tests.test_golden as tg
    from ase import Atoms
    from icefwd.ladder import LadderConfig, images, run_lamellae
    from icefwd.standin import ArrayScene
    abtem.config.set({"precision": "float64", "device": "cpu"})
    quiet = contextlib.redirect_stderr(io.StringIO())
    res = {}

    # potential vs exact structure-factor sum, 0.125 A pixels, bands to 1/2, 3/4, 1 of the band limit
    L, H, n = 24.0, 20.0, 192
    pos, Z = tg._mixed_box(L, H)
    g = Grid(n, L, device="cpu")
    sb = SliceBuilder(g, E, species=tuple(np.unique(Z)), bandlimit_absorption=False)
    mine = sb.real(sb.spectra(pos[:, :2], Z)["V"]).numpy().astype(np.float64)
    c = g.aa_cutoff - g.aa_taper
    res["potential_vs_exact_sum"] = dict(
        pixel_A=g.dx, bands=["0-1/2", "1/2-3/4", "3/4-1 of band limit"],
        err=tg._band_errors(mine, tg._exact_projected_potential(pos, Z, g), g.q_full,
                            [0, 0.5 * c, 0.75 * c, c]).tolist(), tol=[5e-4, 5e-3, 3e-2])

    # potential vs abTEM inside the imaging band, 0.05 A
    L, H, n = 24.0, 20.0, 480
    pos, Z = tg._mixed_box(L, H)
    m = (pos[:, 2] > 4.0) & (pos[:, 2] < H - 4.0)
    pos, Z = pos[m], Z[m]
    atoms = Atoms(numbers=Z, positions=pos, cell=[L, L, H], pbc=True)
    g = Grid(n, L, device="cpu")
    sb = SliceBuilder(g, E, species=tuple(np.unique(Z)), bandlimit_absorption=False)
    mine = sb.real(sb.spectra(pos[:, :2], Z)["V"]).numpy().astype(np.float64)
    q_ap = 0.010 / ph.wavelength(E)
    out = {}
    for proj, tol in (("infinite", 2e-3), ("finite", 2e-2)):
        with quiet:
            ref = abtem.Potential(atoms, gpts=n, parametrization="kirkland", projection=proj,
                                  slice_thickness=[H])
            ref = np.asarray(ref.build().compute().array).sum(0)
        out[proj] = dict(err=float(tg._band_errors(mine, ref, g.q_full, [0, q_ap])[0]), tol=tol)
    res["potential_vs_abtem"] = dict(pixel_A=g.dx, q_max=q_ap, **out)

    # exit wave vs abTEM, 20 A of water and protein, 0.05 A
    L, H, n, dz = 24.0, 20.0, 480, 2.5
    pos, Z = tg._mixed_box(L, H, seed=1)
    atoms = Atoms(numbers=Z, positions=pos, cell=[L, L, H], pbc=True)
    with quiet:
        pot = abtem.Potential(atoms, gpts=n, parametrization="kirkland", projection="infinite",
                              slice_thickness=[dz] * int(round(H / dz)))
        ref = np.asarray(abtem.PlaneWave(energy=E).multislice(pot).compute().array)
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=dz, z_mid=H / 2, bandlimit_absorption=False,
                       inelastic=None, species=tuple(np.unique(Z)), slab_A=dz, device="cpu")
    mine = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)["exit_waves"]["ms"][0].numpy()
    mine = mine.astype(np.complex128)
    g = Grid(n, L, device="cpu")
    inside = g.q_full < q_ap
    loss = [1 - np.sum(np.abs(np.fft.fft2(w))[inside] ** 2) / n ** 4 for w in (mine, ref)]
    res["exit_wave_vs_abtem"] = dict(
        box_A=[L, L, H], pixel_A=g.dx, bands_inv_A=[[0, 0.5], [0.5, 1.0]],
        err=tg._band_errors(mine, ref, g.q_full, [0, 0.5, 1.0]).tolist(), tol=[5e-3, 1e-2],
        loss_outside_10mrad=[float(x) for x in loss], loss_ratio_err=float(abs(loss[0] / loss[1] - 1)))

    # weak-phase limit and defocus sign, one carbon atom
    L, H, n = 32.0, 10.0, 128
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=2.5, z_mid=H / 2, bandlimit_absorption=False,
                       inelastic=None, species=(6,), slab_A=2.5, device="cpu")
    r = run_lamellae(ArrayScene(np.array([[L / 2, L / 2, H / 2]]), np.array([6], np.uint8), L), cfg,
                     progress=False)
    im = images(r, Optics(defocus_A=5000.0), rungs=(1, 2, 3, 4))
    i1, i2, i3, i4 = (im[(k, H)].numpy() for k in (1, 2, 3, 4))
    res["weak_phase_limit"] = dict(rung1_vs_rung3=float(np.max(np.abs(i1 - i3))),
                                   rung2_vs_rung4=float(np.max(np.abs(i2 - i4))), tol=2e-3,
                                   contrast=float(np.max(np.abs(i1 - 1))),
                                   atom_dark_at_underfocus=bool(i1[n // 2, n // 2] < 1.0))

    # nested lamellae in one pass vs one run per lamella
    L, H, n, dz = 24.0, 40.0, 128, 2.5
    pos, Z = tg._mixed_box(L, H, seed=2)
    pos[:, 2] += 3980.0
    th = (10.0, 20.0, 40.0)
    kw = dict(n=n, extent=L, slice_A=dz, z_mid=4000.0, inelastic=None, species=tuple(np.unique(Z)),
              slab_A=10.0, device="cpu")
    opt = Optics()
    nested = images(run_lamellae(ArrayScene(pos, Z, L), LadderConfig(thicknesses_A=th, **kw), progress=False),
                    opt, rungs=(1, 2, 3, 4))
    worst = 0.0
    for t in th:
        single = images(run_lamellae(ArrayScene(pos, Z, L), LadderConfig(thicknesses_A=(t,), **kw),
                                     progress=False), opt, rungs=(1, 2, 3, 4))
        for k in (1, 2, 3, 4):
            worst = max(worst, float(np.max(np.abs(nested[(k, t)].numpy() - single[(k, t)].numpy()))))
    res["nested_vs_single"] = dict(max_abs_diff=worst, tol=1e-5)

    # exit intensity plus tracked absorbed intensity equals the incident flux
    L, H, n, dz = 24.0, 100.0, 48, 2.5
    pos, Z = tg._mixed_box(L, H, seed=3)
    pos[:, 2] += 3950.0
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=dz, z_mid=4000.0, inelastic=None,
                       species=tuple(np.unique(Z)), slab_A=50.0, device="cpu", projections=False,
                       waves=("ms",), loss_bin_A=50.0)
    r = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)
    kept = float(np.mean(np.abs(r["exit_waves"]["ms"][0].numpy()) ** 2))
    lost = float(r["loss"]["ms_A"][0].sum(dim=(1, 2)).sum()) / n ** 2
    res["conservation"] = dict(pixel_A=L / n, thickness_A=H, kept=kept, absorbed=lost,
                               total_minus_one=kept + lost - 1, rel_to_absorbed=abs(kept + lost - 1) / lost,
                               tol_rel_to_absorbed=0.1)
    return res


def recorded(forward_runs):
    """Results that other sessions already saved: convergence and the mean free path check."""
    out = {}
    sc = json.loads((forward_runs / "slice_convergence.json").read_text())
    out["slice_2p5_vs_0p625_image_err_pct"] = [min(sc["2.5"]["image_err_pct"]), max(sc["2.5"]["image_err_pct"])]
    out["slice_source"] = "forward runs/slice_convergence.json, 64 A column, 25 to 800 nm"
    # forward/README.md, "Sample potential studies" (pixel study table and abTEM line)
    out["pixel_0p25_vs_0p05_image_err_pct"] = [0.8, 8.7]
    out["abtem_vs_engine_0p05_pct"] = [0.15, 1.9]
    out["pixel_source"] = "forward/README.md, pixel study (64 A column of water with ubiquitin)"
    # mean free path outside 10 mrad: multislice transmission against first-Born cross-sections
    ps = json.loads((forward_runs / "pixel_study" / "metrics.json").read_text())
    t_nm = np.array([25, 50, 100, 200, 400, 800], float)
    iap = np.array(ps["0.05_0"]["Iap"])
    mfp_ms = (-t_nm / np.log(iap)).tolist()
    born = json.loads((TALK / "physics_ladder" / "elastic_mfp_ice.json").read_text())
    out["mfp_outside_10mrad"] = dict(
        multislice_nm=mfp_ms, multislice_source="pixel study, 0.05 A pixels, intensity inside 10 mrad (Iap)",
        born_interference_nm_094=born["with_interference"]["mfp_beyond_10mrad_nm_at_0.94"],
        born_independent_nm_094=born["independent"]["mfp_beyond_10mrad_nm_at_0.94"],
        born_source="talk/physics_ladder/elastic_mfp_ice.py (scene water, 0.94 g/cm3)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", type=Path, default=TALK / "golden_tests")
    ap.add_argument("--forward-runs", type=Path, default=DATA / "forward" / "runs")
    ap.add_argument("--skip-level2", action="store_true", help="analytic checks only (no abTEM needed)")
    a = ap.parse_args()
    torch.set_num_threads(4)
    t0 = time.time()
    res = dict(energy_kV=300, level1=dict(one_atom=one_atom(a.device), propagation=gaussian_propagation(),
                                          weak_phase_grating=weak_phase_grating(),
                                          mean_inner_potential=mean_inner_potential(a.device)))
    if not a.skip_level2:
        res["level2"] = code_against_code()
    res["recorded"] = recorded(a.forward_runs)
    res["wall_s"] = time.time() - t0
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "golden_values.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
