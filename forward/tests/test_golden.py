"""Golden tests: the slice-potential engine and multislice against abTEM.

Run with:  pytest forward/tests -q     (needs abtem and tempest importable)
Small cases only; each test runs in seconds on CPU.
"""
import numpy as np
import pytest
import torch

abtem = pytest.importorskip("abtem")
from ase import Atoms  # noqa: E402

from icefwd import physics as ph  # noqa: E402
from icefwd.ladder import LadderConfig, images, run_lamellae  # noqa: E402
from icefwd.optics import Optics  # noqa: E402
from icefwd.potential import Grid, SliceBuilder  # noqa: E402
from icefwd.standin import ArrayScene, load_template, water_block  # noqa: E402

E = 300e3
abtem.config.set({"precision": "float64", "device": "cpu"})


def _mixed_box(L=24.0, H=20.0, seed=0):
    rng = np.random.default_rng(seed)
    pos = water_block(L, H, 0.94, ("golden", seed))
    Z = np.tile([8, 1, 1], len(pos) // 3)
    # a protein fragment: first atoms of a template, recentred in the box
    p, z = load_template("ubiquitin")
    keep = np.all(np.abs(p) < [L / 3, L / 3, H / 3], axis=1)
    p = p[keep] + [L / 2, L / 2, H / 2]
    pos = np.concatenate([pos, p])
    Z = np.concatenate([Z, z[keep]])
    pos[:, :2] = np.mod(pos[:, :2] + rng.uniform(0, L, 2), L)
    pos[:, 2] = np.mod(pos[:, 2], H)        # both codes then see the same atoms in each slice
    return pos, Z.astype(np.uint8)


def test_kirkland_tables_agree():
    t1 = ph.kirkland_table()
    t2 = ph.kirkland_table_abtem()
    for Z in (1, 6, 7, 8, 15, 16, 26):
        np.testing.assert_allclose(t1[Z], t2[Z], rtol=1e-6)


def _exact_projected_potential(pos, Z, g):
    """Band-limited projected potential by direct structure-factor sum (no gridding)."""
    qx = np.fft.fftfreq(g.n, d=g.dx)
    Vq = np.zeros((g.n, g.n), complex)
    for z in np.unique(Z):
        p = pos[Z == z]
        S = np.exp(-2j * np.pi * qx[:, None] * p[None, :, 0]) @ np.exp(-2j * np.pi * qx[:, None] * p[None, :, 1]).T
        Vq += ph.projected_potential_ft(int(z), g.q_full) * S
    return np.fft.ifft2(Vq * g.antialias(g.q_full) / g.dx ** 2).real


def _band_errors(a, b, q, edges):
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (q >= lo) & (q < hi) & (q > 0)
        out.append(np.sqrt(np.sum(np.abs(A - B)[m] ** 2) / np.sum(np.abs(B)[m] ** 2)))
    return np.array(out)


def test_projected_potential_vs_exact_sum():
    """B-spline gridding + FFT lookup against the exact structure-factor sum, whole band."""
    L, H, n = 24.0, 20.0, 192                    # 0.125 A pixels
    pos, Z = _mixed_box(L, H)
    g = Grid(n, L, device="cpu")
    sb = SliceBuilder(g, E, species=tuple(np.unique(Z)), bandlimit_absorption=False)
    mine = sb.real(sb.spectra(pos[:, :2], Z)["V"]).numpy().astype(np.float64)
    exact = _exact_projected_potential(pos, Z, g)
    c = g.aa_cutoff - g.aa_taper
    err = _band_errors(mine, exact, g.q_full, [0, 0.5 * c, 0.75 * c, c])
    print("potential vs exact sum, bands to 1/2, 3/4, 1 of band limit:", err)
    assert err[0] < 5e-4 and err[1] < 5e-3 and err[2] < 3e-2


def test_projected_potential_vs_abtem():
    """Against abTEM (Kirkland) in the imaging band, both projections, 0.05 A pixels."""
    L, H, n = 24.0, 20.0, 480
    pos, Z = _mixed_box(L, H)
    m = (pos[:, 2] > 4.0) & (pos[:, 2] < H - 4.0)       # finite projection: clear of the faces
    pos, Z = pos[m], Z[m]
    atoms = Atoms(numbers=Z, positions=pos, cell=[L, L, H], pbc=True)
    g = Grid(n, L, device="cpu")
    sb = SliceBuilder(g, E, species=tuple(np.unique(Z)), bandlimit_absorption=False)
    mine = sb.real(sb.spectra(pos[:, :2], Z)["V"]).numpy().astype(np.float64)
    q_ap = 0.010 / ph.wavelength(E)
    for proj, tol in (("infinite", 2e-3), ("finite", 2e-2)):
        ref = abtem.Potential(atoms, gpts=n, parametrization="kirkland", projection=proj,
                              slice_thickness=[H])
        ref = np.asarray(ref.build().compute().array).sum(0)
        err = _band_errors(mine, ref, g.q_full, [0, q_ap])[0]
        print(f"potential vs abTEM {proj}, q < {q_ap:.2f}: {err:.2e}")
        assert err < tol


def test_multislice_vs_abtem():
    """Exit wave of a 20 A water + protein box, both codes, infinite projection, 0.05 A."""
    L, H, n, dz = 24.0, 20.0, 480, 2.5
    pos, Z = _mixed_box(L, H, seed=1)
    atoms = Atoms(numbers=Z, positions=pos, cell=[L, L, H], pbc=True)
    pot = abtem.Potential(atoms, gpts=n, parametrization="kirkland", projection="infinite",
                          slice_thickness=[dz] * int(round(H / dz)))
    ref = np.asarray(abtem.PlaneWave(energy=E).multislice(pot).compute().array)

    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=dz, z_mid=H / 2,
                       bandlimit_absorption=False, inelastic=None, species=tuple(np.unique(Z)),
                       slab_A=dz, device="cpu")
    res = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)
    mine = res["exit_waves"]["ms"][0].numpy().astype(np.complex128)
    g = Grid(n, L, device="cpu")
    err = _band_errors(mine, ref, g.q_full, [0, 0.5, 1.0])
    inside = g.q_full < 0.010 / ph.wavelength(E)
    loss_mine = 1 - np.sum(np.abs(np.fft.fft2(mine))[inside] ** 2) / n ** 4
    loss_ref = 1 - np.sum(np.abs(np.fft.fft2(ref))[inside] ** 2) / n ** 4
    print("exit wave vs abTEM, q < 0.5 and 0.5-1:", err, " loss outside 10 mrad:", loss_mine, loss_ref)
    assert err[0] < 5e-3 and err[1] < 1e-2
    assert abs(loss_mine / loss_ref - 1) < 0.05


