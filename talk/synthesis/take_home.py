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

# ------------------------------------------------------------------ one fragment per main-line slide (v04)
LINES = [
    ("Benchmark: How We Score Each Model",
     "Error power / shot noise power of one 3 e/Å² tilt; 20, 7, 3 Å bands; pass under 10%, or 10%/N for N particles averaged",
     "CONVENTIONS.md v04; FEEDBACK.md"),
    ("Example Benchmark: Atomic Model of a Cell Lamella",
     "One 1000 × 1000 Å slab of cell, 25 to 800 nm; 790 million atoms at 800 nm",
     "forward README (7.9e8 atoms, row c)"),
    ("Benchmark: Images of Thicker Lamellae",
     f"Zero-loss beam {100 * mI[0]:.0f}% at 25 nm, {100 * mI[-1]:.0f}% at 800 nm; shot noise ×{shot[-1] / shot[0]:.0f}",
     f"{G['rowc']} analysis.npz (mean zero-loss intensity)"),
    ("Sample: Tilt Geometry and Minimum Volume",
     "60° tilt: twice the thickness along the beam",
     "1 / cos 60°"),
    ("Sample: Atomic Potentials and Pixel Size",
     "0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2%",
     "sample potential piece; forward README pixel study (-0.22%)"),
]
if cp1 and cp05:
    e1 = cp1["add-back"]["error_over_shot_20A"]
    LINES.append(("Physics: Coarse Pixels, Absorbed Electrons",
                  f"{cp1['dx']:.2f} Å pixels, absorbed electrons added back: 20 Å band under 10% to 800 nm; "
                  f"{cp05['forward_s'] / cp1['forward_s']:.0f}× faster than {cp05['dx']:.2f} Å",
                  f"sample_potential/coarse_pixel_summary.json ({pct(max(e1))} at worst; {cp1['forward_s']:.0f} s "
                  f"against {cp05['forward_s']:.0f} s for 800 nm, same machine; the Mac 800 nm times in cost_mac "
                  "are memory-bound, so not used); 7 and 3 Å bands to come"))
LINES += [
    ("Sample: Explicit or United-Atom Hydrogen",
     "United atoms: 3× fewer atoms for water, 2× for proteins",
     "sample potential piece; error and cost in v04 units to come"),
    ("Sample: Mean Inner Potential of Ice",
     "Isolated-atom water: 4.87 V, 8.7% above the measured 4.48 ± 0.19 V",
     "CONVENTIONS.md v04; Yesibolati et al. 2020"),
    ("Sample: Water Representation",
     f"Continuum water misses solvent noise; under 10% only to {tmax('b5', '20A')} at 20 Å, "
     "fails at 3 Å",
     f"forward grid.json; solvent noise {pct(solv['20A'])} to {pct(solv['3A'])} of shot noise at {T:.0f} nm, "
     "error_table.json"),
    ("Sample: Protein Representation",
     f"Coarse-grained proteins: under 10% only to {max(TM[f'a{r}']['20A']['t'] for r in range(1, 6)):.0f} nm "
     "at 20 Å; fail at 7 and 3 Å even at 25 nm",
     "forward grid.json, cell1000m_rowa"),
    ("Physics: From Projection to Multislice",
     f"Projections and single scattering: under 10% only to {min(proj):.0f} to {max(proj):.0f} nm; "
     "multislice past 800 nm",
     "forward grid.json, cell1000m_rowc (atomic water)"),
    ("Noise: Poisson, Solvent, and Crowding",
     f"Zero-loss beam decays with L ≈ 280 nm; shot noise ×{shot[-1] / shot[k]:.0f} from {T:.0f} to 800 nm",
     f"CONVENTIONS.md; {G['rowc']} analysis.npz"),
    ("Beam and Detection: Effects by Priority",
     "Magnification distortion first: 0.5% over 1 µm gives 3.1× shot noise at 20 Å",
     "beam and detection piece v03; 7 and 3 Å bands to come from that piece"),
    ("Sample: Beam Induced Motion and Charging",
     "Water moves 1.8 Å per tilt, 11 Å per series; charging shift 0.025 Å, negligible",
     "motion piece (closed form, not run on the benchmark)"),
    ("Golden Tests for Correctness Validation",
     "Scattering outside 10 mrad: multislice 1.21 to 1.23 µm, first Born 1.21 µm",
     "golden tests piece; CONVENTIONS.md"),
    ("Tradeoffs: Accuracy and Computational Cost",
     f"Only multislice with atomic water passes at 800 nm; all others fail by {max(proj):.0f} nm",
     "this piece; forward grid.json"),
]

