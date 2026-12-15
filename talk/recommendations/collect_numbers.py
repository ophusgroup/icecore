"""Collect every number the opening and roadmap slides use, with its source, into numbers.json.

    ~/data/icecore/forward/bin/py collect_numbers.py [--grid TAG] [--cost TAG]

Numbers computed here come from the forward runs under $ICECORE_DATA/forward/runs:
  cost.json of the cost tag (time split of one benchmark pass), grid.json and analysis.npz of the grid tag
  (error / shot noise of one 3 e/A^2 tilt per rung, band and thickness; error spectra at 200 nm; zero-loss
  intensity and its attenuation length), cost_mac/cost_table.json (time per image of each rung, M3 Max), and the
  protein piece's 20S spectra under $ICECORE_DATA/talk/protein (error / shot noise of each representation).
Bands: 20 A (16-25 A), 7 A (5.6-8.75 A), 3 A (2.4-3.75 A). Pass line (proposal): 10% of the shot noise power.
Numbers taken from the other slide pieces are copied in SOURCED with the file that states them.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
try:                                                   # the forward package's bands (CONVENTIONS.md, 13 Dec)
    from icefwd.metrics import BANDS as _FB, band_mean
    BANDS = {k: _FB[k] for k in ("20A", "7A", "3A")}
except (ImportError, KeyError):
    BANDS = {"20A": (1 / 25.0, 1 / 16.0), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}

    def band_mean(y, centers, lo, hi):
        m = (centers >= lo) & (centers < hi)
        return float(np.mean(y[m]))
PASS = 0.1                                             # proposed pass line: 10% of the shot noise power of one tilt
PROTEIN = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/protein"

RUNS = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "forward/runs"
HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore"))
TALK = "talk"

# Numbers stated by the other pieces. Each entry: value(s), what it is, where it is stated.
SOURCED = {
    "water_gen_s_per_slice": dict(value=0.57, what="making explicit water, s per 2.5 A slice at 4096^2 (busy Mac)",
                                  src="forward/README.md, Running on another machine"),
    "continuum_mask_s_per_slice": dict(value=0.51, what="continuum-water mask raster, s per slice (as coded)",
                                       src="talk/water/README.md; water slide"),
    "continuum_nmax_4A": dict(value={"100": 1900, "200": 360, "800": 77},
                              what="systematic contrast error of continuum water, N_max near 4 A",
                              src="talk/water/README.md line 31"),
    "continuum_random_frac_4A": dict(value=[0.09, 0.33], what="solvent noise left out by continuum water, "
                                     "fraction of one tilt's noise near 4 A (random)", src="talk/water/README.md"),
    "continuum_random_frac_20A": dict(value=[0.04, 0.20], what="same near 20 A", src="talk/water/README.md"),
    "continuum_transmission_800": dict(value=0.44, what="continuum water transmits 44% too much at 800 nm",
                                       src="water slide notes"),
    "ua_water_random_frac_100nm": dict(value=0.014, what="united-atom water adds 1.4% to the noise of one tilt "
                                       "at 100 nm near 4 A", src="talk/water/README.md"),
    "gauss_field_transmission": dict(value=0.001, what="Gaussian slice field vs explicit water, transmission "
                                     "inside 10 mrad, 25-200 nm, 128 A box", src="talk/water/README.md line 35"),
    "gauss_field_solvent_4A": dict(value=[0.02, 0.04], what="same, solvent noise near 4 A with neighbour-slice "
                                   "correlation", src="talk/water/README.md line 35"),
    "beam_v1_20A_200nm": dict(value={"magnification_0.5pct": 3.1, "ctf_left_out": 1.6, "path_at_60deg": 0.65,
                                     "defocus_gradient": 0.33},
                              what="error / counting noise of one tilt near 20 A, 200 nm",
                              src="talk/beam_detection/README.md; beam-detection notes"),
    "beam_cost_each_lt": dict(value=0.01, what="each beam/detection effect costs under 1% of a 200 nm run",
                              src="talk/beam_detection/README.md line 58"),
    "tilt_path_extra": dict(value=0.28, what="longer path over +-60 deg costs 1.28x the slices",
                            src="talk/beam_detection/README.md line 58"),
    "defocus_for_one_tilt_noise": dict(value={"20A_um": 0.5, "4A_nm": 40}, what="defocus error equal to the "
                                       "noise of one tilt", src="beam-detection notes"),
    "illumination_angle": dict(value={"measured_urad": 2, "simulators_urad": [30, 100], "cut_4A": [0.40, 0.99]},
                               what="illumination angle measured (Glaeser 2021) vs simulator values, and the cut "
                               "in 4 A transfer the simulator values cause", src="beam_detection slide"),
    "lamella_tilt": dict(value={"halves_4A_mrad": 5, "zero_4A_mrad": 8, "thickness_nm": 100},
                         what="lamella tilt during one tilt: 5 mrad halves the 4 A amplitude at the faces of a "
                         "100 nm lamella, 8 mrad removes it; no measurement for lamellae",
                         src="talk/motion/magnitudes.md line 22; motion slide"),
    "water_motion": dict(value={"per_tilt_rms_A": 1.8, "series_rms_A": 11, "solvent_power_4A": 0.67},
                         what="water moves 1.8 A rms per 3 e/A^2 tilt, 11 A over 120 e/A^2; solvent noise power "
                         "near 4 A in a 10-frame sum is 0.67 of static water", src="motion slide"),
    "frames_cost": dict(value=2.9, what="one tilt in 10 frames costs 2.9x a static 100 nm image",
                        src="motion slide 3"),
    "imfp_nm": dict(value={"15eV": 395, "20eV": 435, "20eV_sd": 30},
                    what="inelastic mean free path L_in of vitreous ice, 300 kV, by energy-filter slit (Rice et al. "
                    "2018, J Struct Biol 204:38); Yonekura 2006 about 400 nm. The 314 to 317 nm values in use "
                    "(Peet 2019, Parakeet, Malis at 10 mrad) are total attenuation, not L_in; 314 nm is not a "
                    "Dickerson 2022 measurement", src="talk/deck/LITERATURE.md"),
    "attenuation_length_rice_nm": dict(value=322, what="total zero-loss attenuation length L, 20 eV slit, 100 um "
                                       "objective aperture (about 14 mrad on a Krios), Rice et al. 2018",
                                       src="talk/deck/LITERATURE.md"),
    "attenuation_length_10mrad_nm": dict(value={"20eV": 315, "15eV": 294},
                                         what="L expected at 10 mrad (calc in the literature check)",
                                         src="talk/deck/LITERATURE.md"),
    "aperture_mrad": dict(value={"70um": 10.0, "100um": 14.3}, what="objective aperture semi-angle on a Krios "
                          "(f about 3.5 mm); 100 um is the usual default; the benchmark's 10 mrad is the 70 um "
                          "aperture", src="talk/deck/LITERATURE.md"),
    "ua_build_l40s": dict(value=round(28.7 / 33.5, 2), ms_per_slice={"explicit_H": 33.5, "united_atoms": 28.7},
                          what="united atoms against explicit H, time per slice of the whole lamella on the L40S: "
                          "explicit H costs about 17% more (estimate from two runs: water potential 7.9 against "
                          "3.3 ms, proteins and RNA 16.4 against 16.2 ms, plus a 9.2 ms multislice step); Mac GPU 1%",
                          src="talk/sample_potential/build_slides.py, slide 10 notes (hydrogen_study_mip)"),
    "mip": dict(value={"ours_V": 4.87, "measured_V": 4.48, "sigma_V": 0.19},
                what="mean inner potential of liquid water, isolated atoms vs Yesibolati 2020",
                src="golden tests slide"),
    "mip_measured": dict(value={"liquid_water_V": 4.48, "liquid_water_year": 2020, "vitreous_ice_V": 3.5,
                                "vitreous_ice_sd_V": 1.2, "vitreous_ice_year": 1998, "protein": None},
                         what="measured mean inner potentials: liquid water (Yesibolati et al. 2020), vitreous ice "
                         "(Harscher and Lichte 1998, holography with latex spheres), none for protein",
                         src="talk/mip/literature.md; talk/mip/build_slide.py"),
    "attenuation_length_model_14mrad_nm": None,               # filled by ice_L_14mrad() from the ladder's JSON
    "benchmark_slit_eV": dict(value=15, what="energy slit of the benchmark: L_in = 395 nm (forward/icefwd/"
                              "potential.py mean_free_path_A 3950)", src="forward/icefwd/potential.py"),
    "absorptive_contrast_change": None,                       # filled by absorptive_change() from the grid
    "public_reference_size": dict(value={"inputs_MB": 70, "outputs_GB_per_row_seed": 3.5},
                                  what="scene inputs regenerated from code and seed; reference images and exit "
                                  "waves per representation and seed, float32", src="golden tests slide notes"),
    "l40s_full_pass_min": dict(value={"own_water": 15, "copied_water": 5, "mac": 45},
                               what="row (c) full pass estimate on one L40S (not yet run), and on the busy Mac",
                               src="forward/README.md, Running on another machine"),
    "water_lattice": dict(value={"amplitude": 0.0013, "x_diffuse_25nm": 30},
                          what="residual water lattice caught by tests", src="golden tests backup slide"),
    "inelastic_dose_800": dict(value=7.6, what="zero-loss attenuation raises shot-noise power 7.6x at 800 nm",
                               src="physics ladder slide 7 (inelastic backup)"),
    "slit_leak_nmax_4A": dict(value={"25": 220000, "100": 5500, "800": 250},
                              what="20 eV slit leak (7.5-10 eV losses) vs our 15 eV model, N_max near 4 A",
                              src="physics-ladder notes (inelastic_leak.py)"),
    "unfiltered_loss_frac_800": dict(value=0.87, what="fraction of electrons inside the aperture that lost energy "
                                     "at 800 nm (no filter)", src="physics ladder inelastic backup notes"),
    "depth_zero_4A_nm": dict(value=163, what="first zero of the depth envelope sinc(lambda q^2 t/2) at 4 A",
                             src="physics ladder strong phase backup"),
}


def nmax_rows(grid):
    shot = np.array(grid["shot_psd"])
    out = {}
    for key, cell in grid["cells"].items():
        out[key] = {}
        for band in ("20A", "4A"):
            err = cell.get(band, {}).get("error")
            if err:
                out[key][band] = [float(s / e) if e else None for s, e in zip(shot, err)]
                out[key][band + "_tmax_nm"] = cell[band]["t_max_nm"]
    return out


def pass_thickness(t_nm, ratio, line=PASS):
    """Largest thickness before error / shot noise first rises above the line (log-log interpolation)."""
    for i in range(len(t_nm)):
        if ratio[i] > line:
            if i == 0:
                return None
            x0, x1 = math.log(t_nm[i - 1]), math.log(t_nm[i])
            y0, y1 = math.log(ratio[i - 1]), math.log(ratio[i])
            return float(math.exp(x0 + (math.log(line) - y0) * (x1 - x0) / (y1 - y0)))
    return float(t_nm[-1])


def band_errors(grid, A, th_A, t_nm):
    """error / shot noise of one tilt in each band, per rung of row (c), from grid.json (the numbers the
    Tradeoffs grid uses); checked against the seed-1 spectra in analysis.npz (agree to a few %).
    Keys r1, r2, r3 are rungs 1-3 and r4 is multislice without the zero-loss term (grid column 4), all
    against the reference, inelastic multislice."""
    shot = np.array(grid["shot_psd"])
    q = A["q"]
    out = {}
    for r, col in ((1, "c1"), (2, "c2"), (3, "c3"), (4, "c4")):
        out[f"r{r}"] = {}
        for b, (lo, hi) in BANDS.items():
            v = [float(e / sh) for e, sh in zip(grid["cells"][col][b]["error"], shot)]
            ra = 5 if r == 4 else r                    # analysis.npz names multislice-vs-reference r5
            chk = [band_mean(A[f"psd_err_r{ra}_{t}"], q, lo, hi) / float(A[f"shot_{t}"]) for t in th_A]
            dev = max(abs(x / y - 1) for x, y in zip(v, chk))
            assert dev < 0.1, (r, b, dev)
            out[f"r{r}"][b] = v
            out[f"r{r}"][b + "_pass_nm"] = pass_thickness(t_nm, v)
    return out


def protein_bands():
    """20S proteasome alone, error / shot noise of one tilt through 100 nm, from the protein piece's spectra."""
    box = PROTEIN / "box_proteasome_20S_n1024_L256_errors.npz"
    if not box.exists():
        return {}
    E = np.load(box, allow_pickle=True)
    S = np.load(PROTEIN / "box_proteasome_20S_n1024_L256_stamps_errors.npz", allow_pickle=True)
    out = {"noise_thickness_nm": float(E["t"]) / 10, "src": str(box)}
    def bands_of(F, k):                                 # the protein piece's own band values when it stores them
        return {b: float(F[f"band{b}_{k}"]) if f"band{b}_{k}" in F.files
                else band_mean(F[f"ratio_{k}"], F["q"], lo, hi) for b, (lo, hi) in BANDS.items()}
    for k in ("ua", "map3", "beads"):
        out[k] = bands_of(E, k)
    out["stamp2"] = bands_of(S, "stamp2")
    nj = PROTEIN / "numbers.json"
    if nj.exists():
        J = json.loads(nj.read_text())
        R, St = J["rep"], J["stamp"]
        out["map3_time"] = {"make": R["make_map3"], "build": R["build_map3"],
                            "src": "protein numbers.json (timing_split.py: 20S alone, 73 slices of 1024^2 at 0.25 A, "
                                   "M3 Max CPU); protein slide 14"}
        out["build_vs_all_atoms"] = {"ua": R["build_ua"], "beads": R["build_beads"],
                                     "ua_lamella_mac_gpu": R["build_ua_lam"], "beads_lamella_l40s": R["build_beads_lam"],
                                     "ms_slice_all_atoms": R["ms_slice_ex"], "ms_slice_ua": R["ms_slice_ua"],
                                     "src": "protein numbers.json (v06): ua and beads = 20S alone, 73 slices of "
                                     "1024^2, M3 Max CPU, best of 5, the machine of protein slide 14; whole lamella: "
                                     "united atoms 82.3 against 83.3 ms per slice (Mac GPU), beads 261 against 67 s "
                                     "(L40S)"}
        L4 = R.get("l40s", {}).get("build_ms")
        if L4:
            out["build_l40s_ms"] = {"all": L4["all"], "ua": L4["ua"], "map3": L4["map3"], "beads": L4["beads"],
                                    "src": "protein numbers.json rep.l40s (protein commit 2c95b4e): one 20S proteasome "
                                           "on one L40S, estimates from forward's HPC table (29 ms per 2.5 A slice of "
                                           "the 4096^2 field, 16 ns per atom binning)"}
        # stamps: worst of the beam directions, 3 A band; for 100 copies the larger of the 20S and ribosome counts,
        # as on the protein slide
        out["stamps_3A"] = {"n_directions": St["n_orient_20S"],
                            "avg100": max(St["Kmax_3A_N100_20S"], St["Kmax_3A_N100_ribo"]),
                            "avg10000_20S": St["Kmax_3A_N10000_20S"], "avg10000_ribo": St["Kmax_3A_N10000_ribo"],
                            "copy_ms_per_stamp": St["copy1_ms"], "atoms_deposit_ms": St["atoms_deposit_ms"],
                            "src": "protein numbers.json 'stamp' (orient_sweep.py, fig_stamp.py; laptop CPU timing)"}
    return out