def test_weak_phase_limit_and_sign():
    """For a very weak object the linear rung equals the full image; atoms dark at underfocus."""
    L, H, n = 32.0, 10.0, 128
    pos = np.array([[L / 2, L / 2, H / 2]])
    Z = np.array([6], np.uint8)
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=2.5, z_mid=H / 2,
                       bandlimit_absorption=False, inelastic=None, species=(6,), slab_A=2.5,
                       device="cpu")
    res = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)
    opt = Optics(defocus_A=5000.0)
    im = images(res, opt, rungs=(1, 2, 3, 4))
    i1, i2, i3, i4 = (im[(r, H)].numpy() for r in (1, 2, 3, 4))
    # carbon is weak but not infinitely so: agreement to second order in sigma V
    assert np.max(np.abs(i1 - i3)) < 2e-3
    assert np.max(np.abs(i2 - i4)) < 2e-3
    assert np.max(np.abs(i1 - i2)) < 0.1 * np.max(np.abs(i1 - 1))
    assert i1[n // 2, n // 2] < 1.0       # underfocus: atom dark


def test_nested_lamellae_match_single_runs():
    """One pass over nested lamellae gives the same images as one run per lamella (all rungs)."""
    L, H, n, dz = 24.0, 40.0, 128, 2.5
    pos, Z = _mixed_box(L, H, seed=2)
    pos[:, 2] += 3980.0                      # box centred on the default mid-plane, z = 4000
    th = (10.0, 20.0, 40.0)
    kw = dict(n=n, extent=L, slice_A=dz, z_mid=4000.0, inelastic=None,
              species=tuple(np.unique(Z)), slab_A=10.0, device="cpu")
    opt = Optics()
    nested = images(run_lamellae(ArrayScene(pos, Z, L), LadderConfig(thicknesses_A=th, **kw), progress=False),
                    opt, rungs=(1, 2, 3, 4))
    for t in th:
        single = images(run_lamellae(ArrayScene(pos, Z, L), LadderConfig(thicknesses_A=(t,), **kw),
                                     progress=False), opt, rungs=(1, 2, 3, 4))
        for r in (1, 2, 3, 4):
            a, b = nested[(r, t)].numpy(), single[(r, t)].numpy()
            assert np.max(np.abs(a - b)) < 1e-5, (r, t, np.max(np.abs(a - b)))


def test_absorbed_electrons_are_conserved():
    """Exit-wave intensity plus the tracked loss of the band-limit term equals the incident flux."""
    L, H, n, dz = 24.0, 100.0, 48, 2.5           # 0.5 A pixels: a large band-limit loss
    pos, Z = _mixed_box(L, H, seed=3)
    pos[:, 2] += 3950.0
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=(H,), slice_A=dz, z_mid=4000.0, inelastic=None,
                       species=tuple(np.unique(Z)), slab_A=50.0, device="cpu", projections=False,
                       waves=("ms",), loss_bin_A=50.0)
    res = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)
    psi = res["exit_waves"]["ms"][0].numpy()
    kept = np.mean(np.abs(psi) ** 2)
    lost = float(res["loss"]["ms_A"][0].sum(dim=(1, 2)).sum()) / n ** 2
    print("kept", kept, "lost", lost, "sum", kept + lost)
    assert lost > 0.005
    assert abs(kept + lost - 1.0) < 0.1 * lost