# ------------------------------------------------------------------ the Take Home Messages slide (five lines)
SLIDE = [
    dict(icon="tomogram", lead="Physics: ",
         runs=[[f"only multislice passes at 800 nm; the rest fail by {max(proj):.0f} nm", ""]]),
    dict(icon="average", lead="Averaging: ",
         runs=[[f"multislice stays under 10%/N to N = {rnd(n3)} at 3 Å, {T:.0f} nm", ""]]),
    dict(icon="water", lead="Continuum water: ",
         runs=[[f"misses solvent noise; passes only to {tmax('b5', '20A')} at 20 Å", ""]]),
    dict(icon="beads", lead="Coarse-grained proteins: ",
         runs=[["fail at 7 and 3 Å even at 25 nm", ""]]),
    dict(icon="cost", lead="Cost: ",
         runs=[[f"making the atomic water takes {RC['c']['water_s'] / 60:.0f} of the {RC['c']['wall_s'] / 60:.0f} "
                f"min of a run", ""]]),
]

RUNG = {"1": "weak phase", "2": "strong phase", "3": "single scattering", "4": "multislice"}
ROW = {"a": "coarse-grained ", "b": "continuum-water ", "c": ""}
ff_by = {}
for kk, b in sorted(full_fail, key=lambda x: (x[0], -int(x[1][:-1]))):
    ff_by.setdefault(kk, []).append(b[:-1])
ff = "; ".join(f"{ROW[kk[0]]}{RUNG[kk[1]]} at {' and '.join(v)} Å" for kk, v in ff_by.items())
NOTES_GRID = "\n".join([
    "- Cell: thickest lamella with error under 10% of shot noise of one 3 e/Å² tilt",
    "- Against inelastic multislice, atomic proteins and water; whole 1000 × 1000 Å field",
    f"- At the full shot noise instead: all pass to 800 nm except {ff}",
    f"- Times: one {T:.0f} nm image, 4096², {cn['gpu']}; runs 25 to 800 nm, L40S alone",
    f"- Source: forward runs/{G['rowc']}/grid.json; runs/{cn['tag']}/cost_table.json",
])
NOTES_TH = "\n".join([
    "- Error under 10% of shot noise of one 3 e/Å² tilt; against our best model, not experiment",
    f"- Multislice at {T:.0f} nm: {exact(C['c4']['total_t']['20A'])}, {exact(C['c4']['total_t']['7A'])}, "
    f"{exact(C['c4']['total_t']['3A'])} (20, 7, 3 Å)",
    f"- Inelastic term: {cols['5']['s'] / cols['4']['s'] - 1:.0%} more time than multislice; sets the shot noise",
    f"- Coarse-grained run {RC['a']['wall_s'] / 60:.0f} min, atomic water {RC['c']['wall_s'] / 60:.0f} min "
    "(L40S alone)",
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
    "pass line 10% (proposed); thicknesses from the forward session's grid.json. Format: slide title (v04), then a "
    "short fragment for the top of its speaker notes. Text in [brackets] is provenance, not part of the fragment.",
    "",
]
md += [f"- **{t}**: {s} [{p}]" for t, s, p in LINES]
md += ["", "## Take Home Messages slide (five lines)", ""]
md += ["- " + m["lead"] + "".join(r[0] for r in m["runs"]) for m in SLIDE]
(HERE / "take_home.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