def water_numbers():
    """Continuum water's solvent noise left out (water piece) and the water timing on the L40S (slide 22)."""
    out = {}
    cs = DATA / "talk/water/continuum_summary.json"
    if cs.exists():
        C = json.loads(cs.read_text())
        out["continuum_solvent_max"] = C["solvent_max"]
        out["continuum_src"] = f"{cs} ({C['rowb']} against {C['rowc']})"
    tw = DATA / "talk/water/time_water.json"
    if tw.exists():
        W = json.loads(tw.read_text())
        ps = W["per_slice_s"]
        out["time"] = {"make_ms": 1e3 * W["make_s_per_slice"], "explicit_ms": 1e3 * ps["explicit"],
                       "surrogate_ms": 1e3 * ps["surrogate"], "step_ms": 1e3 * ps["step"],
                       "cpu_threads": W["cpu_threads"], "gpu": W["device"],
                       "src": f"{tw}: per 2.5 A slice of pure water, 1000 x 1000 A at 4096^2; making the water on "
                              "CPU threads, potential and Gaussian field draw on the GPU (water piece slide 2)"}
    return out


def ice_L_14mrad():
    """L of pure ice at Rice's 14 mrad and 20 eV: 1/L = 1/L_in + 1/L_out, L_out from the physics ladder's
    aperture_loss_vs_angle.py (ice at 0.94 g/cm^3 with the scene's water S(q))."""
    f = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder/aperture_loss_vs_angle.json"
    J = json.loads(f.read_text())
    i = J["theta_mrad"].index(14.0)
    L_in, L_out = 435.0, J["L_out_nm_interference"][i]
    L = 1 / (1 / L_in + 1 / L_out)
    return dict(value=L, L_in_nm=L_in, L_out_nm=L_out, above_rice=L / 322.0 - 1,
                what=f"L of pure ice in this model at 14 mrad (100 um aperture) and 20 eV: L_in {L_in:.0f} nm, "
                     f"L_out {L_out:.0f} nm (ice 0.94 g/cm^3, scene's water S(q)) give {L:.1f} nm, "
                     f"{100 * (L / 322 - 1):.1f}% above Rice's 322 nm",
                src=f"{f} (talk/physics_ladder/aperture_loss_vs_angle.py); talk/deck/LITERATURE.md")


