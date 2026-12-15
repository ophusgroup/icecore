"""Take-home fragment for every main-line slide (take_home.md), the Take Home Messages slide and the speaker
notes of both synthesis slides (take_home.json), from grid_numbers.json and the pieces.

    ~/data/icecore/env/scene/bin/python take_home.py      (after error_table.py and grid_numbers.py)

Follows talk/deck/CONVENTIONS.md and FEEDBACK.md (v04): error power over the shot noise power of one tilt
in the 20, 7 and 3 A bands, proposed pass line 10% (10% / N for an average of N particles), no N_max,
speaker notes as short fragments. Slide titles are the v04 titles in talk/deck/assemble.py.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / "grid_numbers.json").read_text())
C = G["cells"]
B = ["20A", "7A", "3A"]
T = G["t_nm"]
k = G["thicknesses_nm"].index(T)


def pct(x):
    """Percent of the shot noise power: two significant figures, 'under 0.01%' below that."""
    v = 100 * x
    if v >= 100:
        return f"{round(v, -1):.0f}%"
    if v >= 10:
        return f"{v:.0f}%"
    if v >= 1:
        return f"{v:.1f}%".replace(".0%", "%")
    if v >= 0.01:
        return f"{v:.2g}%"
    return "under 0.01%"


def exact(x):
    """Percent with one significant figure, for the notes."""
    return f"{100 * x:.1g}%"


def rnd(x):
    """A count to two significant figures, with thousands separators."""
    d = int(math.floor(math.log10(x))) - 1
    return f"{int(round(x / 10 ** d) * 10 ** d):,}"


cells = [kk for kk in C if not C[kk].get("reference")]
others = [kk for kk in cells if kk != "c4"]
lo_other = min(C[kk]["total_t"][b] for kk in others for b in B)
hi_other = max(C[kk]["total_t"][b] for kk in others for b in B)
c4max = max(C["c4"]["total_t"][b] for b in B)
n3 = G["pass_line"] / C["c4"]["sys_t"]["3A"]
solv = G["solvent_over_shot"]
b5 = C["b5"]
a_tot = [C[f"a{r}"]["total_t"][b] for r in range(1, 6) for b in B if f"a{r}" in C]
RC = G["row_cost"]
cols = G["columns"]
cn = G["cost_note"]
shot = G["shot"]
mI = [1 / (G["dose"] * s) for s in shot]
cp = G.get("coarse_pixel", {}).get("grids", {})
cp1, cp05 = cp.get("1024"), cp.get("2048")

# ------------------------------------------------------------------ thickest lamella under the 10% line
TM = G["tmax10"]


def tmax(key, band):
    """Thickest lamella under 10% of shot noise, as the grid shows it."""
    c = TM[key][band]
    return {">": "past 800 nm", "<": "under 25 nm"}.get(c["flag"], f"{c['t']:.0f} nm")


proj = [TM[kk][b]["t"] for kk in ("c1", "c2", "c3") for b in B]
full_fail = sorted({(kk, b) for kk in TM for b in B if TM[kk][b]["flag_full"] != ">"})

# ------------------------------------------------------------------ one fragment per main-line slide (v05)
# Every comparison is written out (FEEDBACK rule 14): "under 10% of the shot noise of one tilt", never "under 10%".
SN = "of the shot noise of one tilt"
r_ss = cols["3"]["s"] / cols["1"]["s"]        # single scattering / weak phase projection, per 200 nm image
r_ms = cols["4"]["s"] / cols["1"]["s"]        # multislice / weak phase projection
r_abs = cols["5"]["s"] / cols["4"]["s"] - 1   # absorptive multislice over multislice
a20 = max(TM[f"a{r}"]["20A"]["t"] for r in range(1, 6))
ct = G["coarse_timing"]["gpu_s"]
cpx = ct["4096"] / ct["1024"]                 # 0.24 A over 0.98 A with the add-back, GPU time, L40S alone
e20 = cp1["add-back"]["error_over_shot_20A"]
e7 = cp1["add-back"]["error_over_shot_7A"]
# Per-slide entries of take_home.md come from each slide's own bottom line (deck_lines.py), below.
# ------------------------------------------------------------------ the 100% grid
RUNG = {"1": "weak phase", "2": "strong phase", "3": "single scattering", "4": "multislice"}
ROW = {"a": "coarse-grained ", "b": "continuum-water ", "c": ""}
full_fail = sorted({(kk, b) for kk in TM for b in B if TM[kk][b]["flag_full"] != ">"})
ff_by = {}
for kk, b in sorted(full_fail, key=lambda x: (x[0], -int(x[1][:-1]))):
    ff_by.setdefault(kk, []).append(b[:-1])
ff = "; ".join(f"{ROW[kk[0]]}{RUNG[kk[1]]} at {' and '.join(v)} Å" for kk, v in ff_by.items())
only_phase = all(kk in ("c1", "c2") for kk, _ in full_fail)
TITLE = {p_: f"Tradeoffs: Pass Line at {p_}% of Shot Noise" for p_ in ("10", "30", "100")}
# grid.json thicknesses are first crossings; the ratio peaks at 200 to 400 nm and falls again at 800 nm,
# because the shot noise grows faster than the error, so a cell can be back under the line at 800 nm.
RT = G["ratio"]
TH_ = G["thicknesses_nm"]
movers = [kk for kk in RT if kk not in ("c4", "c5")]
peak_t = sorted({TH_[max(range(len(TH_)), key=lambda i: RT[kk][b][i])] for kk in movers for b in B})
back_under = sorted({(kk, b) for kk, b in full_fail if RT[kk][b][-1] < 1})
bu_by = {}
for kk, b in sorted(back_under, key=lambda x: (x[0], -int(x[1][:-1]))):
    bu_by.setdefault(kk, []).append(b[:-1])
bu = "; ".join(f"{ROW[kk[0]]}{RUNG[kk[1]]} at {' and '.join(v)} Å" for kk, v in bu_by.items())
rng = {r: {b: (min(min(RT[f"{r}{c}"][b]) for c in range(1, 6) if f"{r}{c}" in RT),
               max(max(RT[f"{r}{c}"][b]) for c in range(1, 6) if f"{r}{c}" in RT)) for b in B} for r in "ab"}
over_t = sorted({TH_[i] for kk, b in full_fail for i in range(len(TH_)) if RT[kk][b][i] >= 1}) or [0]
fail_bands = sorted({b for _, b in full_fail}, key=lambda b: -int(b[:-1]))

# ------------------------------------------------------------------ the 30% grid: what changes from 10%
TA = G["tmax_at"]                         # same first-crossing rule as grid.json, at 10, 30 and 100%
T_GOOD = 200.0                            # green: passes at 200 nm (build_synthesis.py)


def ok(pct_, key, b, t=T_GOOD):
    v = TA[pct_][key][b]
    return v["flag"] == ">" or (v["flag"] == "" and v["t"] >= t)


def tt(pct_, key, b):
    v = TA[pct_][key][b]
    return {">": "past 800", "<": "under 25"}.get(v["flag"], f"{v['t']:.0f}")


grid_keys = [kk for kk in TA["10"] if kk != "c5"]
past10 = [kk for kk in grid_keys if all(TA["10"][kk][b]["flag"] == ">" for b in B)]
assert past10 == ["c4"], past10
rest10 = max(TA["10"][kk][b]["t"] for kk in grid_keys if kk != "c4" for b in B if TA["10"][kk][b]["flag"] == "")
red30 = [(kk, b) for kk in grid_keys for b in B if TA["30"][kk][b]["flag"] == "<"]
ss30 = all(ok("30", "c3", b) for b in B) and not all(ok("10", "c3", b) for b in B)
assert ss30 and not red30, (ss30, red30)
ms_cw30 = [b for b in B if TA["30"]["b4"][b]["flag"] == ">"]
slow30 = {kk: [TA["30"][kk][b]["t"] for b in B if not ok("30", kk, b)] for kk in grid_keys}
cg30 = [t for kk in grid_keys if kk[0] == "a" for t in slow30[kk]]
pj30 = [TA["30"][kk][b]["t"] for kk in ("b1", "b2", "c1", "c2") for b in ("7A", "3A")]
assert all(not ok("30", kk, b) for kk in ("b1", "b2", "c1", "c2") for b in ("7A", "3A"))

TAKE = {
    "10": f"At 10%, only multislice with atomic water passes to 800 nm; the rest fail by {rest10:.0f} nm",
    "30": "At 30%, single scattering with atomic water passes at 200 nm; no model fails at 25 nm",
    "100": (f"At 100%, every model passes to 800 nm except the projections at "
            f"{' and '.join(b[:-1] for b in fail_bands)} Å" if only_phase
            else f"At 100%, {len(full_fail)} of {3 * len(TM) - 3} cells exceed it"),
}

# ------------------------------------------------------------------ the two take-home slides
# ------------------------------------------------------------------ savings measured elsewhere in the talk (one at a time)
DATA = Path.home() / "data/icecore"
TW = json.loads((DATA / "talk/water/time_water.json").read_text())                 # water piece, one L40S + 32 CPU threads
w_make = TW["make_s_per_slice"]
w_atomic = w_make + TW["per_slice_s"]["explicit"]                                    # making + explicit potential
w_sur = TW["per_slice_s"]["surrogate"]
CVS = json.loads((Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder"
                  / "convergence_summary.json").read_text())                    # physics ladder: slice convergence
DZ_BAND = {b: max(float(d) for d, bd in CVS["slice"].items() if max(bd[b]) <= 0.1) for b in ("20A", "7A", "3A")}
DZ_ALL = min(DZ_BAND.values())                                                   # passes in every band
CVSL = {float(k): v for k, v in CVS["slice"].items()}
dz_err = {b: max(CVSL[DZ_ALL][b]) for b in ("20A", "7A", "3A")}  # worst over the lamellae
dz_next = max(float(d) for d in CVS["slice"])                                    # thickest tested (160 A)
SDZ = {r["dz"]: r for r in json.loads((DATA / "talk/physics_ladder/slice_cost_dz_F1024.json").read_text())
       if r.get("kind") == "dz" and r["pixel"] == 0.25}                              # physics ladder, one L40S, water only
sl25, sl80 = SDZ[2.5]["s_800nm"] / 4, SDZ[80.0]["s_800nm"] / 4                       # one 200 nm image
_cs = {float(k): v for k, v in CVS["s_200nm_F1024_slice"].items()}
assert DZ_ALL == 80.0 and abs(_cs[2.5] - sl25) < 0.05 and abs(_cs[80.0] - sl80) < 0.05 and CVS["cost_device"].endswith("L40S")
AAD = DATA / "talk/sample_potential/mallard_runs/aa_fraction"                        # sample potential piece, one L40S
aa_fast = json.loads((AAD / "aa_2880_f0.948.json").read_text())
aa_ref = json.loads((AAD / "aa_4096_f0.667.json").read_text())
aa_r = aa_ref["forward_s"] / aa_fast["forward_s"]
assert 1.8 < aa_r < 2.2 and abs(aa_ref["theta_max_mrad"] - aa_fast["theta_max_mrad"]) < 0.1, aa_r
HP = G["hpc"]                                                                         # forward/hpc_times.json, one L40S
make_min = HP["water_pass_s"] / 60                    # making the atomic water in a 25 to 800 nm pass (32 CPU threads)
pass_min = HP["pass_made_s"] / 60                     # the whole pass with the water made in the run
cached_min = HP["pass_cached_s"] / 60
EST = ", est." if any(cols[r]["est"] for r in "134") else ""
solv_max = max(solv.values())
assert all(TA["10"][f"a{r}"][b]["flag"] == "<" for r in range(1, 6) for b in ("7A", "3A"))   # proteins line
assert only_phase and fail_bands == ["3A"]                                                     # pass-line message

MV = G["motion"]["timing"]
HPCJ = json.loads((Path.home() / "repos/icecore/forward/hpc_times.json").read_text())
HSJ = json.loads((DATA / "forward/runs/hydrogen_study_mip/summary.json").read_text())
hs_ex = {k: HSJ[k]["potential_s"]["ex"] for k in ("water_1000", "macromolecules_1000")}
W_ATOMS_SLICE = (790_072_178 - 204_183_254) / 3200          # water atoms per 2.5 A slice (water piece constants)
w_pot = HPCJ["per_slice"]["potential_ms_per_slice"] / 1e3 * hs_ex["water_1000"] / sum(hs_ex.values())
bin_w = W_ATOMS_SLICE * 800 * HPCJ["per_slice"]["binning_ns_per_atom"] * 1e-9
rung5 = HPCJ["rungs"]["5 absorptive multislice"]["l40s_s"]
sur_img = rung5 - 800 * (w_pot - w_sur) - bin_w                 # one 200 nm image with surrogate water (estimate)
sur_save = 1 - round(sur_img) / round(rung5)     # from the seconds shown on the surrogate slide (29 against 34 s)
water_200 = HPCJ["water"]["l40s_s_200nm"]                        # making the water for one 200 nm image, 32 CPU threads
assert round(rung5) == 34 and round(sur_img) == 29 and round(100 * sur_save) == 15 and round(water_200 / 60) == 2
# sample model: bonding and screened charges (sample potential piece, potential_models.json, 250 A proteasome crop)
PMJ = json.loads((Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/sample_potential"
                  / "potential_models.json").read_text())
born20 = [r["error_over_shot"]["q_born"]["20A"] for r in PMJ["rows"]]       # charges screened by ions and water
bond20 = [r["error_over_shot"]["bonding"]["20A"] for r in PMJ["rows"]]
pm_t = [r["thickness_nm"] for r in PMJ["rows"]]
HJ = json.loads((Path.home() / "repos/icecore/forward/hpc_times.json").read_text())["explicit_h_vs_united_atom"]
h_more = HJ["l40s_more_pct"]                                               # 17%, estimate (forward HPC table)
import re
# charges per atom type: one more deposit and FFT channel per slice; the lookup potential is 29 ms over 16 species and
# 2 inverse FFTs (Sample: Bonding and Charged Residues notes), against the 43 ms L40S slice (forward hpc_times.json)
_ps = json.loads((Path.home() / "repos/icecore/forward/hpc_times.json").read_text())["per_slice"]
CHARGE_COST_PCT = round(100 * _ps["potential_ms_per_slice"] / (16 + 2) / _ps["all_in_ms"])       # estimate
q_over_bond = sum(q / b for q, b in zip(born20, bond20)) / len(born20)              # 7.5 at 100 nm, 6.4 at 200 nm
assert round(h_more) == 17 and round(100 * min(born20)) == 3 and round(100 * max(born20)) == 6
assert round(q_over_bond) == 7 and CHARGE_COST_PCT == 4
# v18 structure (Colin: "keep the lessons from 17"): Accuracy as four theme cards, Cost as costs against savings,
# one big number and one short line per row; short phrases, no full sentences
BLJ = json.loads((Path.home() / "repos/icecore/talk/motion/beam_ladder.json").read_text())   # motion piece, tilt series
dmg41 = BLJ["damage_none_vs_envelope"]["tilt_41"]               # damage left out, against the envelope, last tilt
same41 = BLJ["same_water_every_tilt"]["tilt_41"]
r200 = next(r for r in PMJ["rows"] if r["thickness_nm"] == 200.0)  # as the Bonding and Charged Residues table
q200, b200 = r200["error_over_shot"]["q_born"], r200["error_over_shot"]["bonding"]
new_water = (MV["made_s"] + MV["frame_s"]) / MV["static_s"]       # atoms made every tilt against read: 3.2x
sur_tilt = (MV["static_s"] + w_sur * 400) / MV["static_s"]         # surrogate draw for 400 slices of 2.5 A: 1.07x
assert round(new_water) == 3 and round(sur_tilt) == 1 and round(100 * dmg41["20A"]) == 46
assert round(1000 * q200["20A"]) == 55 and round(1000 * b200["20A"]) == 9


def p1(x):
    return f"{100 * x:.1f}%"


ACC = dict(
    title="Take Home Messages: Accuracy",
    top=f"Pass: error under 10% {SN}; example 100 × 100 nm cell lamella",
    cards=[
        dict(head="Forward physics", lines=[
            [("Multislice", "b"), (" passes to 800 nm at 10%", "")],
            [(f"Simpler models fail above {min(proj):.0f} to {max(proj):.0f} nm", "")],
            [("At 30%: ", "b"), ("single scattering passes at 200 nm", "")],
            [("At 100%: ", "b"), ("all pass but 3 Å projections", "")],
        ]),
        dict(head="Sample model", lines=[
            [("Atomic water: ", "b"), (f"solvent noise up to {pct(solv_max)}", "")],
            [("Proteins: ", "b"), ("coarse-grained fail at 7 and 3 Å", "")],
            [("Screened charges: ", "b"), (f"{p1(q200['20A'])} at 20 Å", "")],
            [("Bonding: ", "b"), (f"{p1(b200['20A'])}, already in the model", "")],
        ]),
        dict(head="Averaging N particles", lines=[
            [("Shot and solvent noise", "b"), (" average down", "")],
            [("Systematic error: ", "b"), ("keep under 10% / N", "")],
            [(f"Multislice, 3 Å, {T:.0f} nm: N up to {rnd(n3)}", "")],
        ]),
        dict(head="Optics, tilt, and beam", lines=[
            [("Every band: ", "b"), ("CTF, magnification, tilt", "")],
            [("Damage left out: ", "b"), (f"{100 * dmg41['20A']:.0f}% at 20 Å by tilt 41", "")],
            [("Motion: ", "b"), ("10 frames for water, lamella tilt", "")],
        ]),
    ],
    take=f"Above {max(proj):.0f} nm, only multislice with atomic water and proteins stays under 10%",
    notes="\n".join([
        f"- Pass: error under 10% {SN} (3 e/Å²), against absorptive multislice with atomic proteins and water; "
        "example 100 × 100 nm cell lamella, 25 to 800 nm",
        f"- Absorptive term: removes the electrons a zero-loss filter rejects, so it sets the zero-loss dose, for "
        f"about {r_abs:.0%} more GPU time (one L40S{EST}); plain multislice also stays under 10% {SN}; solvent noise: "
        "the noise of the water's random atoms",
        f"- Thickest under 10%: projections and single scattering {min(proj):.0f} to {max(proj):.0f} nm; continuum "
        f"water {tmax('b5', '20A')} at 20 Å; coarse-grained proteins {a20:.0f} nm at 20 Å; continuum water misses "
        f"up to {pct(solv_max)} at {T:.0f} nm, 3 Å",
        f"- Sample, 200 nm, 250 Å proteasome crop (Sample: Bonding and Charged Residues): charges screened by 150 mM "
        f"ions and the water dielectric {', '.join(p1(q200[b]) for b in B)} at 20, 7, 3 Å; bonding "
        f"{', '.join(p1(b200[b]) for b in B)}; averaging: noise power falls as 1 / N, a systematic error does not; "
        f"multislice at 3 Å, {T:.0f} nm: {exact(C['c4']['sys_t']['3A'])}, so N up to {rnd(n3)}",
        f"- Pass lines: at 30%, single scattering with atomic water {', '.join(tt('30', 'c3', b) for b in B)} nm; at "
        "100%, all but the phase projections at 3 Å pass to 800 nm; tilt series of 41 ("
        f"{json.loads((Path.home() / 'repos/icecore/talk/motion/magnitudes.json').read_text())['ladder_title']}): damage left out {', '.join(f'{100 * dmg41[b]:.0f}%' for b in B)}, same water every tilt "
        f"{', '.join(f'{100 * same41[b]:.0f}%' for b in B)} at 20, 7, 3 Å by the last tilt",
    ]),
)
COST = dict(
    title="Take Home Messages: Computational Cost",
    top="Example times, 100 × 100 nm field: one L40S GPU, 32 CPU threads; ≈ approximate",
    cols=[
        dict(head="Costs", rows=[
            dict(big=f"≈{r_ms:.0f}×", text="multislice against a projection"),
            dict(big=f"{water_200 / 60:.0f} min", text=f"making atomic water, {T:.0f} nm"),
            dict(big=f"≈{G['motion']['frames_cost']:.0f}×", text="10 frames against a static tilt"),
            dict(big=f"≈+{h_more:.0f}%", text="explicit H against united atom"),
            dict(big=f"≈+{CHARGE_COST_PCT}%", text="screened charges, one channel"),
            dict(big=f"≈{new_water:.0f}×", text=f"new water every tilt; surrogate ≈{sur_tilt:.0f}×"),
        ]),
        dict(head="Savings, each tested alone", rows=[
            dict(big=f"{cpx:.1f}×", text="1 Å pixels with add-back, 20, 7 Å"),
            dict(big=f"{sl25 / sl80:.0f}×", text=f"{DZ_ALL:g} Å slices, every band passes"),
            dict(big=f"{aa_r:.0f}×", text="k = 0.95 of Nyquist, 0.35 Å pixels"),
            dict(big=f"≈−{sur_save:.0%}", text="GPU time with surrogate water"),
            dict(big=f"−{water_200 / 60:.0f} min", text=f"no water to make, {T:.0f} nm"),
        ]),
    ],
    take="Each saving was tested one at a time, not combined",
    notes="\n".join([
        f"- ≈: estimate or rounded. One {T:.0f} nm image, 4096² pixels of 0.244 Å, 2.5 Å slices, atoms already made, one L40S GPU: "
        + ", ".join(f"{nm} " + (f"{cols[r]['s']:.1f} s" if cols[r]["s"] < 5 else f"{cols[r]['s']:.0f} s")
                    for r, nm in zip("1234", ("weak phase", "strong phase", "single scattering", "multislice")))
        + f" (estimates, good to about 2×), absorptive multislice {cols['5']['s']:.0f} s (potential "
        f"{HP['stages']['potential_s']:.0f} s, binning atoms {HP['stages']['binning_atoms_s']:.0f} s, transmission "
        f"and propagation {HP['stages']['transmission_s'] + HP['stages']['propagation_s']:.0f} s); the absorptive potential "
        f"adds {r_abs:.0%} to multislice (estimate); explicit H {h_more:.0f}% more per slice (Sample: Explicit or "
        f"United-Atom Hydrogen, estimate); charges per atom type, one more channel, about {CHARGE_COST_PCT}% (Sample: "
        "Bonding and Charged Residues, estimate)",
        f"- Runs, 25 to 800 nm, all five models, one L40S alone, water already made: atomic water "
        f"{RC['c']['wall_s']:.0f} s, continuum water {RC['b']['wall_s']:.0f} s, coarse-grained proteins "
        f"{RC['a']['wall_s']:.0f} s ({RC['a']['potential_s']:.0f} s turning beads into the potential); once made, atomic water adds "
        f"{RC['c']['wall_s'] / RC['b']['wall_s'] - 1:.0%} to a run over continuum water; whole run {cached_min:.0f} min "
        f"with the water cached, about {pass_min:.0f} min with it made ({make_min:.0f} min)",
        f"- Savings measured one at a time, not combined: surrogate water, no water to make ({water_200 / 60:.0f} min "
        f"per {T:.0f} nm on 32 CPU threads, once per tilt series) and about {sur_img:.0f} against {rung5:.0f} s of GPU "
        f"time per {T:.0f} nm image (estimate), error under 3% {SN} (Surrogates: Bulk Water as a Random Field); "
        f"80 Å slices {sl80:.1f} against {sl25:.0f} s per 200 nm image, water only, 102 × 102 nm field; worst error "
        f"{pct(max(dz_err.values()))} at 3 Å; {dz_next:g} Å slices pass only 20 and 7 Å ({pct(max(CVSL[dz_next]['3A']))} "
        "at 3 Å); full cell about 4× (estimate) (Physics: Slice and Pixel Size Convergence)",
        f"- 1 Å pixels with the add-back (Physics: Coarse Pixels, Absorbed Electrons): GPU time {ct['1024']:.0f} against {ct['4096']:.0f} s, under 10% {SN} at 20 "
        f"and 7 Å to 800 nm ({pct(max(e20))} at worst); band limit at 95% of Nyquist instead of 2/3, {aa_fast['theta_max_mrad']:.0f} mrad: "
        f"{aa_fast['forward_s']:.1f} against {aa_ref['forward_s']:.1f} s, multislice 25 to 200 nm (Sample: Atomic Potentials and Pixel Size)",
        f"- Motion: atoms made once per tilt series (about {MV['made_s']:.0f} s, 32 CPU threads) and read once per "
        f"tilt ({MV['atoms_s']:.0f} s); potential and multislice per frame ({MV['frame_s']:.0f} s, one L40S): 10 frames "
        f"{MV['frames_s']:.0f} s against {MV['static_s']:.0f} s static, {G['motion']['frames_cost']:.1f}× (Sample: Beam "
        "Induced Motion and Charging); new atomic water every tilt (90 + 18) / 34 s = "
        f"{new_water:.1f}×, surrogate draw {w_sur * 400:.1f} s per tilt, {sur_tilt:.2f}×",
    ]),
)

NOTES_GRID = "\n".join([
    f"- Cell: thickness up to which the error stays under 10% {SN} (3 e/Å²)",
    "- Against absorptive multislice, atomic proteins and water; whole 100 × 100 nm field",
    f"- Green: passes at {T:.0f} nm; amber: passes only thinner; red: fails even at 25 nm",
    f"- Times, one L40S GPU: columns, one {T:.0f} nm image with atoms already made (est. good to about 2×); rows, "
    f"25 to 800 nm with all five models and the water cached (making it adds about {make_min:.0f} min, 32 CPU threads)",
    f"- Source: forward runs/{G['rowc']}/grid.json and hpc_times.json",
])
def rr(r):
    return ", ".join(f"{rng[r][b][0]:.2f} to {rng[r][b][1]:.2f} at {b[:-1]} Å" for b in B)


NOTES_GRID30 = "\n".join([
    f"- Same grid at 30% {SN}; cell: thickness up to which the error stays under it (first crossing, as grid.json)",
    f"- From 10%: single scattering with atomic water reaches {', '.join(tt('30', 'c3', b) for b in B)} nm "
    "(20, 7, 3 Å); no red cells",
    f"- Multislice with continuum water: past 800 nm at {' and '.join(b[:-1] for b in ms_cw30)} Å, "
    f"{tt('30', 'b4', '3A')} nm at 3 Å",
    f"- Still under 200 nm: coarse-grained proteins {min(cg30):.0f} to {max(cg30):.0f} nm; projections at 7 and 3 Å "
    f"{min(pj30):.0f} to {max(pj30):.0f} nm",
    f"- Source: forward runs/{G['rowc']}/grid.json (error / shot_psd), grid_numbers.py t_max at 0.3",
])

NOTES_GRID100 = "\n".join([
    f"- Same grid at 100% {SN}; cell: thickness up to which the error stays under it",
    f"- Error / shot noise peaks at {peak_t[0]:.0f} to {peak_t[-1]:.0f} nm, then falls: the shot noise grows faster "
    f"(zero-loss {100 * mI[-1]:.0f}% at 800 nm)",
    f"- Over the line at {over_t[0]:.0f} to {over_t[-1]:.0f} nm: {ff}; "
    + ("all back under it at 800 nm" if back_under == full_fail else f"back under it at 800 nm: {bu or 'none'}"),
    f"- Error / shot noise, 25 to 800 nm, all physics: row (a) {rr('a')}; row (b) {rr('b')}",
    f"- Source: forward runs/{G['rowc']}/grid.json (t_max_1x_nm, error / shot_psd)",
])

# ------------------------------------------------------------------ one entry per main-line slide: its own bottom line
DL = json.loads((HERE / "deck_lines.json").read_text())           # deck_lines.py, from the assembled deck
by_title = {d["title"]: d for d in DL["lines"]}
for p_ in TAKE:                                                   # this piece's grid lines must be what the deck shows
    d = by_title.get(TITLE[p_])
    assert d is None or d["line"] == TAKE[p_], (TITLE[p_], d and d["line"], TAKE[p_])
LINES = [(d["title"], d["line"], f"{d['piece']} piece slide {d['piece_slide']}; {DL['version']} slide {d['slide']}")
         for d in DL["lines"]]
assert all(" [" not in t for _, t, _ in LINES)                   # assemble.py cuts the fragment at " ["

GRIDS = [dict(pct=p_, title=TITLE[p_], take=TAKE[p_], notes=n_)
         for p_, n_ in (("10", NOTES_GRID), ("30", NOTES_GRID30), ("100", NOTES_GRID100))]
out = dict(made=datetime.now().strftime("%Y-%m-%d %H:%M"), lines=LINES, grids=GRIDS, accuracy=ACC, cost=COST)
(HERE / "take_home.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))

md = [
    "# Take-home messages, one per main-line slide",
    "",
    f"Updated {out['made']} by the synthesis session from `talk/synthesis/take_home.py`. Each entry is a "
    f"main-line slide of the assembled {DL['version']} deck (`{Path(DL['deck']).name}`), keyed by its title, with "
    "its own bottom take-home line word for word (`deck_lines.py`; two bottom lines are joined by \"; \"). Slides "
    "without a bottom line (title, take-home and acknowledgement slides) are left out, and a repeated title keeps its "
    "first slide. The two take-home slides of the synthesis piece follow. Text in [brackets] is "
    "provenance, not part of the fragment.",
    "",
]
md += [f"- **{t}**: {s_} [{p_}]" for t, s_, p_ in LINES]
md += ["", f"## {ACC['title']}", "", f"Top line: {ACC['top']}", ""]
for c in ACC["cards"]:
    md += [f"*{c['head']}*"] + ["- " + "".join(t for t, _ in ln) for ln in c["lines"]]
md += [f"Bottom line: {ACC['take']}"]
md += ["", f"## {COST['title']}", "", f"Top line: {COST['top']}", ""]
for c in COST["cols"]:
    md += [f"*{c['head']}*"] + [f"- {r['big']}: {r['text']}" for r in c["rows"]]
md += [f"Bottom line: {COST['take']}"]
(HERE / "take_home.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
