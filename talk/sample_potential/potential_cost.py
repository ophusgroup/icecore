"""Cost of building one slice potential two ways, on the CPU: 2D projection by FFT against direct integration.
Called "lookup" in the code and the JSON, after its tabulated scattering factors; the 2D lookup table of stamped
patches is in projection_methods.py.

    python potential_cost.py [--device cpu|mps|cuda] [--threads 4] [--footprint 256] [--dx 0.25]

Both build the same thing: the projected potential of a 2.5 A slab of water (0.94 g/cm^3, O and H as
separate atoms, as forward/scripts/slice_cost.py), each atom wholly in its slice (infinite projection).

  2D FFT ("lookup")     icefwd.potential.SliceBuilder: each atom spread onto the grid with a cubic
                        B-spline (16 adds), one FFT per species, times the tabulated v_Z(q) / W(q).
                        The atom's shape is computed once per species, not once per atom.
  direct integration    every atom on every pixel within r_c = 3 A: the Kirkland 3D potential V(r)
                        integrated along the beam, z from -r_c to r_c, with n_q-point Gauss-Legendre
                        quadrature after the substitution z = rho sinh(t), which removes the 1/r peak.
  real-space table      every atom on every pixel within r_c, reading the projected potential from a
                        radial table (0.002 A steps, linear interpolation), as real-space codes do.

The check at the start compares one O atom from each method (after the same band limit) with the
closed form, 2 K0 Yukawa terms plus Gaussians. Timing: the methods alternate rep by rep on the same
atoms with torch on --device (default cpu, `--threads` threads; device syncs on a GPU), so a busy
machine slows them alike. The direct and real-space methods are timed on the 256 A slab (direct on a
subset of atoms) and scaled by atom count; the 2D FFT is also timed at the 1024 A footprint.
Writes potential_cost_<device>.json in the slide folder.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
import time


import numpy as np  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402
from icefwd import physics as ph  # noqa: E402
from icefwd.potential import Grid, SliceBuilder, sync  # noqa: E402

DEV = "cpu"

A0 = 0.5291772          # Bohr radius, A
E_CHARGE = 14.399645    # e^2 / (4 pi eps0) in V A, so a0 e = 7.6199 V A^2 (Kirkland)
A0E = A0 * E_CHARGE
SLICE = 2.5


class Direct:
    """Real-space projected potential by quadrature along z, summed atom by atom."""

    def __init__(self, n, extent, species=(1, 8), r_cut=3.0, n_q=16, dtype=torch.float32, table=False):
        self.n, self.dx, self.rc = n, extent / n, r_cut
        self.table, self.tstep = table, 0.002
        if table:
            rr = np.arange(0, r_cut + 2 * self.tstep, self.tstep)
            self.tab = {z: torch.tensor(closed_form(z, np.clip(rr, 0.5 * self.dx, None)), dtype=dtype, device=DEV)
                        for z in species}
        k = int(math.ceil(r_cut / self.dx))
        o = torch.arange(-k, k + 2, dtype=dtype, device=DEV)  # pixel offsets around floor(u)
        self.ox, self.oy = torch.meshgrid(o, o, indexing="ij")
        self.ox, self.oy = self.ox.reshape(-1), self.oy.reshape(-1)
        t, w = np.polynomial.legendre.leggauss(n_q)            # nodes on [-1, 1]
        self.t, self.w = (torch.tensor(t, dtype=dtype, device=DEV), torch.tensor(w, dtype=dtype, device=DEV))
        self.par = {}
        for z in species:
            p = ph.kirkland_table()[z]
            a, b, c, d = p[0:6:2], p[1:6:2], p[6:12:2], p[7:12:2]
            self.par[z] = dict(
                ya=torch.tensor(2 * math.pi ** 2 * A0E * a, dtype=dtype, device=DEV),   # V A^2 / r terms
                yk=torch.tensor(2 * math.pi * np.sqrt(b), dtype=dtype, device=DEV),
                ga=torch.tensor(2 * math.pi ** 2.5 * A0E * c * d ** -1.5, dtype=dtype, device=DEV),
                gk=torch.tensor(math.pi ** 2 / d, dtype=dtype, device=DEV))
        self.dtype = dtype

    def v3d(self, z, r):
        """Kirkland 3D potential V(r) in V (r in A)."""
        p = self.par[z]
        r = r[..., None]
        return ((p["ya"] / r) * torch.exp(-p["yk"] * r) + p["ga"] * torch.exp(-p["gk"] * r * r)).sum(-1)

    def build(self, xy, Z, chunk=2048):
        n, dx, rc = self.n, self.dx, self.rc
        out = torch.zeros(n * n, dtype=self.dtype, device=DEV)
        for z in np.unique(Z):
            sel = xy[Z == z]
            for a in range(0, len(sel), chunk):
                u = torch.as_tensor(np.asarray(sel[a:a + chunk] / dx, np.float32), dtype=self.dtype, device=DEV)
                i0 = torch.floor(u)
                px = i0[:, 0:1] + self.ox                      # (N, P) pixel indices
                py = i0[:, 1:2] + self.oy
                rho = torch.hypot((px - u[:, 0:1]) * dx, (py - u[:, 1:2]) * dx).clamp_min(0.5 * dx)
                inside = rho < rc
                if self.table:
                    x = rho.clamp_max(rc) / self.tstep
                    i = x.to(torch.int64)
                    f = x - i
                    tab = self.tab[int(z)]
                    vals = torch.where(inside, tab[i] * (1 - f) + tab[i + 1] * f, torch.zeros((), dtype=self.dtype))
                    flat = (torch.remainder(px, n) * n + torch.remainder(py, n)).to(torch.int64)
                    out.index_add_(0, flat.reshape(-1), vals.reshape(-1))
                    continue
                # z = rho sinh(s), s in [-S, S] with rho cosh(S) = r_c; dz = rho cosh(s) ds
                S = torch.acosh((rc / rho).clamp_min(1.0))
                s = S[..., None] * self.t                       # (N, P, n_q)
                ch = torch.cosh(s)
                r = rho[..., None] * ch
                vals = (self.v3d(int(z), r) * rho[..., None] * ch * self.w).sum(-1) * S
                vals = torch.where(inside, vals, torch.zeros((), dtype=self.dtype))
                flat = (torch.remainder(px, n) * n + torch.remainder(py, n)).to(torch.int64)
                out.index_add_(0, flat.reshape(-1), vals.reshape(-1))
        return out.view(n, n).cpu() if DEV == "cpu" else out.view(n, n)   # V A (projected potential)


def closed_form(z, rho):
    """Infinite projection of the Kirkland potential: 4 pi^2 a0 e sum a K0(2 pi rho sqrt b) + Gaussians."""
    from scipy.special import k0
    p = ph.kirkland_table()[z]
    a, b, c, d = p[0:6:2], p[1:6:2], p[6:12:2], p[7:12:2]
    r = np.asarray(rho)[..., None]
    return (4 * math.pi ** 2 * A0E * a * k0(2 * math.pi * r * np.sqrt(b))
            + 2 * math.pi ** 2 * A0E * c / d * np.exp(-math.pi ** 2 * r * r / d)).sum(-1)


def lut_real(sb, xy, Z):
    return sb.real(sb.spectra(xy, Z)["V"])


def timed(f, *a):
    sync(DEV)
    t0 = time.perf_counter()
    f(*a)
    sync(DEV)
    return time.perf_counter() - t0


def check(n_q):
    """One O atom, 0.25 A pixels: the direct integral against the closed form in real space, and the error
    power of each method's spectrum inside the band limit against the exact v_O(q) (as the timing runs)."""
    n, F = 256, 64.0
    g = Grid(n, F, device="cpu")
    sb = SliceBuilder(g, 300e3, species=(1, 8), bandlimit_absorption=False)
    xy = np.array([[F / 2 + 0.13, F / 2 + 0.07]], np.float32)
    Z = np.array([8], np.uint8)
    ii = np.arange(n) * g.dx
    rho = np.hypot(ii[:, None] - xy[0, 0], ii[None, :] - xy[0, 1])
    ring = (rho > 0.5) & (rho < 2.5)
    v_cf = closed_form(8, np.clip(rho, 1e-3, None))
    v_dir = Direct(n, F, n_q=n_q).build(xy, Z).numpy()
    shift = np.exp(-2j * np.pi * (g.qx[:, None] * xy[0, 0] + g.qy_half[None, :] * xy[0, 1]))
    exact = ph.projected_potential_ft(8, g.q_half) * shift
    band = g.q_half < g.aa_cutoff

    def band_error(v):
        V = np.fft.rfft2(v) * g.dx ** 2
        return float((np.abs(V - exact)[band] ** 2).sum() / (np.abs(exact)[band] ** 2).sum())

    return dict(
        direct_vs_closed_form_real_space_0p5_to_2p5A=float(np.abs(v_dir - v_cf)[ring].max()
                                                           / np.abs(v_cf[ring]).max()),
        error_power_in_band=dict(lookup=band_error(lut_real(sb, xy, Z).numpy()), direct=band_error(v_dir),
                                 realspace_table=band_error(Direct(n, F, table=True).build(xy, Z).numpy())),
        note="error power inside the 2/3-Nyquist band against the exact spectrum; the real-space methods "
             "alias the sharp core and cut the tail at r_c = 3 A")