SOURCED["attenuation_length_model_14mrad_nm"] = ice_L_14mrad()


def absorptive_change(bands, t):
    """Leaving the absorptive term out (multislice against absorptive multislice), error / shot noise of one tilt,
    largest band. Uses band_errors(), which divides forward's error power by its shot_psd; the grid's "error" field
    (and the ladder summary's ratio_*, copied from it) is error power before that division."""
    per_t = [max(bands["r4"][b][i] for b in BANDS) for i in range(len(t))]
    return dict(value=max(per_t), at_200nm=per_t[t.index(200.0)], t_max_nm=t[-1],
                what="leaving the absorptive term out changes the contrast by this much of the shot noise of one tilt "
                     f"(largest band; {t[0]:.0f} to {t[-1]:.0f} nm); the term sets the zero-loss dose",
                src="forward grid.json, cells c4 error / shot_psd (err_over_shot r4)")


def hpc_times():
    """Forward's L40S time table (forward/hpc_times.json): one 200 nm image of the benchmark cell, atoms made."""
    f = HERE.parents[1] / "forward/hpc_times.json"
    if not f.exists():
        return {}
    J = json.loads(f.read_text())
    R = J["rungs"]
    keys = ["1 weak phase", "2 strong phase", "3 single scattering", "4 multislice", "5 absorptive multislice"]
    out = {"200": {f"rung{i + 1}_s": R[k]["l40s_s"] for i, k in enumerate(keys)},
           "label": {f"rung{i + 1}": R[k]["label"] for i, k in enumerate(keys)},
           "stages_200nm_rung5": J["stages_200nm_rung5"], "ms_per_slice_rung5": J["per_slice"]["all_in_ms"],
           "water_200nm_s": J["water"]["l40s_s_200nm"], "scene_s": J["scene"]["s"],
           "full_pass": J["full_pass"], "explicit_h_more_pct": J["explicit_h_vs_united_atom"]["l40s_more_pct"],
           "mac_over_l40s": J["mac_over_l40s_rung5"], "machine": J["machine"], "image": J["image"],
           "src": f"{f} (forward commit 9efa281): rungs 1 to 4 are estimates (Mac time / 3.2, good to about 2x); "
                  "rung 5 derived from L40S stage times"}
    return out


