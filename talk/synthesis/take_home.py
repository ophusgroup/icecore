"""Take-home fragment for every main-line slide (take_home.md), the Take Home Messages slide and the speaker
notes of both synthesis slides (take_home.json), from grid_numbers.json and the pieces.

    ~/data/icecore/env/scene/bin/python take_home.py      (after error_table.py and grid_numbers.py)

Follows talk/deck/CONVENTIONS.md and FEEDBACK.md (v04): error power over the shot noise power of one tilt
in the 20, 7 and 3 A bands, proposed pass line 10% (10%/N for an average of N particles), no N_max,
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
ms800 = G.get("multislice_800_s")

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
LINES = [
    # Keyed by the current title of each v05 piece slide; numbers as the slide shows them (orchestrator, 14 Dec).
    ("Benchmark: Scoring Each Model",
     f"Error power / shot noise power of one 3 e/Å² tilt, 20, 7, 3 Å bands; pass line 10% {SN}, "
     "10%/N for an average of N",
     "recommendations piece slide 3; CONVENTIONS.md v05"),
    ("Example Benchmark: Atomic Cell Lamella",
     "100 × 100 nm slab of cell, up to 800 nm thick: 800 M atoms, about 30 min to build on one laptop",
     "scene piece slide 1"),
    ("Example Benchmark: Thicker Lamellae",
     f"Zero-loss electrons inside the 10 mrad aperture: {100 * mI[0]:.0f}% at 25 nm, {100 * mI[k]:.0f}% at "
     f"{T:.0f} nm, {100 * mI[-1]:.0f}% at 800 nm",
     f"hero piece slide 1; {G['rowc']} analysis.npz"),
    ("Sample: Tilt Geometry and Minimum Volume",
     "At 60° tilt the projected thickness is 2t; 41 tilts of an 800 nm field, 200 nm lamella: 102 h on one GPU "
     "at 0.244 Å pixels, 11 h at 0.98 Å",
     "tilt piece slide 1"),
    ("Sample: Atomic Potentials and Pixel Size",
     "0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2% of 0.05 Å pixels",
     "sample potential piece slide 1; forward README pixel study (-0.22%)"),
    ("Physics: Coarse Pixels, Absorbed Electrons",
     f"With the absorbed electrons added back, 1 Å pixels stay under 10% {SN} in the 20 and 7 Å bands to "
     f"800 nm, {cpx:.1f}× faster than 0.25 Å pixels",
     f"sample potential piece slide 4; coarse_pixel_summary.json (coarse_pixel_mip: {pct(max(e20))} and "
     f"{pct(max(e7))} at worst); GPU time {ct['4096']:.0f} s against {ct['1024']:.0f} s, {G['coarse_timing']['source']}"),
    ("Sample: Explicit or United-Atom Hydrogen",
     f"United atoms: error under 2% {SN}; explicit hydrogens cost only 1% more GPU time per slice",
     "sample potential piece slide 2"),
    ("Sample: Mean Inner Potential of Ice",
     "Liquid water measures 8% below isolated atoms (4.48 against 4.87 V); 4.2 ± 0.2 V recommended for "
     "vitreous ice",
     "mip piece slide 1; Yesibolati et al. 2020"),
    ("Sample: Water Representation",
     f"Continuum water leaves out solvent noise, up to {pct(solv['3A'])} {SN}; united-atom water at most 1.4%",
     "water piece slide 1; error_table.json"),
    ("Sample: Protein Representation",
     f"One tilt, 100 nm: coarse-grained proteins under 10% {SN} only at 20 Å; averages of 10,000 at 3 Å "
     "need explicit H",
     "protein piece slide 1 (protein model alone; the grid's row (a) also has continuum water)"),
    ("Physics: From Projection to Multislice",
     f"Above 100 nm only multislice stays under 10% {SN} in all three bands",
     "physics ladder piece slide 1; forward grid.json"),
    ("Noise: Poisson, Solvent, and Crowding",
     "Crowding exceeds the shot noise of one tilt at 20 Å from 200 to 400 nm, not at 7 or 3 Å; "
     "L = 280 nm (322 nm in ice, Rice et al. 2018)",
     "noise piece slide 1"),
    ("Beam and Detection: Effects by Priority",
     f"Over 10% {SN} if left out: CTF, magnification, tilt geometry in every band; focus through the lamella "
     "at 7 Å; Cs and astigmatism at 3 Å",
     "beam and detection piece slide 1"),
    ("Sample: Beam Induced Motion and Charging",
     f"Water and tilt need 10 frames per tilt, {G['motion']['frames_cost']:.1f}× the cost of a static image; "
     "damage and charging do not",
     "motion piece slide 1; talk/motion/cost_model.json"),
    ("Golden Tests for Correctness Validation",
     "Only measurements find missing physics: compare at the same aperture angle and energy slit",
     "golden tests piece slide 1"),
    ("Tradeoffs: Accuracy and Computational Cost",
     f"Under 10% {SN}: only multislice with atomic water passes at 800 nm; all others fail by {max(proj):.0f} nm",
     "this piece; forward grid.json"),
]

# ------------------------------------------------------------------ the 100% grid
RUNG = {"1": "weak phase", "2": "strong phase", "3": "single scattering", "4": "multislice"}
ROW = {"a": "coarse-grained ", "b": "continuum-water ", "c": ""}
full_fail = sorted({(kk, b) for kk in TM for b in B if TM[kk][b]["flag_full"] != ">"})
ff_by = {}
for kk, b in sorted(full_fail, key=lambda x: (x[0], -int(x[1][:-1]))):
    ff_by.setdefault(kk, []).append(b[:-1])
ff = "; ".join(f"{ROW[kk[0]]}{RUNG[kk[1]]} at {' and '.join(v)} Å" for kk, v in ff_by.items())
only_phase = all(kk in ("c1", "c2") for kk, _ in full_fail)
TITLE_100 = "Tradeoffs: Pass Line at the Full Shot Noise"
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
LINES.append((TITLE_100,
              f"At 100% {SN}: every model stays under it at every thickness except {ff}",
              "this piece; forward grid.json t_max_1x_nm and error"))
TAKE_100 = (f"At the full shot noise of one tilt, only the phase projections exceed it, at "
            f"{' and '.join(b[:-1] for b in fail_bands)} Å" if only_phase
            else f"At the full shot noise of one tilt, {len(full_fail)} of {3 * len(TM) - 3} cells exceed it")

# ------------------------------------------------------------------ the two take-home slides
ACC = dict(
    title="Take Home Messages: Accuracy",
    top=f"Pass: error under 10% {SN}; numbers from the example benchmark",
    msgs=[
        dict(icon="tomogram", lead="Physics: ",
             text=f"use multislice; simpler models fail above {min(proj):.0f} to {max(proj):.0f} nm"),
        dict(icon="water", lead="Water: ", text="use atomic water; continuum water misses the solvent noise"),
        dict(icon="beads", lead="Proteins: ", text="use atomic models; coarse-grained proteins fail at 7 and 3 Å"),
        dict(icon="average", lead="Averaging N particles: ", text="keep the repeating error under 10%/N"),
        dict(icon="passline", lead="Pass line: ", text="at the full shot noise, most models pass"),
    ],
    notes="\n".join([
        f"- Pass: error under 10% {SN} (3 e/Å²), against absorptive multislice with atomic water",
        "- Example: 1000 × 1000 Å cell lamella, 25 to 800 nm, 20, 7, 3 Å bands",
        f"- Thickest passing: projections and single scattering {min(proj):.0f} to {max(proj):.0f} nm; "
        f"continuum water {tmax('b5', '20A')} at 20 Å; coarse-grained proteins with continuum water {a20:.0f} nm at 20 Å",
        f"- Averaging: multislice repeating error at 3 Å, {T:.0f} nm: {exact(C['c4']['sys_t']['3A'])} {SN}, "
        f"so N up to {rnd(n3)}",
        "- Source: talk/synthesis/take_home.md, grid_numbers.json",
    ]),
)
COST = dict(
    title="Take Home Messages: Computational Cost",
    top="Example times on one GPU, not shared, for a 1000 × 1000 Å field",
    msgs=[
        dict(icon="bars", lead="Physics: ",
             text=f"single scattering costs {r_ss:.0f}× a projection, multislice {r_ms:.0f}×"),
        dict(icon="absorb", lead="Absorption: ", text=f"the absorptive potential adds {r_abs:.0%} to multislice"),
        dict(icon="cost", lead="Sample: ",
             text=f"making atomic water is most of a run (example: {RC['c']['water_s'] / 60:.0f} of "
                  f"{RC['c']['wall_s'] / 60:.0f} min)"),
        dict(icon="motion", lead="Motion: ",
             text=f"10 frames per tilt cost {G['motion']['frames_cost']:.1f}× a static image"),
        dict(icon="pixels", lead="Pixels: ", text=f"1 Å pixels run {cpx:.1f}× faster than 0.25 Å, for 20 and 7 Å work"),
    ],
    notes="\n".join([
        f"- Per {T:.0f} nm image, 4096², {cn['gpu']}: " + ", ".join(fmt for fmt in
            (f"{cols[r]['s']:.1f} s" if cols[r]["s"] < 10 else f"{cols[r]['s']:.0f} s" for r in "12345"))
        + " (weak phase to absorptive multislice)",
        f"- Per run, 25 to 800 nm, L40S alone: atomic water {RC['c']['wall_s'] / 60:.0f} min, "
        f"{RC['c']['water_s'] / 60:.0f} of it making the water; coarse-grained proteins {RC['a']['wall_s'] / 60:.0f} min; "
        "continuum water not timed alone yet",
        f"- 1 Å pixels, absorbed electrons added back: under 10% {SN} at 20 and 7 Å to 800 nm ({pct(max(e20))} at "
        f"worst), 3 Å past their band limit; GPU time {ct['1024']:.0f} s against {ct['4096']:.0f} s, L40S alone",
        f"- Motion: lookup-table potential per frame, {G['motion']['frames_cost_source']}",
        f"- Source: forward runs/{cn['tag']}/cost_table.json, run summary.json files",
    ]),
)

NOTES_GRID = "\n".join([
    f"- Cell: thickness up to which the error stays under 10% {SN} (3 e/Å²)",
    "- Against absorptive multislice, atomic proteins and water; whole 1000 × 1000 Å field",
    f"- Green: passes at {T:.0f} nm; amber: passes only thinner; red: fails even at 25 nm",
    f"- Times: one {T:.0f} nm image, 4096², {cn['gpu']}; runs 25 to 800 nm, L40S alone",
    f"- Source: forward runs/{G['rowc']}/grid.json; runs/{cn['tag']}/cost_table.json",
])
def rr(r):
    return ", ".join(f"{rng[r][b][0]:.2f} to {rng[r][b][1]:.2f} at {b[:-1]} Å" for b in B)


NOTES_GRID100 = "\n".join([
    f"- Same grid at 100% {SN}; cell: thickness up to which the error stays under it",
    f"- Error / shot noise peaks at {peak_t[0]:.0f} to {peak_t[-1]:.0f} nm, then falls: the shot noise grows faster "
    f"(zero-loss {100 * mI[-1]:.0f}% at 800 nm)",
    f"- Over the line at {over_t[0]:.0f} to {over_t[-1]:.0f} nm: {ff}; "
    + ("all back under it at 800 nm" if back_under == full_fail else f"back under it at 800 nm: {bu or 'none'}"),
    f"- Error / shot noise, 25 to 800 nm, all physics: row (a) {rr('a')}; row (b) {rr('b')}",
    f"- Source: forward runs/{G['rowc']}/grid.json (t_max_1x_nm, error / shot_psd)",
])

out = dict(made=datetime.now().strftime("%Y-%m-%d %H:%M"), lines=LINES, title_100=TITLE_100, take_100=TAKE_100,
           accuracy=ACC, cost=COST, notes_grid=NOTES_GRID, notes_grid100=NOTES_GRID100)
(HERE / "take_home.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))

md = [
    "# Take-home messages, one per main-line slide",
    "",
    f"Updated {out['made']} by the synthesis session from `talk/synthesis/take_home.py` (numbers: "
    f"`grid_numbers.json`, `error_table.json`; reference run `{G['rowc']}`, two water seeds). Units follow "
    "talk/deck/CONVENTIONS.md v05: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, "
    "pass line 10% of the shot noise of one tilt (proposed); thicknesses from the forward session's grid.json. "
    "Format: slide title (v05), then a short fragment for the top of its speaker notes. Text in [brackets] is "
    "provenance, not part of the fragment.",
    "",
]
md += [f"- **{t}**: {s_} [{p_}]" for t, s_, p_ in LINES]
for sl in (ACC, COST):
    md += ["", f"## {sl['title']}", "", f"Top line: {sl['top']}", ""]
    md += ["- " + m["lead"] + m["text"] for m in sl["msgs"]]
(HERE / "take_home.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
