"""Minimum sample geometry for a +-60 deg tilt series, and its cost against the cell1000 benchmark.

    python tilt_numbers.py            # any Python with numpy; writes numbers.json next to this file

Geometry (side view, beam vertical, tilt axis normal to the page, lamella of thickness t tilted by theta).
  path through the lamella          t / cos(theta)
  lateral walk of one beam path     t tan(theta)              (entry to exit, in the lamella plane)
  CTF delocalization                R = lambda df q           (df the largest defocus in the field)
  field of view                     W (in the image), plus a margin R on each side
  lamella across the tilt axis      X = (W + 2R) / cos(theta_max) + t tan(theta_max)
  lamella along the tilt axis       Y = W + 2R
  simulation box with rotated atoms width B = W + 2R (the column of beam paths that reach the field, carved
                                    from the lamella), depth D = B tan(theta) + t / cos(theta) along the beam
The periodic multislice box can be exactly B wide: whatever wraps around the edge stays R away from the field.

Signal. Zero-loss fraction exp(-t / (L cos theta)); the shot noise power of one tilt, in contrast units, is
1 / (D_e <I>), so it grows as exp(t / (L cos theta)). L is fitted to the zero-loss intensity of the cell1000
rung 5 images (talk/beam_detection geometry.json, 10 mrad aperture).

Defocus gradient. Error of one defocus per tilt across the field, from the defocus errors measured on the
cell1000 exit waves by the beam session (effects_t*.json), averaged over the field as in its geometry.py.

Cost. Scaled from forward's HPC table (forward/hpc_times.json: the clean L40S pass of the benchmark with the bonding
correction, cell1000mip_rowc, NVIDIA L40S, 46 GB, nothing else on its GPU): all-in time per 2.5 A slice of one
absorptive multislice image = potential (lookup-table projected potentials of every element in the slice) + one
transmission + one wave of propagation + atom binning, at 4096^2 pixels and 2.47e5 atoms per slice, atoms already
made (42.8 ms; 34 s per 200 nm image). Making the
water on the CPU comes from cell1000m_rowc, the run that made it (the mip run read a water cache). We split it into atom work (binning, 16 ns per atom, plus the
B-spline deposit, 23 ns per atom: the potential stage of the same cell at 512^2 pixels on the same L40S, where the
atoms dominate, talk/sample_potential coarse_pixel_mip_timing) and grid work
(the rest, proportional to the number of pixels). Pixel counts include the 2/3 band limit of the benchmark.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
RUNS = DATA / "forward" / "runs"
BEAM = DATA / "talk" / "beam_detection"

# ---------------------------------------------------------------- setup (forward README, CONVENTIONS.md)
LAM = 12398.419843 / math.sqrt(300e3 * (2 * 510998.95 + 300e3))   # A, 300 kV
DF0 = 3.0e4                 # A, 3 um underfocus at the mid-plane, on the tilt axis
DZ = 2.5                    # A, slice
DOSE = 3.0                  # e/A^2 per tilt
W = 8000.0                  # A, field of view across (example: 800 nm)
TMAX = 60.0                 # deg
TILTS = np.arange(-60.0, 60.1, 3.0)          # 41 tilts, dose-symmetric scheme in 3 deg steps
BANDS = {"20A": (25.0, 20.0, 16.0), "7A": (8.75, 7.0, 5.6), "3A": (3.75, 3.0, 2.4)}   # low, centre, high (A)
L_RICE = 3220.0             # A, Rice et al., J Struct Biol 204:38 (2018), "objective scattering" at 300 kV
PIXELS = {"0.244": 1000.0 / 4096, "0.49": 1000.0 / 2048, "0.98": 1000.0 / 1024}   # A, benchmark and coarse grids
THICK = [1000.0, 2000.0, 4000.0]              # A, lamellae of 100, 200, 400 nm
BENCH_FOOT = 1000.0         # A, benchmark footprint


def sec(th):
    return 1.0 / np.cos(np.radians(th))


def tan(th):
    return np.tan(np.radians(th))


# ---------------------------------------------------------------- attenuation length from the benchmark images
def attenuation():
    g = json.loads((BEAM / "geometry.json").read_text())
    pts = {}
    for t, r in g["path60"].items():
        pts[float(t)] = r["mean_I_t"]
        pts[2 * float(t)] = r["mean_I_2t"]
    ts = np.array(sorted(pts))
    I = np.array([pts[t] for t in ts])
    m = ts >= 1000
    L = float(-np.sum(ts[m] ** 2) / np.sum(ts[m] * np.log(I[m])))     # least squares through the origin
    return L, {f"{t / 10:.0f}": float(pts[t]) for t in ts}


# ---------------------------------------------------------------- delocalization margin
def margin(t, band="3A", which=1):
    """R = lambda df q at the largest defocus in the field (far edge of the field, entrance surface)."""
    q = 1.0 / BANDS[band][which]
    R = 0.0
    for _ in range(5):
        dfmax = DF0 + (W / 2 + R) * tan(TMAX) + 0.5 * t * sec(TMAX)
        R = LAM * dfmax * q
    return float(R), float(dfmax)


# ---------------------------------------------------------------- one defocus per tilt (beam session data)
def field_mean(d, v, h):
    """Mean of P_err(delta) for delta uniform in [-h, h] (as talk/beam_detection/geometry.py)."""
    if h <= 0:
        return 0.0
    x = np.linspace(-h, h, 801)
    out = np.zeros_like(x)
    for sg in (1, -1):
        m = (np.sign(d) == sg) & (v > 0)
        ds, vs = np.abs(d[m]), v[m]
        o = np.argsort(ds)
        ds, vs = ds[o], vs[o]
        xm = np.sign(x) == sg
        ax = np.abs(x[xm])
        y = np.exp(np.interp(np.log(np.maximum(ax, 1e-9)), np.log(ds), np.log(vs)))
        small = ax < ds[0]
        y[small] = vs[0] * (ax[small] / ds[0]) ** 2
        out[xm] = y
    return float(np.mean(out))


def gradient(t):
    r = json.loads((BEAM / "effects" / f"effects_t{int(t)}.json").read_text())
    pc = r["P_count"]
    out = {"P_count": pc, "per_tilt": {}, "series_mean": {}, "h_pass": {}, "strip60_nm": {}}
    th = np.arange(0, 60.1, 1.0)
    for b in BANDS:
        items = sorted((float(k), v[b]) for k, v in r["defocus_error"].items())
        d = np.array([a for a, _ in items])
        v = np.array([c for _, c in items])
        per = np.array([field_mean(d, v, 0.5 * W * tan(a)) / pc for a in th])
        out["per_tilt"][b] = per.tolist()
        out["series_mean"][b] = float(np.mean([per[int(abs(a))] for a in TILTS]))
        hs = np.geomspace(5, 9000, 400)
        e = np.array([field_mean(d, v, h) / pc for h in hs])
        hp = float(np.exp(np.interp(np.log(0.1), np.log(e), np.log(hs))))   # error = 10% of shot noise
        out["h_pass"][b] = hp
        out["strip60_nm"][b] = 2 * hp / tan(60.0) / 10
    out["tilts"] = th.tolist()
    return out


# ---------------------------------------------------------------- cost model (L40S, cost.json)
def cost_model():
    """Forward's HPC table (forward/hpc_times.json, from the clean cell1000mip_rowc pass on one L40S): all-in time per
    4096^2 slice of one absorptive multislice image (potential, one transmission, one propagation, atom binning).
    Split into atom work (binning, plus the potential at 512^2 pixels on the same L40S, where atoms dominate) and
    grid work (the rest, proportional to pixels)."""
    h = json.loads((REPO / "forward" / "hpc_times.json").read_text())
    ps = h["per_slice"]
    c = json.loads((RUNS / "cell1000mip_rowc" / "cost.json").read_text())[0]
    c_water = json.loads((RUNS / "cell1000m_rowc" / "cost.json").read_text())[0]      # made the water
    atoms = float(c["atoms"])
    nsl = 3200
    co = json.loads((DATA / "talk" / "sample_potential" / "mallard_runs" / "coarse_pixel_mip_timing" /
                     "timing_512_1.json").read_text())
    assert co["gpu_name"] == "NVIDIA L40S" and co["atoms"] == int(c["atoms"])
    dep = co["stages_s"]["potential"] / co["atoms"] + ps["binning_ns_per_atom"] * 1e-9   # s per atom, L40S
    per_slice = ps["all_in_ms"] / 1e3
    atoms_per_slice = atoms / nsl
    grid = per_slice - dep * atoms_per_slice
    return {"machine": h["machine"], "source": "forward/hpc_times.json per_slice (forward commit 9efa281)",
            "model": "absorptive multislice, lookup-table projected potentials, 2.5 A slices, atoms already made",
            "per_slice_s_4096": per_slice, "potential_s": ps["potential_ms_per_slice"] / 1e3,
            "transmission_s": ps["transmission_ms_per_slice"] / 1e3,
            "propagation_s": ps["propagation_ms_per_slice"] / 1e3,
            "deposit_s_per_atom": dep,
            "deposit_source": "L40S: coarse_pixel_mip_timing/timing_512_1.json potential / atoms, plus forward's "
                              "binning per atom",
            "grid_s_per_slice_4096": grid, "atoms_per_slice": atoms_per_slice,
            "atom_density_A3": atoms / (BENCH_FOOT ** 2 * 8000.0),
            "water_cpu_s_per_atom": (c_water["wall_s"] - sum(c_water["timings_s"].values())) / atoms,
            "peak_GB_25nm_one_lamella": 5.7}       # forward README: 25 nm lamella alone on the L40S


def tilt_time(cm, npix, slices, natoms):
    return cm["grid_s_per_slice_4096"] * (npix / 4096 ** 2) * slices + cm["deposit_s_per_atom"] * natoms


def fft_size(n):
    """Next size with factors 2, 3, 5, 7 only."""
    n = int(math.ceil(n))
    while True:
        m = n
        for p in (2, 3, 5, 7):
            while m % p == 0:
                m //= p
        if m == 1:
            return n
        n += 1


def main():
    L, zl = attenuation()
    out = {"lambda_A": LAM, "W_A": W, "theta_max": TMAX, "n_tilts": len(TILTS), "L_A": L, "L_rice_A": L_RICE,
           "zero_loss_measured": zl}
    # delocalization at 3 um (band centres) and at the largest defocus
    out["R_3um_nm"] = {b: LAM * DF0 / BANDS[b][1] / 10 for b in BANDS}
    out["R_aperture_3um_nm"] = 0.010 * DF0 / 10
    out["defocus_range_60_um"] = [(DF0 - W / 2 * tan(60)) / 1e4, (DF0 + W / 2 * tan(60)) / 1e4]
    out["mean_path_factor"] = float(np.mean(sec(TILTS)))
    cm = cost_model()
    out["cost_model"] = cm
    bench = {"pixels": 4096, "slices": 800, "atoms": 2000 * BENCH_FOOT ** 2 * cm["atom_density_A3"]}
    bench["time_s"] = tilt_time(cm, 4096 ** 2, 800, bench["atoms"])
    out["benchmark_200nm"] = bench
    # check against the separate L40S runs of the same cell at 0.244 and 0.98 A (rung 4: one wave, binning included)
    tdir = DATA / "talk" / "sample_potential" / "mallard_runs" / "coarse_pixel_mip_timing"
    chk = {}
    for npx, f in ((4096, "timing_4096_1.json"), (1024, "timing_1024_1.json")):
        tj = json.loads((tdir / f).read_text())
        st = tj["stages_s"]
        meas = st["scene_bin"] + st["potential"] + st["transmission"] + st["multislice"]
        chk[str(npx)] = {"measured_s": meas, "measured_no_binning_s": meas - st["scene_bin"],
                         "model_s": tilt_time(cm, npx ** 2, tj["slices"], tj["atoms"])}
    chk["ratio_measured"] = chk["4096"]["measured_s"] / chk["1024"]["measured_s"]
    chk["ratio_measured_no_binning"] = chk["4096"]["measured_no_binning_s"] / chk["1024"]["measured_no_binning_s"]
    tot = {npx: np.mean([json.loads((tdir / f"timing_{npx}_{r}.json").read_text())["total_s"] for r in (1, 2)])
           for npx in (4096, 1024)}                     # both repeats, as on the coarse-pixel slide (no binning)
    chk["ratio_coarse_pixel_slide"] = float(tot[4096] / tot[1024])
    chk["ratio_model"] = chk["4096"]["model_s"] / chk["1024"]["model_s"]
    out["cost_model_check_cell_3200_slices"] = chk
    # ice in this model at Rice's slit and about the Krios 100 um aperture (talk/physics_ladder/aperture_loss_vs_angle.py:
    # first-Born loss outside 14 mrad for ice at 0.94 g/cm^3 with the scene's water S(q), combined with Rice's
    # inelastic mean free path L_in = 435 +- 30 nm for a 20 eV slit; Rice et al. 2018, J Struct Biol 204:38, 322 nm)
    ap = json.loads((Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder/"
                     "aperture_loss_vs_angle.json").read_text())
    k = ap["theta_mrad"].index(14.0)
    l_out = ap["L_out_nm_interference"][k]
    both = lambda l_in: 1 / (1 / l_in + 1 / l_out)
    out["L_ice_14mrad_20eV"] = {"nm": both(435.0), "range_nm": [both(405.0), both(465.0)], "L_out_nm": l_out,
                                "L_in_nm": [435.0, 30.0], "theta_mrad": 14.0, "measured_nm": 322.0,
                                "source": "talk/physics_ladder/aperture_loss_vs_angle.py (json in "
                                          "Talks/2026_CZI_cryoET/physics_ladder); Rice et al. 2018"}
    # the slice-convergence slide's L40S time, for comparison (talk/physics_ladder/slice_cost_dz.py: water alone, O and H,
    # multislice with the band-limit term but no zero-loss absorption, one slice timed in a loop, 1024 A at 0.25 A)
    sc = json.loads((DATA / "talk" / "physics_ladder" / "slice_cost_dz_F1024.json").read_text())
    r25 = [r for r in sc if r["kind"] == "dz" and r["dz"] == 2.5][0]
    out["water_only_slice_cost"] = {"ms_per_slice": r25["ms_per_slice"], "s_200nm": r25["s_800nm"] / 4,
                                    "potential_ms": r25["potential"], "transmission_ms": r25["transmission"],
                                    "wave_step_ms": r25["wave_step"], "gpu": r25["gpu"]}
    out["lamellae"] = {}
    for t in THICK:
        R, dfmax = margin(t)
        B = W + 2 * R
        X = B * sec(TMAX) + t * tan(TMAX)
        Y = B
        D = {a: B * tan(abs(a)) + t * sec(a) for a in TILTS}
        row = {"t_nm": t / 10, "R_nm": R / 10, "dfmax_um": dfmax / 1e4, "B_nm": B / 10, "X_nm": X / 10, "Y_nm": Y / 10,
               "walk60_nm": t * tan(60) / 10, "path60_nm": t * sec(60) / 10,
               "footprint60_nm": B * sec(60) / 10,
               "D0_nm": D[0.0] / 10, "D60_nm": D[60.0] / 10,
               "slices0": D[0.0] / DZ, "slices60": D[60.0] / DZ,
               "slices_series": float(sum(D[a] for a in TILTS) / DZ),
               "slices_series_untilted": len(TILTS) * t / DZ,
               "atoms_sample": X * Y * t * cm["atom_density_A3"],
               "atoms_tilt0": B * B * t * cm["atom_density_A3"],
               "atoms_tilt60": B * B * t * sec(60) * cm["atom_density_A3"],
               "atoms_series": float(sum(B * B * t * sec(a) for a in TILTS) * cm["atom_density_A3"]),
               "zero_loss_0": math.exp(-t / L), "zero_loss_60": math.exp(-t * sec(60) / L),
               "zero_loss_0_rice": math.exp(-t / L_RICE), "zero_loss_60_rice": math.exp(-t * sec(60) / L_RICE),
               "shot_noise_power_60_over_0": math.exp(t / L * (sec(60) - 1)),
               "pix": {}}
        row["water_cpu_h"] = row["atoms_sample"] * cm["water_cpu_s_per_atom"] / 3600
        row["atoms_sample_over_bench"] = row["atoms_sample"] / (t * BENCH_FOOT ** 2 * cm["atom_density_A3"])
        for k, dx in PIXELS.items():
            n = fft_size(B / dx)
            npix = n * n
            t0 = tilt_time(cm, npix, D[0.0] / DZ, row["atoms_tilt0"])
            t60 = tilt_time(cm, npix, D[60.0] / DZ, row["atoms_tilt60"])
            ser = sum(tilt_time(cm, npix, D[a] / DZ, B * B * t * sec(a) * cm["atom_density_A3"]) for a in TILTS)
            row["pix"][k] = {"dx_A": dx, "n": n, "wave_GB": npix * 8 / 1e9,
                             "engine_GB": cm["peak_GB_25nm_one_lamella"] * npix / 4096 ** 2,
                             "tilt0_s": t0, "tilt60_s": t60, "series_h": ser / 3600,
                             "series_over_bench_tilt": ser / bench["time_s"]}
        out["lamellae"][f"{t / 10:.0f}"] = row
    # untested alternative, for the notes only: tilt the beam with slices along the lamella
    for t in THICK:
        r = out["lamellae"][f"{t / 10:.0f}"]
        r["slices_ratio_rotate_vs_lamella_slices"] = r["slices_series"] / r["slices_series_untilted"]
    out["gradient_200nm_800nm_field"] = gradient(2000.0)
    out["gradient_400nm_800nm_field"] = gradient(4000.0)
    path = {}
    g = json.loads((BEAM / "geometry.json").read_text())
    for t, r in g["path60"].items():
        path[f"{float(t) / 10:.0f}"] = {b: r[b] for b in BANDS}
    out["longer_path_60"] = path       # error / shot noise of a twin that keeps the untilted path, at 60 deg
    # what the main slide quotes, for other slides (recommendations): one 41-tilt series of an 800 nm field
    L2 = out["lamellae"]["200"]
    out["headline"] = {
        "what": "41 tilts, +-60 deg, 800 nm field, 200 nm lamella",
        "model": "absorptive multislice, lookup-table projected potentials, 2.5 A slices, atoms already made",
        "gpu": "NVIDIA L40S, 46 GB; times are GPU hours, scaled from the cell1000mip_rowc pass (expect +-2x)",
        "lamella_um": [L2["X_nm"] / 1000, L2["Y_nm"] / 1000], "atoms": L2["atoms_sample"],
        "pixel_0.98A": {"slide_label": "1 Å pixels", "series_h": L2["pix"]["0.98"]["series_h"], "memory_GB": L2["pix"]["0.98"]["engine_GB"],
                        "bands": "20 and 7 A (not 3 A)", "fits_one_L40S": True},
        "pixel_0.244A": {"slide_label": "0.25 Å pixels", "series_h": L2["pix"]["0.244"]["series_h"], "memory_GB": L2["pix"]["0.244"]["engine_GB"],
                         "bands": "all three", "fits_one_L40S": False,
                         "L40S_needed": math.ceil(L2["pix"]["0.244"]["engine_GB"] / 46), "else": "tiles of the field"},
        "benchmark_image_s": out["benchmark_200nm"]["time_s"],
    }
    (HERE / "numbers.json").write_text(json.dumps(out, indent=1))
    # ---- summary
    print(f"lambda {LAM:.5f} A, L = {L / 10:.0f} nm (Rice {L_RICE / 10:.0f}), mean path over series {out['mean_path_factor']:.3f}")
    print("R at 3 um (nm):", {b: round(v, 1) for b, v in out["R_3um_nm"].items()}, " defocus at 60 deg:", out["defocus_range_60_um"])
    print(f"cost model: {cm['per_slice_s_4096'] * 1e3:.1f} ms per 4096^2 slice; grid {cm['grid_s_per_slice_4096'] * 1e3:.1f} ms, "
          f"deposit {cm['deposit_s_per_atom'] * 1e9:.1f} ns/atom; water {cm['water_cpu_s_per_atom'] * 1e9:.0f} ns/atom CPU; "
          f"benchmark 200 nm {bench['time_s']:.1f} s")
    for k, r in out["lamellae"].items():
        print(f"\n{k} nm: R {r['R_nm']:.1f} nm (df max {r['dfmax_um']:.2f} um), X {r['X_nm']:.0f} nm, Y {r['Y_nm']:.0f} nm, "
              f"walk60 {r['walk60_nm']:.0f}, box depth 0/60: {r['D0_nm']:.0f}/{r['D60_nm']:.0f} nm, slices {r['slices0']:.0f}/{r['slices60']:.0f}, "
              f"series slices {r['slices_series']:.0f} ({r['slices_ratio_rotate_vs_lamella_slices']:.2f}x of t/dz)")
        print(f"   atoms sample {r['atoms_sample']:.3g} ({r['atoms_sample_over_bench']:.0f}x bench), per tilt {r['atoms_tilt0']:.3g}/{r['atoms_tilt60']:.3g}, "
              f"water {r['water_cpu_h']:.1f} h CPU; zero loss {r['zero_loss_0']:.3f} -> {r['zero_loss_60']:.3f} "
              f"(Rice {r['zero_loss_0_rice']:.3f} -> {r['zero_loss_60_rice']:.3f}); shot noise power x{r['shot_noise_power_60_over_0']:.2f}")
        for p, v in r["pix"].items():
            print(f"   {p} A: n {v['n']}, wave {v['wave_GB']:.2f} GB, engine {v['engine_GB']:.0f} GB, tilt 0 {v['tilt0_s'] / 60:.1f} min, "
                  f"60 {v['tilt60_s'] / 60:.1f} min, series {v['series_h']:.1f} h ({v['series_over_bench_tilt']:.0f}x one bench image)")
    for t in ("200", "400"):
        gg = out[f"gradient_{t}nm_800nm_field"]
        print(f"gradient {t} nm, 800 nm field: series mean", {b: round(v, 3) for b, v in gg["series_mean"].items()},
              " at 60:", {b: round(gg['per_tilt'][b][60], 3) for b in BANDS},
              " pass half-range (nm):", {b: round(v / 10, 1) for b, v in gg["h_pass"].items()},
              " strip at 60 (nm):", {b: round(v, 1) for b, v in gg["strip60_nm"].items()})
    print("longer path at 60 deg, error / shot noise:", {k: {b: round(x, 2) for b, x in v.items()} for k, v in path.items()})


if __name__ == "__main__":
    main()