def tilt_series_cost():
    """Cost of the recommended model for one tilt series, from the tilt piece (talk/tilt_geometry/numbers.json)."""
    tn = HERE.parent / "tilt_geometry/numbers.json"
    if not tn.exists():
        return {}
    J = json.loads(tn.read_text())
    lam = J["lamellae"]["200"]
    pix = {k: {"series_h": v["series_h"], "engine_GB": v["engine_GB"]} for k, v in lam["pix"].items()}
    gpu_GB = float(J["cost_model"]["machine"].split("(")[1].split(" GB")[0])
    return {"n_tilts": J["n_tilts"], "theta_max_deg": J["theta_max"], "field_nm": J["W_A"] / 10, "t_nm": 200.0,
            "pix": pix, "water_cpu_h": lam["water_cpu_h"], "gpu_GB": gpu_GB, "machine": J["cost_model"]["machine"],
            "model": J["cost_model"]["model"],
            "src": f"{tn} (tilt_numbers.py): potential, transmission and propagation on one L40S, atoms already made; "
                   "making the water on CPU counted apart"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default=None, help="run tag holding grid.json and analysis.npz (default: "
                    "cell1000mip_rowc, the rerun with the bonding correction, ICEFWD_BONDING=all; else the "
                    "isolated-atom cell1000m_rowc; else the provisional cell1000s_rowc)")
    ap.add_argument("--cost", default=None, help="run tag holding cost.json (default: cell1000m_rowc, the clean "
                    "L40S pass, else cell1000s_rowc, a Mac pass that shared the GPU)")
    a = ap.parse_args()
    if a.cost is None:
        a.cost = next(t for t in ("cell1000m_rowc", "cell1000s_rowc") if (RUNS / t / "cost.json").exists())
    if a.grid is None:
        a.grid = next(t for t in ("cell1000mip_rowc", "cell1000m_rowc", "cell1000s_rowc")
                      if (RUNS / t / "grid.json").exists())
    # The time split stays on cell1000m_rowc: the bonding-correction rerun did not make its water in the run
    # (wall 350 s against 795 s), so its cost.json is not a full benchmark pass.

    cost = json.loads((RUNS / a.cost / "cost.json").read_text())[0]
    T = cost["timings_s"]
    wall = cost["wall_s"]
    potential = T["potential"] + T["scene_bin"]
    waves = T["transmission"] + T["multislice"]
    proj = T["rungs123_accumulate"]
    stream = wall - potential - waves - proj          # scene streaming, mostly making the water
    split = dict(wall_s=wall, scene_and_water_s=stream, potential_s=potential, multislice_12_waves_s=waves,
                 rungs123_s=proj, atoms=int(cost["atoms"]),
                 frac={k: v / wall for k, v in dict(scene_and_water=stream, potential=potential,
                                                     multislice=waves, rungs123=proj).items()})

    grid = json.loads((RUNS / a.grid / "grid.json").read_text())
    A = np.load(RUNS / a.grid / "analysis.npz")
    th_A = [int(round(10 * t)) for t in grid["thicknesses_nm"]]
    mean_I4 = [float(A[f"mean_I4_{t}"]) for t in th_A]
    mean_I5 = [float(A[f"mean_I5_{t}"]) for t in th_A]

    coarse = {}
    cp = RUNS / "coarse_pixel/metrics.json"
    if cp.exists():
        Ac = np.load(RUNS / "cell1000s_rowc/analysis.npz")          # coarse_pixel.py --ref cell1000s_rowc
        mean_I4c = [float(Ac[f"mean_I4_{t}"]) for t in th_A]
        M = json.loads(cp.read_text())
        for n, v in M.items():
            var = v["variants"].get("add-back") or v["variants"]["term"]
            coarse[f"{v['dx']:.2f}"] = {
                b: [float(1 / (grid["dose"] * m) / e) if e else None for m, e in zip(mean_I4c, var["band"][b])]
                for b in var["band"]}

    machine = {"cell1000m_rowc": "NVIDIA L40S GPU on a Linux workstation, water on 32 CPU threads, GPU used by "
                                 "nothing else (clean)",
               "cell1000s_rowc": "Apple M3 Max GPU (MacBook Pro, MPS) shared with other runs (not clean)"}[a.cost]
    split["machine"] = machine
    per_rung = {}
    ct = RUNS / "cost_mac/cost_table.json"
    if ct.exists():                                  # each rung alone on the M3 Max, atoms in memory, clean
        C = json.loads(ct.read_text())
        per_rung = {f"{r['thickness_nm']:.0f}": {k: r[k] for k in r if k.endswith("_s")} for r in C["rows"]}
    t_nm = [float(t) for t in grid["thicknesses_nm"]]
    bands = band_errors(grid, A, th_A, t_nm)
    SOURCED["absorptive_contrast_change"] = absorptive_change(bands, t_nm)
    i200 = t_nm.index(200.0)
    spec = {"q": A["q"].tolist(), "t_nm": 200.0}
    for r, ra in ((1, 1), (2, 2), (3, 3), (4, 5)):      # seed 1 spectra; r4 = multislice without zero-loss term
        spec[f"r{r}"] = (A[f"psd_err_r{ra}_{th_A[i200]}"] / float(A[f"shot_{th_A[i200]}"])).tolist()
    L_nm = float(np.mean([-t / math.log(i) for t, i in zip(t_nm, mean_I5)]))
    shot_rel = [1.0 / i for i in mean_I5]               # shot noise power of one tilt over that of vacuum
    out = dict(
        bands={k: list(v) for k, v in BANDS.items()}, pass_line=PASS, err_over_shot=bands, spectrum_200=spec,
        attenuation_length_nm=L_nm, shot_rel_vacuum=shot_rel, protein_20S=protein_bands(),
        water=water_numbers(), tilt_series=tilt_series_cost(), hpc=hpc_times(),
        provenance=dict(grid_tag=a.grid, cost_tag=a.cost, grid_file=str(RUNS / a.grid / "grid.json"),
                        grid_mtime=os.path.getmtime(RUNS / a.grid / "grid.json"),
                        note=("provisional grid: rows b and c from the Mac, no costs" if a.grid == "cell1000s_rowc"
                              else "")),
        thickness_nm=grid["thicknesses_nm"], dose=grid["dose"],
        mean_I_zlp=mean_I5, mean_I_elastic=mean_I4,
        time_split=split, per_rung_mac_s=per_rung, sourced=SOURCED)
    txt = json.dumps(out, indent=1).replace(str(Path.home()), "~")      # public repo: no home paths
    (HERE / "numbers.json").write_text(txt)

    f = split["frac"]
    print(f"grid {a.grid}; cost {a.cost} ({machine})")
    print(f"run {a.cost}: wall {wall:.0f} s; scene+water {stream:.0f} s ({100 * f['scene_and_water']:.1f}%), "
          f"potential {potential:.0f} s ({100 * f['potential']:.1f}%), multislice 12 waves {waves:.0f} s "
          f"({100 * f['multislice']:.1f}%), rungs 1-3 {proj:.0f} s ({100 * f['rungs123']:.1f}%)")
    for r, v in bands.items():
        print(r, {b: [f"{x:.3g}" for x in v[b]] for b in BANDS}, {b: v[b + "_pass_nm"] for b in BANDS})
    print("L", f"{L_nm:.1f} nm", "shot rel", [f"{x:.2f}" for x in shot_rel])
    P = out["protein_20S"]
    for k in ("ua", "map3", "beads", "stamp2"):
        if k in P:
            print("20S", k, {b: f"{x:.2g}" for b, x in P[k].items()})
    if "stamps_3A" in P:
        st, bt = P["stamps_3A"], P["build_vs_all_atoms"]
        print("stamps 3A worst:", st["avg100"], "for 100;", st["avg10000_20S"], "(20S)", st["avg10000_ribo"],
              "(ribosome) for 10,000;", f"{st['copy_ms_per_stamp']:.1f} ms per stamp, {st['atoms_deposit_ms']:.1f} ms atoms")
        print("build vs all atoms:", f"ua {bt['ua']:.2f}, beads {bt['beads']:.2f}")
    print("wrote", HERE / "numbers.json")


if __name__ == "__main__":
    main()