def test_water_mean_inner_potential():
    """Mean inner potential of a water block on the grid: isolated atoms (element codes) against the
    water species codes, which carry the bonding correction (Yesibolati et al. 2020, 4.48 V for
    liquid water at 0.997 g/cm3; 4.22 V at 0.94 g/cm3)."""
    import math
    from icefwd.potential import BONDING_PRESETS, water_codes
    L, H, n, rho = 24.0, 20.0, 192, 0.94
    rng = np.random.default_rng(3)
    nmol = int(round(ph.water_number_density(rho) * L * L * H))
    O = rng.uniform(0, L, size=(nmol, 3)).astype(np.float32)
    u = rng.normal(size=(nmol, 2, 3)).astype(np.float32)
    u /= np.linalg.norm(u, axis=2, keepdims=True)
    pos = np.concatenate([O[:, None], O[:, None] + 0.9572 * u], axis=1).reshape(-1, 3) % L
    Z = np.tile(np.array([8, 1, 1], np.uint8), nmol)
    g = Grid(n, L, device="cpu")
    f0 = {z: float(ph.scattering_factor(z, np.array([0.0]))[0]) for z in (1, 8)}
    v_iso = 2 * math.pi * ph.A0_E * nmol * (f0[8] + 2 * f0[1]) / (L * L * H)
    for codes, mode, expect in ((Z, "none", v_iso), (water_codes(Z), "none", v_iso),
                                (water_codes(Z), "water", v_iso * (1 - 0.079)), (Z, "water", v_iso),
                                (Z, "all", v_iso * (1 - 0.079))):
        sb = SliceBuilder(g, 300e3, species=sorted(set(codes.tolist())), bandlimit_absorption=False,
                          bonding=BONDING_PRESETS[mode])
        V0 = float(sb.real(sb.spectra(pos[:, :2], codes)["V"]).mean()) / H
        assert abs(V0 / expect - 1) < 1e-3
    assert abs(ph.water_number_density(0.997) / ph.water_number_density(rho) * v_iso * (1 - 0.079) - 4.48) < 0.01