def water_slab(F, seed=0):
    rng = np.random.default_rng(seed)
    nmol = int(ph.water_number_density(0.94) * F * F * SLICE)
    xy = rng.uniform(0, F, size=(3 * nmol, 2)).astype(np.float32)
    Z = np.tile(np.array([8, 1, 1], np.uint8), nmol)
    return xy, Z


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--footprint", type=float, default=256.0)
    ap.add_argument("--dx", type=float, default=0.25)
    ap.add_argument("--subset", type=int, default=3000)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--n-q", type=int, default=16)
    args = ap.parse_args()
    global DEV
    torch.set_num_threads(args.threads)
    chk = check(args.n_q)                                     # on the CPU
    print("check:", json.dumps(chk))
    DEV = args.device

    F, dx = args.footprint, args.dx
    n = int(round(F / dx))
    xy, Z = water_slab(F)
    g = Grid(n, F, device=DEV)
    sb = SliceBuilder(g, 300e3, species=(1, 8), bandlimit_absorption=False)
    dr = Direct(n, F, n_q=args.n_q)
    rt = Direct(n, F, table=True)
    sub = np.random.default_rng(1).choice(len(Z), size=min(args.subset, len(Z)), replace=False)
    xs, Zs = xy[sub], Z[sub]
    lut_real(sb, xy, Z); dr.build(xs, Zs); rt.build(xy, Z)  # warm up
    t_lut, t_dir, t_tab = [], [], []
    for _ in range(args.reps):
        t_lut.append(timed(lut_real, sb, xy, Z))
        t_dir.append(timed(dr.build, xs, Zs))
        t_tab.append(timed(rt.build, xy, Z))
    lut_s = float(np.median(t_lut))
    tab_s = float(np.median(t_tab))
    dir_per_atom = float(np.median(t_dir)) / len(Zs)
    dir_s = dir_per_atom * len(Z)
    # the 2D FFT at the benchmark footprint, 1024 A (slice_cost_F1024 on the GPU)
    F2 = 1024.0
    n2 = int(round(F2 / dx))
    xy2, Z2 = water_slab(F2)
    g2 = Grid(n2, F2, device=DEV)
    sb2 = SliceBuilder(g2, 300e3, species=(1, 8), bandlimit_absorption=False)
    lut_real(sb2, xy2, Z2)
    t2 = []
    for _ in range(3):
        t2.append(timed(lut_real, sb2, xy2, Z2))
    lut2_s = float(np.median(t2))
    dir2_s = dir_per_atom * len(Z2)

    load = os.getloadavg()
    res = dict(
        machine=f"{subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True).stdout.strip()}"
                f", {os.cpu_count()} cores, device {DEV}, torch {torch.__version__}"
                + (f", {args.threads} threads" if DEV == "cpu" else ""),
        load_average_at_end=[round(x, 1) for x in load], python=platform.python_version(),
        slab="2.5 A of water, 0.94 g/cm^3, O and H atoms; projected potential only (no absorptive term, "
             "no transmission or propagation)",
        direct=dict(r_cut_A=dr.rc, n_quadrature=args.n_q, note="per-atom quadrature along z on every pixel "
                    "within r_cut; timed on a random subset and scaled by atom count"),
        check=chk,
        cases=[dict(footprint_A=F, dx_A=dx, n=n, atoms=int(len(Z)), lookup_s=lut_s, realspace_table_s=tab_s,
                    direct_s=dir_s, direct_subset_atoms=int(len(Zs)), ratio=dir_s / lut_s),
               dict(footprint_A=F2, dx_A=dx, n=n2, atoms=int(len(Z2)), lookup_s=lut2_s,
                    realspace_table_s=tab_s / len(Z) * len(Z2), direct_s=dir2_s, ratio=dir2_s / lut2_s,
                    note="direct and real-space table scaled by atom count from the case above")],
        direct_us_per_atom=dir_per_atom * 1e6, realspace_table_us_per_atom=tab_s / len(Z) * 1e6,
        lookup_raw_s=t_lut, direct_subset_raw_s=t_dir, realspace_table_raw_s=t_tab)
    out = C.SLIDES / f"potential_cost_{DEV.split(':')[0]}.json"
    out.write_text(json.dumps(res, indent=1))
    print("wrote", out)
    print(json.dumps({k: v for k, v in res.items() if k in ("machine", "load_average_at_end", "cases",
                                                              "direct_us_per_atom",
                                                              "realspace_table_us_per_atom")}, indent=1))


if __name__ == "__main__":
    main()
