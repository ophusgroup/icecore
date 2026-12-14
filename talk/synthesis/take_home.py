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
LINES = [
    ("Benchmark: Scoring Each Model",
     f"Error power / shot noise power of one 3 e/Å² tilt, 20, 7, 3 Å bands; pass line 10% {SN}, "
     "10%/N for N particles averaged",
     "CONVENTIONS.md v05; FEEDBACK.md"),
    ("Example Benchmark: Atomic Model of a Cell Lamella",
     "One 1000 × 1000 Å slab of cell, 25 to 800 nm; 800 M atoms at 800 nm",
     "forward README (790 M atoms, row c)"),
    ("Benchmark: Images of Thicker Lamellae",
     f"Zero-loss beam {100 * mI[0]:.0f}% at 25 nm, {100 * mI[-1]:.0f}% at 800 nm; shot noise of one tilt "
     f"{shot[-1] / shot[0]:.0f}× higher at 800 nm than at 25 nm",
     f"{G['rowc']} analysis.npz (mean zero-loss intensity)"),
    ("Sample: Tilt Geometry and Minimum Volume",
     "At 60° tilt the projected thickness is 2× the thickness at 0°",
     "1 / cos 60°"),
    ("Sample: Atomic Potentials and Pixel Size",
     "0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2% of 0.05 Å pixels",
     "forward README pixel study (-0.22%)"),
]
if cp1:
    e1 = cp1["add-back"]["error_over_shot_20A"]
    LINES.append(("Physics: Coarse Pixels, Absorbed Electrons",
                  f"{cp1['dx']:.2f} Å pixels, absorbed electrons added back: 20 Å band under 10% {SN} to 800 nm",
                  f"sample_potential/coarse_pixel_summary.json ({pct(max(e1))} at worst); speed-up held until the "
                  "coarse_pixel_mip rerun times each pixel size alone on the L40S; 7 and 3 Å bands to come"))
