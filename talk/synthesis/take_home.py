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

assert only_phase and fail_bands == ["3A"]
TAKE = {
    "10": f"With a 10% limit, only multislice with atomic water passes above {rest10:.0f} nm, up to 800 nm",
    "30": "With a 30% limit, single scattering with atomic water also passes at 200 nm",
    "100": "With a 100% limit, only the projections fail, and only for 3 Å side chains",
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
# v19 (Colin on v18): every percentage on the Accuracy slide reads as an error; the Cost slide says for each shortcut what
# it saves, the error it makes, and whether to take it, for one tomogram (10%) and for an average of N copies (10% / N).
BLJ = json.loads((Path.home() / "repos/icecore/talk/motion/beam_ladder.json").read_text())   # motion piece, 100 nm lamella
LADDER_TITLE = json.loads((Path.home() / "repos/icecore/talk/motion/magnitudes.json").read_text())["ladder_title"]
PNJ = json.loads((DATA / "talk/protein/numbers.json").read_text())["rep"]["lamella"]         # protein piece, 100 nm lamella
HYJ = json.loads((Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/sample_potential"
                  / "hydrogen_summary.json").read_text())                                    # sample potential piece
SUJ = json.loads((DATA / "talk/water/surrogate_summary_L512.json").read_text())["errors"]     # water piece, pure water
r200 = next(r for r in PMJ["rows"] if r["thickness_nm"] == 200.0)  # as the Bonding and Charged Residues table
BL = {"20A": "20 Å shapes", "7A": "7 Å helices", "3A": "3 Å side chains"}                      # deck rule: never a bare band
i200 = cp1 and G["coarse_pixel"]["thickness_nm"].index(T)
_tsl = CVS["thickness_A_slice"]
i192 = min(range(len(_tsl)), key=lambda i: abs(_tsl[i] - 10 * T))
assert aa_fast["thickness_nm"][-1] == T and abs(_tsl[i192] - 1920) < 1, _tsl

ERR = {                                                                # error / shot noise of one tilt, per band
    "projection": C["c1"]["total_t"], "strong": C["c2"]["total_t"], "single": C["c3"]["total_t"], "ms": C["c4"]["total_t"],
    "continuum": C["b5"]["total_t"],
    "beads": {b: PNJ[f"{b}_beads"] for b in B},                         # 100 nm
    "charges": r200["error_over_shot"]["q_born"], "bonding": r200["error_over_shot"]["bonding"],
    "damage": BLJ["damage_none_vs_envelope"]["tilt_41"],                # 100 nm, last tilt of 41
    "same water": BLJ["same_water_every_tilt"]["tilt_41"],              # 100 nm, last tilt of 41
    "static": BLJ["water_within_tilt_stationary_estimate"],             # 100 nm, water motion within one tilt
    "ua": {b: HYJ["water_100nm"][f"{b[:-1]} Å"] for b in B},            # 100 nm, water (the larger part)
    "coarse": {"20A": e20[i200], "7A": e7[i200], "3A": None},           # 1 A pixels cannot hold the 3 A band
    "slices": {b: CVSL[DZ_ALL][b][i192] for b in B},                    # 192 nm
    "k": {b: aa_fast["band"][b][-1] for b in B},
    "surrogate": {b: SUJ["2000"][b]["correlated"] for b in B},
}


def worst(k_):
    """The detail with the largest error: '110%, 3 Å side chains'."""
    b = max((b for b in B if ERR[k_][b] is not None), key=lambda b: ERR[k_][b])
    return f"error {pe(ERR[k_][b])}, {BL[b]}"


def pe(x):
    """Percent for the two take-home slides: 110%, 38%, 5.5%, <0.01%."""
    if x is None:
        return "lost"
    v = 100 * x
    return f"{round(v, -1):.0f}%" if v >= 100 else f"{v:.0f}%" if v >= 10 else f"{v:.1f}%" if v >= 0.05 else "<0.01%" if v < 0.01 else "<0.1%"


def p1(x):
    return f"{100 * x:.1f}%"


def n_max(k_):
    return 0.1 / max(v for v in ERR[k_].values() if v is not None)


def three(k_):
    return " / ".join(pe(ERR[k_][b]) for b in B)


TILT10 = BLJ["measured_tilt1"]["tilt10"]                         # lamella tilt 10 mrad in one image: a guessed size
sur_worst = max(SUJ[t][b]["correlated"] for t in SUJ for b in B)
assert all(v >= 0.1 for v in TILT10.values())
ua_prot = max(HYJ["macromolecules_100nm"].values())               # united-atom H in proteins and RNA alone, 100 nm
assert math.floor(n_max("slices")) == math.floor(n_max("charges")) == 1
new_water = (MV["made_s"] + MV["frame_s"]) / MV["static_s"]       # atoms made every tilt against read: 3.2x
sur_tilt = (MV["static_s"] + w_sur * 400) / MV["static_s"]         # surrogate draw for 400 slices of 2.5 A: 1.07x
assert round(new_water) == 3 and round(sur_tilt) == 1 and max(ERR["ms"].values()) < 1e-3

ACC = dict(
    title="Take Home Messages: Accuracy",
    top="Error = % of the shot noise of one tilt, worst detail shown; 200 nm lamella (* 100 nm)",
    cards=[
        dict(head="Physics: how the beam scatters", lines=[
            [("Projection: ", "b"), (worst("projection"), "")],
            [("Single scattering: ", "b"), (worst("single"), "")],
            [("Multislice: ", "b"), ("error under 0.1%, all three details", "")],
            [("Reference: ", "b"), ("absorptive multislice, atomic water", "")],
        ]),
        dict(head="Sample: what is left out", lines=[
            [("Continuum water: ", "b"), (worst("continuum"), "")],
            [("Coarse-grained proteins*: ", "b"), (worst("beads"), "")],
            [("No charged residues: ", "b"), (worst("charges"), "")],
            [("No bonding: ", "b"), (worst("bonding"), "")],
        ]),
        dict(head="Two uses, two error limits", lines=[
            [("Cell structure, one tomogram: ", "b"), ("error under 10%", "")],
            [("Average of N protein copies: ", "b"), ("error under 10% / N", "")],
            [("Noise differs in every copy, so it averages out", "")],
            [("A model error repeats in every copy, so it stays", "")],
        ]),
        dict(head="Beam: over a series of 41 tilts", lines=[
            [("No damage*: ", "b"), (f"{worst('damage')}, tilt 41", "")],
            [("Same water every tilt*: ", "b"), (worst("same water"), "")],
            [("No motion in a tilt*: ", "b"), (worst("static"), "")],
            [("Always include ", "b"), ("the CTF, magnification, and tilt", "")],
        ]),
    ],
    take=f"Above {max(proj):.0f} nm, only multislice with atomic water and proteins keeps the error under 10%",
    notes="\n".join([
        f"- Error: error power / shot noise power of one tilt (3 e/Å²), in three bands: 20 Å shapes, 7 Å helices, 3 Å side "
        "chains; each line shows the band with the largest error; limits 10% and 10% / N are a proposal",
        f"- Physics at 20 / 7 / 3 Å, {T:.0f} nm, against absorptive multislice: weak phase projection {three('projection')}, "
        f"strong phase {three('strong')}, single scattering {three('single')}; thickest under 10%: "
        f"{min(proj):.0f} to {max(proj):.0f} nm; multislice passes to 800 nm; the absorptive term sets the zero-loss dose",
        f"- Sample at 20 / 7 / 3 Å: continuum water {three('continuum')}; coarse-grained proteins {three('beads')} (100 nm); "
        f"charged residues left out, screened by ions and water, {three('charges')}; bonding left out {three('bonding')} "
        "(already in the model)",
        f"- Why two limits: averaging N copies divides the noise by N; an error that is the same in every copy stays, so it must "
        f"be N times smaller; water differs around every copy, so its error averages out; example: multislice, {T:.0f} nm, "
        f"3 Å side chains, {exact(C['c4']['sys_t']['3A'])}, passes for N up to {rnd(n3)}",
        f"- Beam, 100 nm, 41 tilts ({LADDER_TITLE}), at 20 / 7 / 3 Å: no damage {three('damage')} and same water "
        f"{three('same water')} at tilt 41; water motion within one tilt {three('static')}; all estimates from saved images; "
        f"a lamella that tilts 10 mrad during one image would give {' / '.join(pe(TILT10[b]) for b in B)}, but nobody has measured it",
    ]),
)

# ---- shortcuts: recommend from the numbers. One tomogram: every band under 10%. Average: an error that repeats in every
# copy must be under 10% / N, so only a shortcut with N of 1,000 or more is a yes.
YES, NO = "Yes", "No"
PART = "Not side chains"


def rec1(k_):
    """One tomogram: yes if all bands pass, 'not side chains' if only 3 Å fails or is lost, else no."""
    good = {b: ERR[k_][b] is not None and ERR[k_][b] < 0.1 for b in B}
    return YES if all(good.values()) else PART if good["20A"] and good["7A"] and not good["3A"] else NO


def rec_n(k_):
    return YES if n_max(k_) >= 1000 else NO


SHORT = [   # key, shortcut, compute saved (one L40S), recommendation for an average if not from the rule
    ("k", "0.35 Å pixels at k = 0.95", f"{aa_r:.0f}× faster", None),
    ("slices", f"{DZ_ALL:g} Å slices, not 2.5 Å", f"{sl25 / sl80:.0f}× faster", None),
    ("surrogate", "Surrogate bulk water", f"≈{sur_save:.0%} less, −{water_200 / 60:.0f} min CPU", "Not tested"),
    ("ua", "United-atom hydrogen*", f"explicit H: ≈{h_more:.0f}% more", None),
    ("coarse", "1 Å pixels with add-back", f"{cpx:.1f}× faster", None),
    ("static", "Static tilt, not 10 frames*", f"≈{G['motion']['frames_cost']:.0f}× faster", None),
    ("charges", "No charged residues", f"charges: ≈{CHARGE_COST_PCT}% more", None),
    ("same water", "Same water every tilt*", f"≈{new_water:.0f}× faster", None),
    ("continuum", "Continuum water", f"−{water_200 / 60:.0f} min CPU", None),
    ("projection", "Projection, not multislice", f"≈{r_ms:.0f}× faster", None),
]
# passes the 10% rule but is not worth it: about 4% of GPU time for over half of the error limit (Colin's question)
WORTH = {"charges": f"No, saves ≈{CHARGE_COST_PCT}%"}
assert 0.05 < max(ERR["charges"].values()) < 0.1 and CHARGE_COST_PCT < 5
ROWS_ = [dict(name=nm, compute=cm, err=[pe(ERR[k_][b]) for b in B], over=[ERR[k_][b] is None or ERR[k_][b] >= 0.1 for b in B],
              one=WORTH.get(k_) or rec1(k_), avg=an or rec_n(k_)) for k_, nm, cm, an in SHORT]
assert [r["one"] for r in ROWS_] == [YES] * 4 + [PART] * 2 + [WORTH["charges"]] + [NO] * 3 and ROWS_[0]["avg"] == YES, ROWS_
assert all(r["avg"] == NO for r in ROWS_[3:]) and ROWS_[1]["avg"] == NO
all_yes = {b: sum(ERR[k_][b] for k_, *_ in SHORT[:4]) for b in B}        # if the four errors simply add (not tested)
assert max(all_yes.values()) < 0.1
CVM = {b: max(CVSL[DZ_ALL][b]) for b in B}

COST = dict(
    title="Take Home Messages: Computational Cost",
    top="Each shortcut was tested alone, not combined; 200 nm lamella (* 100 nm); ≈ estimate",
    heads=dict(name="Shortcut", compute="Compute, one L40S", err="Error / shot noise of one tilt",
               bands=[["20 Å", "shapes"], ["7 Å", "helices"], ["3 Å", "side chains"]], rec="Recommend the shortcut?",
               uses=[["One tomogram", "under 10%"], ["Average of N", "under 10% / N"]]),
    rows=ROWS_,
    take=f"Worth it for one tomogram, each alone: 0.35 Å pixels, {DZ_ALL:g} Å slices, surrogate water",
    notes="\n".join([
        "- Error power / shot noise power (3 e/Å² per tilt). One tomogram: yes if under 10% in every band and the saving is worth "
        f"it; charged residues: no, {CHARGE_COST_PCT}% of GPU time for {p1(ERR['charges']['20A'])} of error, over half the limit; "
        "average of N copies: under 10% / N, yes only if N of 1,000 or more passes",
        f"- Times, one L40S: k (fraction of Nyquist kept) 0.95 with 0.35 Å pixels {aa_fast['forward_s']:.1f} against "
        f"{aa_ref['forward_s']:.1f} s; {DZ_ALL:g} Å slices {sl80:.1f} against {sl25:.0f} s (water with one ubiquitin, worst "
        f"{pct(max(CVM.values()))} to 800 nm); surrogate water about {sur_img:.0f} against {rung5:.0f} s, no atomic water to make "
        f"({water_200 / 60:.0f} min, 32 CPU threads, once per series); 1 Å pixels {ct['1024']:.0f} against {ct['4096']:.0f} s (worst "
        f"{pct(max(e20))} to 800 nm, cannot hold 3 Å detail); static tilt {MV['static_s']:.0f} against {MV['frames_s']:.0f} s; new "
        f"atomic water every tilt (90 + 18) / 34 s = {new_water:.1f}×, new surrogate water {sur_tilt:.2f}×; weak phase projection "
        f"{cols['1']['s']:.1f} s, multislice {cols['4']['s']:.0f} s (estimates, about 2×)",
        f"- Likely question, can you use all four yes rows together? Not run; if the errors simply add, "
        f"{' / '.join(p1(all_yes[b]) for b in B)} at 20 / 7 / 3 Å (hydrogen at 100 nm, slices at 192 nm), under 10%",
        "- Likely question, is a static tilt enough for shapes and helices? Only for water motion; a lamella that tilts 10 mrad in "
        f"one image (a guess, nobody has measured it) gives {' / '.join(pe(TILT10[b]) for b in B)}, so then 10 frames; and surrogate "
        f"water next to proteins? Pure water only so far (worst {p1(sur_worst)}), the border with proteins is not tested",
        f"- Likely question, what about small averages? United-atom hydrogen in proteins passes up to {math.floor(0.1 / ua_prot)} "
        f"copies; 1 Å pixels up to {math.floor(n_max('coarse'))}; {DZ_ALL:g} Å slices fail from {math.floor(n_max('slices')) + 1}; "
        f"0.35 Å pixels pass up to {rnd(n_max('k'))}",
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
for p_ in TAKE:                                                   # this piece's grid lines: newer here than in the deck
    if TITLE[p_] in by_title:
        by_title[TITLE[p_]]["line"] = TAKE[p_]
REDO = {"Sample: Potential Lookup or Integration"}                # being redone by the sample potential piece (v19)
LINES = [(d["title"], d["line"], f"{DL['version']} slide {d['slide']}")
         for d in DL["lines"] if d["title"] not in REDO]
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
md += ["| Shortcut | Compute, one L40S | " + " | ".join(f"Error, {BL[b]}" for b in B) + " | One tomogram | Average of N copies |",
       "|" + "---|" * 7]
md += [f"| {r['name']} | {r['compute']} | " + " | ".join(r["err"]) + f" | {r['one']} | {r['avg']} |" for r in COST["rows"]] + [""]
md += [f"Bottom line: {COST['take']}"]
(HERE / "take_home.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
