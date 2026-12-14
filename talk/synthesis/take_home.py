"""Take-home sentence for every main-line slide (take_home.md), the Take Home Messages slide and the speaker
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

# ------------------------------------------------------------------ one sentence per main-line slide (v04)
LINES = [
    ("Benchmark: How We Score Each Model",
     "We compare every model with our best model as error power over the shot noise power of one 3 e/Å² tilt, "
     "in the 20, 7 and 3 Å bands; the proposed pass line is 10%, or 10%/N for an average of N particles.",
     "CONVENTIONS.md v04; FEEDBACK.md"),
    ("Example Benchmark: Atomic Model of a Cell Lamella",
     "One atomic model of a slab of cell, 1000 × 1000 Å across, gives lamellae from 25 to 800 nm; the 800 nm "
     "lamella holds 790 million atoms, 586 million of them water.",
     "forward README (7.9e8 atoms, row c); water slide notes (586 million water)"),
    ("Benchmark: Images of Thicker Lamellae",
     f"The zero-loss beam falls from {100 * mI[0]:.0f}% of the electrons at 25 nm to {100 * mI[-1]:.0f}% at 800 nm, "
     f"so the shot noise of one tilt grows {shot[-1] / shot[0]:.0f} times.",
     f"{G['rowc']} analysis.npz (mean zero-loss intensity)"),
    ("Sample: Tilt Geometry and Minimum Volume",
     "At 60° tilt a flat lamella is twice as thick along the beam as at 0°.",
     "1 / cos 60°; the tilt piece will add the simulation volume"),
    ("Sample: Atomic Potentials and Pixel Size",
     "With the absorptive term, 0.25 Å pixels give the transmission through 800 nm to within 0.2%.",
     "sample potential piece; forward README pixel study (-0.22%)"),
]
if cp1 and cp05:
    e1 = cp1["add-back"]["error_over_shot_20A"]
    LINES.append(("Physics: Coarse Pixels, Absorbed Electrons",
                  f"With the absorbed electrons added back, {cp1['dx']:.2f} Å pixels stay under 10% of the shot noise "
                  f"in the 20 Å band up to 800 nm ({pct(max(e1))} at worst), and an 800 nm image takes "
                  f"{cp1['forward_s']:.0f} s instead of {cp05['forward_s']:.0f} s at {cp05['dx']:.2f} Å.",
                  "sample_potential/coarse_pixel_summary.json (20 Å band; 7 and 3 Å bands to come from that piece)"))
LINES += [
    ("Sample: Explicit or United-Atom Hydrogen",
     "United atoms cut the atom count 3 times for water and 2 times for proteins.",
     "sample potential piece; error and compute cost in the v04 units to come from that piece"),
    ("Sample: Mean Inner Potential of Ice",
     "Isolated-atom water gives a mean inner potential of 4.87 V at 1.00 g/cm³, 8.7% above the 4.48 ± 0.19 V "
     "measured for liquid water (Yesibolati et al. 2020).",
     "CONVENTIONS.md v04"),
    ("Sample: Water Representation",
     f"At {T:.0f} nm continuum water leaves out solvent noise of {pct(solv['20A'])} to {pct(solv['3A'])} of the "
     f"shot noise of one tilt, and its error that repeats in every copy is {pct(b5['sys_t']['3A'])} at 3 Å.",
     "error_table.json (cell1000s_rowb against cell1000m_rowc seeds 1 and 2, the water session's split)"),
    ("Sample: Protein Representation",
     f"At {T:.0f} nm coarse-grained proteins give an error of {pct(min(a_tot))} to {pct(max(a_tot))} of the "
     f"shot noise in every band, whatever the physics.",
     "error_table.json (cell1000m_rowa, whole field)"),
    ("Physics: From Projection to Multislice",
     f"At {T:.0f} nm the error of the weak phase projection is {pct(C['c1']['total_t']['20A'])}, "
     f"{pct(C['c1']['total_t']['7A'])} and {pct(C['c1']['total_t']['3A'])} of the shot noise in the 20, 7 and 3 Å "
     f"bands, and of multislice {pct(c4max)}.",
     "error_table.json (cell1000m_rowc, atomic water)"),
    ("Noise: Poisson, Solvent, and Crowding",
     f"In the cell the zero-loss beam decays with L ≈ 280 nm, so the shot noise of one tilt grows "
     f"{shot[-1] / shot[k]:.0f} times from {T:.0f} to 800 nm.",
     f"CONVENTIONS.md (L about 280 nm); {G['rowc']} analysis.npz"),
    ("Beam and Detection: Effects by Priority",
     "In the 20 Å band a 0.5% magnification distortion over 1 µm gives an error 3.1 times the shot noise of one "
     "tilt; the CTF, defocus per tilt and the tilt geometry come next.",
     "beam and detection piece v03; 7 and 3 Å bands to come from that piece"),
    ("Sample: Beam Induced Motion and Charging",
     "Water moves 1.8 Å rms in each tilt of 3 e/Å² and 11 Å over a series; the charging lens moves features by "
     "0.025 Å at 50 nm.",
     "motion piece (closed form, not run on the benchmark)"),
    ("Golden Tests for Correctness Validation",
     "Check scattering outside the aperture against first Born theory: our multislice gives 1.21 to 1.23 µm for "
     "10 mrad, first Born 1.21 µm.",
     "golden tests piece; CONVENTIONS.md"),
    ("Tradeoffs: Accuracy and Computational Cost",
     f"At {T:.0f} nm only multislice with atomic water stays under 10% of the shot noise of one tilt in all three "
     f"bands; every other model is off by {pct(lo_other)} to {pct(hi_other)}.",
     "this piece; error_table.json"),
]

# ------------------------------------------------------------------ the Take Home Messages slide (five lines)
SLIDE = [
    dict(icon="tomogram", lead="Physics: ",
         runs=[[f"only multislice stays under 10% of shot noise at {T:.0f} nm", ""]]),
    dict(icon="average", lead="Averaging: ",
         runs=[[f"multislice stays under 10%/N up to N = {rnd(n3)} at 3 Å", ""]]),
    dict(icon="water", lead="Continuum water: ",
         runs=[[f"leaves out solvent noise of {pct(solv['20A'])} to {pct(solv['3A'])} of shot noise", ""]]),
    dict(icon="beads", lead="Coarse-grained proteins: ",
         runs=[[f"error of {pct(min(a_tot))} to {pct(max(a_tot))} in every band", ""]]),
    dict(icon="cost", lead="Cost: ",
         runs=[[f"making the atomic water takes {RC['c']['water_s'] / 60:.0f} of the {RC['c']['wall_s'] / 60:.0f} "
                f"min of a run", ""]]),
]

NOTES_GRID = "\n".join([
    f"- Error power / shot noise power of one 3 e/Å² tilt (energy filtered), {T:.0f} nm, against inelastic "
    "multislice with atomic water; whole 1000 × 1000 Å field",
    "- Pass line 10% (proposal); for an average of N particles the part that repeats in every copy must stay "
    f"under 10%/N: multislice at 3 Å {exact(C['c4']['sys_t']['3A'])}",
    f"- Continuum-water rows: most of the error is solvent noise left out ({pct(solv['20A'])}, {pct(solv['7A'])}, "
    f"{pct(solv['3A'])}); the repeating part is {pct(b5['sys_t']['20A'])}, {pct(b5['sys_t']['7A'])}, "
    f"{pct(b5['sys_t']['3A'])}",
    f"- Image times: {T:.0f} nm, 4096² pixels, {cn['gpu']}; run times: 25 to 800 nm, all rungs, L40S GPU alone; "
    "row (b) ran only on a shared GPU",
    f"- Source: talk/synthesis/error_table.json ({G['rowc']} seeds 1 and 2, {G['rows'].get('b', '')}, "
    f"{G['rows'].get('a', '')}); runs/{cn['tag']}/cost_table.json",
])
NOTES_TH = "\n".join([
    f"- All at {T:.0f} nm, 3 e/Å² per tilt, against our best model, not experiment",
    f"- Multislice: {exact(C['c4']['total_t']['20A'])}, {exact(C['c4']['total_t']['7A'])}, "
    f"{exact(C['c4']['total_t']['3A'])} (20, 7, 3 Å); projection {pct(C['c1']['total_t']['20A'])}, "
    f"{pct(C['c1']['total_t']['7A'])}, {pct(C['c1']['total_t']['3A'])}",
    f"- Inelastic term: {cols['5']['s'] / cols['4']['s'] - 1:.0%} more time than multislice; changes the contrast "
    "by under 0.01%, sets the shot noise",
    f"- Coarse-grained run {RC['a']['wall_s'] / 60:.0f} min against {RC['c']['wall_s'] / 60:.0f} min "
    "(L40S, GPU alone)",
    "- Source: talk/synthesis/take_home.md, grid_numbers.json",
])

out = dict(made=datetime.now().strftime("%Y-%m-%d %H:%M"), lines=LINES, slide_title="Take Home Messages",
           slide=SLIDE, slide_footnote=[], notes_grid=NOTES_GRID, notes_takehome=NOTES_TH)
(HERE / "take_home.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))

md = [
    "# Take-home messages, one per main-line slide",
    "",
    f"Updated {out['made']} by the synthesis session from `talk/synthesis/take_home.py` (numbers: "
    f"`grid_numbers.json`, `error_table.json`; reference run `{G['rowc']}`, two water seeds). Units follow "
    "talk/deck/CONVENTIONS.md v04: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, "
    "proposed pass line 10%. Format: slide title (v04), then the sentence for the first line of its speaker "
    "notes. Text in [brackets] after a line is provenance, not part of the sentence.",
    "",
]
md += [f"- **{t}**: {s} [{p}]" for t, s, p in LINES]
md += ["", "## Take Home Messages slide (five lines)", ""]
md += ["- " + m["lead"] + "".join(r[0] for r in m["runs"]) for m in SLIDE]
(HERE / "take_home.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