LINES += [
    ("Sample: Explicit or United-Atom Hydrogen",
     "United atoms: 3× fewer atoms than explicit hydrogen for water, 2× for proteins",
     "sample potential piece; error and cost to come from that piece"),
    ("Sample: Mean Inner Potential of Ice",
     "Isolated-atom water: 4.87 V, 8.7% above the 4.48 ± 0.19 V measured for liquid water",
     "CONVENTIONS.md; Yesibolati et al. 2020"),
    ("Sample: Water Representation",
     f"Continuum water misses solvent noise; under 10% {SN} only to {tmax('b5', '20A')} at 20 Å, "
     "over it at 3 Å even at 25 nm",
     f"forward grid.json; solvent noise {pct(solv['20A'])} to {pct(solv['3A'])} {SN} at {T:.0f} nm, "
     "error_table.json"),
    ("Sample: Protein Representation",
     f"Coarse-grained proteins: under 10% {SN} only to {a20:.0f} nm at 20 Å; over it at 7 and 3 Å even at 25 nm",
     "forward grid.json, cell1000m_rowa"),
    ("Physics: From Projection to Multislice",
     f"Projections and single scattering: under 10% {SN} only to {min(proj):.0f} to {max(proj):.0f} nm; "
     "multislice past 800 nm",
     "forward grid.json, cell1000m_rowc (atomic water)"),
    ("Noise: Poisson, Solvent, and Crowding",
     f"Zero-loss image decays with attenuation length L ≈ 280 nm (Rice et al. 2018: 322 nm); shot noise of one "
     f"tilt {shot[-1] / shot[k]:.0f}× higher at 800 nm than at {T:.0f} nm",
     f"CONVENTIONS.md; {G['rowc']} analysis.npz"),
    ("Beam and Detection: Effects by Priority",
     "Magnification distortion first: 0.5% over 1 µm gives an error 3.1× the shot noise of one tilt at 20 Å",
     "beam and detection piece v03; 7 and 3 Å bands to come from that piece"),
    ("Sample: Beam Induced Motion and Charging",
     f"Water moves 1.8 Å per tilt, 11 Å per series; 10 frames per tilt cost {G['motion']['frames_cost']:.1f}× "
     "a static image",
     "motion piece (closed form, not run on the benchmark); talk/motion/cost_model.json"),
    ("Golden Tests for Correctness Validation",
     "Scattering outside 10 mrad: multislice 1.21 to 1.23 µm, first Born 1.21 µm",
     "golden tests piece; CONVENTIONS.md"),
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
LINES.append((TITLE_100,
              f"At 100% {SN}: all pass to 800 nm except {ff}",
              "this piece; forward grid.json t_max_1x_nm"))
TAKE_100 = ("At the full shot noise of one tilt, all but the phase projections pass at 800 nm" if only_phase
            else f"At the full shot noise of one tilt, {len(full_fail)} of {3 * len(TM) - 3} cells fail before 800 nm")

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
        f"continuum water {tmax('b5', '20A')} at 20 Å; coarse-grained proteins {a20:.0f} nm at 20 Å",
        f"- Averaging: multislice repeating error at 3 Å, {T:.0f} nm: {exact(C['c4']['sys_t']['3A'])} {SN}, "
        f"so N up to {rnd(n3)}",
        "- Source: talk/synthesis/take_home.md, grid_numbers.json",
    ]),
)
COST = dict(
    title="Take Home Messages: Computational Cost",
    top="Example times on one GPU, not shared: 1000 × 1000 Å field, 4096² pixels",
    msgs=[
        dict(icon="bars", lead="Physics: ",
             text=f"single scattering costs {r_ss:.0f}× a projection, multislice {r_ms:.0f}×"),
        dict(icon="absorb", lead="Absorption: ", text=f"the absorptive potential adds {r_abs:.0%} to multislice"),
        dict(icon="cost", lead="Sample: ",
             text=f"making atomic water is most of a run (example: {RC['c']['water_s'] / 60:.0f} of "
                  f"{RC['c']['wall_s'] / 60:.0f} min)"),
        dict(icon="motion", lead="Motion: ",
             text=f"10 frames per tilt cost {G['motion']['frames_cost']:.1f}× a static image"),
    ],
    notes="\n".join([
        f"- Per {T:.0f} nm image, 4096², {cn['gpu']}: " + ", ".join(fmt for fmt in
            (f"{cols[r]['s']:.1f} s" if cols[r]["s"] < 10 else f"{cols[r]['s']:.0f} s" for r in "12345"))
        + " (weak phase to absorptive multislice)",
        f"- Per run, 25 to 800 nm, L40S alone: atomic water {RC['c']['wall_s'] / 60:.0f} min, "
        f"{RC['c']['water_s'] / 60:.0f} of it making the water; coarse-grained proteins {RC['a']['wall_s'] / 60:.0f} min",
        "- Continuum water: not timed alone yet",
        f"- Motion: lookup-table potential per frame, {G['motion']['frames_cost_source']}",
        f"- Source: forward runs/{cn['tag']}/cost_table.json, run summary.json files",
    ]),
)

NOTES_GRID = "\n".join([
    f"- Cell: thickest lamella with error under 10% {SN} (3 e/Å²)",
    "- Against absorptive multislice, atomic proteins and water; whole 1000 × 1000 Å field",
    f"- Green: passes at {T:.0f} nm; amber: passes only thinner; red: fails even at 25 nm",
    f"- Times: one {T:.0f} nm image, 4096², {cn['gpu']}; runs 25 to 800 nm, L40S alone",
    f"- Source: forward runs/{G['rowc']}/grid.json; runs/{cn['tag']}/cost_table.json",
])
NOTES_GRID100 = "\n".join([
    f"- Same grid, pass line at 100% {SN} instead of 10%",
    f"- Fail before 800 nm: {ff}",
    "- The pass line decides which models are enough; 10% is a proposal",
    f"- Source: forward runs/{G['rowc']}/grid.json, t_max_1x_nm",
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
