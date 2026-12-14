"""Take-home messages: take_home.md (one line per main-line slide) and take_home.json (slide text, notes).

    ~/data/icecore/env/scene/bin/python take_home.py      (after grid_numbers.py)

Numbers from the benchmark runs come from grid_numbers.json; numbers from the slide pieces are typed
here with the piece they come from, so they can be checked against it. Provisional numbers are tagged.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / "grid_numbers.json").read_text())
C = G["cells"]
seed1 = len(G["rowc_seeds"]) < 2


def n(x):
    if x < 10:
        return f"{x:.1f}"
    import math
    d = int(math.floor(math.log10(x))) - 1
    return f"{int(round(x / 10 ** d) * 10 ** d):,}"


def tmax4(key):
    """Thickest lamella with the 4 A systematic error below one tilt's noise (N_max >= 1), nm."""
    import math
    t, nm = G["thicknesses_nm"], C[key]["nmax4_total"]
    for i in range(len(t) - 1):
        if nm[i] >= 1 > nm[i + 1]:
            a, b = math.log(nm[i]), math.log(nm[i + 1])
            return math.exp(math.log(t[i]) + (math.log(t[i + 1]) - math.log(t[i])) * a / (a - b))
    return t[-1] if nm[-1] >= 1 else t[0]


PROV_ROWC = f"[provisional: {G['rowc']}, water seed 1 only]" if seed1 else f"[{G['rowc']}, two water seeds]"
PROV_W = ("[continuum-water contrast split from water seed 1 only; the water session reruns it with seed 2]"
          if "seed1" in C["b5"]["prov"] else "")
PROV_STANDIN = "[slide still shows the 256 Å stand-in scene; number is cell1000]"
ms4 = C["c4"]["nmax4"]
proj4 = min(C["c1"]["nmax4"], C["c2"]["nmax4"])
proj_t = 10 * round(min(tmax4("c1"), tmax4("c2")) / 10)
ss4 = C["c3"]["nmax4"]
cw4 = C["b5"]["nmax4"]
nmin20 = min(C[k]["nmax20_min"] for k in C if not C[k].get("reference"))
sc = G["sample_cost"]
CN = G["cost_note"]


def pct(r):
    v = G["columns"][str(r)]["cost_rel"] if str(r) in G["columns"] else G["columns"][r]["cost_rel"]
    return f"{round(100 * v):d}%"


COST_SRC = ("These are from the 256 Å stand-in scene and will be replaced by the cell1000 cost table."
            if CN.get("prov") == "standin" else
            f"These are clean timings of the full cell1000 image, {CN['n']}² pixels, on the Mac GPU, at {CN['thickness_nm']:.0f} nm."
            + "".join(f" At {o['thickness_nm']:.0f} nm the inelastic multislice took {round(100 * (o['over_linear'][-1] - 1)):d}% longer than linear scaling predicts, most likely memory pressure on the GPU, so we quote {CN['thickness_nm']:.0f} nm."
                      for o in CN.get("outliers", [])))
scm = G.get("sample_cost_mac", sc)
lo_c, hi_c = sorted([scm["water_over_physics"], sc["water_over_physics"]])
mot = G["motion"]
P = G["protein_20S"]
cpg = G["coarse_pixel"]["grids"]
cp1, cp05 = cpg["1024"], cpg["2048"]
zlp = G["mean_I_zlp"]

# (title, sentence, provenance or source note)
LINES = [
    ("Benchmark: Atomic Model of a Cell Lamella",
     "One atomic model of a slab of cell, 1000 × 1000 Å across, is cut into nested lamellae from 25 to 800 nm "
     "that share one mid-plane; the 800 nm lamella holds 790 million atoms, 586 million of them water.",
     "forward README (7.9e8 atoms, row c); water slide notes (586 million water)"),
    ("Benchmark: How We Score Each Model",
     "An error that differs from particle to particle is compared with the noise of one 3 e/Å² tilt; an error that "
     "repeats in every copy is read as N_max, the number of particles we can average before it shows.",
     "noise slide notes (N_max definition, approved by Colin 17:50)"),
    ("Benchmark: Images of Thicker Lamellae",
     f"The vesicle on the mid-plane fades out by 200 nm even without noise, and the zero-loss beam falls from "
     f"{100 * zlp[0]:.0f}% of the electrons at 25 nm to {100 * zlp[-1]:.0f}% at 800 nm.",
     f"hero piece; zero-loss fractions from {G['rowc']} analysis.npz"),
    ("Benchmark: Targets at the Mid-Plane",
     "Neither the ribosome nor the 20S proteasome stands out from the crowded cytoplasm in one projection, even at "
     "25 nm, so we score every model by its error power, not by eye.",
     "hero piece"),
    ("Sample: Atomic Potentials and Pixel Size",
     "With the absorptive term, 0.25 Å pixels give the transmission through 800 nm to within 0.2%.",
     "sample potential piece; forward README pixel study (-0.22%)"),
    ("Physics: Coarse Pixels, Absorbed Electrons",
     f"With the absorbed electrons added back, {cp1['dx']:.2f} Å pixels keep N_max at {cp1['nmax20_min']:.0f} or more "
     f"near 20 Å and 4 Å up to 800 nm, and an 800 nm image takes {cp1['forward_s']:.0f} s instead of "
     f"{cp05['forward_s']:.0f} s at {cp05['dx']:.2f} Å; coarser pixels run no faster.",
     "sample potential piece v02 slide 4, coarse_pixel_summary.json (zero-loss counting noise, lowest N_max near "
     f"400 nm); {PROV_ROWC}"),
    ("Sample: Explicit or United-Atom Hydrogen",
     "United atoms cut the atom count 3 times for water and 2 times for proteins; for proteins the error at 4 Å is "
     "2.0% of the signal and repeats in every copy.",
     "sample potential piece; forward README hydrogen study"),
    ("Sample: Water Representation",
     f"Continuum water is adequate for one tomogram at every thickness, but its contrast bias limits a 4 Å average "
     f"to about {n(cw4)} particles at 200 nm.",
     f"water piece and talk/water continuum_error.npz; {PROV_ROWC} {PROV_W}"),
    ("Sample: Protein Representation",
     f"Residue beads are adequate for one tomogram, but near 4 Å the 20S needs every atom: N_max is about "
     f"{n(P['nmax4_beads'])} for beads and {n(P['nmax4_ua'])} for united atoms.",
     "protein numbers.json (20S alone, 100 nm counting noise); slide says '10^4 copies ... 2.4x', same numbers"),
    ("Physics: From Projection to Multislice",
     f"Near 20 Å every rung stays below the noise of one tilt up to 800 nm; near 4 Å the projections fail above "
     f"about {proj_t:.0f} nm, and multislice reaches N_max of {n(ms4)} at 200 nm.",
     f"{PROV_STANDIN} {PROV_ROWC}"),
    ("Physics: Slice and Pixel Size Convergence",
     "2.5 Å slices keep N_max above 30,000 and 0.25 Å pixels above 600, up to 800 nm.",
     "physics ladder piece (64 Å column)"),
    ("Noise: Poisson, Solvent, and Crowding",
     f"In the cell the zero-loss beam decays with L ≈ 280 nm, so the counting noise of one tilt grows "
     f"{zlp[3] / zlp[-1]:.0f} times from 200 to 800 nm.",
     f"noise notes (L ~ 280 nm, cell1000 seed 1); zero-loss fractions from {G['rowc']}; noise slide still a draft"),
    ("Beam and Detection: Effects by Priority",
     "Near 20 Å a 0.5% magnification distortion over 1 µm is 3.1 times the noise of one tilt; the CTF, defocus per "
     "tilt and the tilt geometry come next, and each costs under 1% of a 200 nm run.",
     "beam and detection piece"),
    ("Sample: Beam Induced Motion and Charging",
     "Water moves 1.8 Å rms in each tilt of 3 e/Å² and 11 Å over a series, so a static water model holds near "
     "20 Å but not near 4 Å; the charging lens moves features by 0.025 Å.",
     "motion piece (closed form, not yet run on the benchmark)"),
    ("Golden Tests for Correctness Validation",
     "Our multislice gives 1.21 to 1.23 µm for scattering outside 10 mrad, as first Born theory does (1.21 µm), "
     "and the tests caught a water lattice that grew with thickness.",
     "golden tests piece"),
    ("Learned Surrogates: Water Ice Scattering",
     "A Gaussian field with the measured slice spectrum and neighbor correlation matches transmission to 0.1% and "
     "the 4 Å solvent noise to 4% through 200 nm of water, without water atoms.",
     "water piece (128 Å box)"),
    ("Learned Surrogates: Coarse Graining Proteins",
     "One stamp per molecule is enough near 20 Å; near 4 Å the 20S needs 2 stamps and the ribosome 6.",
     "protein piece"),
    ("Tradeoffs: Accuracy and Computational Cost",
     f"For one tomogram near 20 Å every combination we ran is adequate up to 800 nm; for a 4 Å average only "
     f"multislice with atomic water passes, with N_max of {n(ms4)} at 200 nm.",
     f"this piece; {PROV_ROWC}"),
]

SLIDE = [
    dict(icon="tomogram", lead="One tomogram, 20 Å: ", runs=[["even the weak phase projection holds to 800 nm", ""]]),
    dict(icon="average", lead="Averaging, 4 Å: ",
         runs=[["N", ""], ["max", "s"], [f" {n(ms4)} for multislice, {n(proj4)} for projection", ""]]),
    dict(icon="water", lead="Continuum water: ", runs=[[f"its contrast bias limits averages to {n(cw4)} particles", ""]]),
    dict(icon="cost", lead="Cost: ",
         runs=[[f"making the atomic water takes {lo_c:.0f} to {hi_c:.0f}× as long as all the physics", ""]]),
    dict(icon="motion", lead="Motion: ", runs=[["water moves 1.8 Å in each tilt, which matters at 4 Å only", ""]]),
]
FOOT = [["cell1000, 300 kV, 3 µm underfocus, 3 e/Å² per tilt; N", ""], ["max", "s"],
        [" at 200 nm; relative to our best model" + (" (one water seed)" if seed1 else ""), ""]]

NOTES_GRID = f"""This is the whole benchmark on one slide. Across the top is the physics, from the weak phase projection to multislice with inelastic attenuation, and down the side is how we represent the sample. Every cell is one forward model of the same atomic model of a cell, imaged at 300 kV with 3 µm underfocus at the mid-plane of the lamella and a 10 mrad aperture, and compared with our reference, multislice with atomic water and zero-loss attenuation. These errors are relative to our best model, not to experiment.

Each cell has two numbers. The top one is for a single tomogram near 20 Å: the thickest lamella at which the error stays below the counting noise of one tilt of 3 e/Å². We simulated 25 to 800 nm, so 800 nm is the largest value. The bottom one is for subtomogram averaging near 4 Å: N_max, the counting noise of one tilt over the power of the error that repeats in every copy, for a 200 nm lamella. It is the number of particles we can average before the model error shows.

Colors: near 20 Å, green means adequate at every thickness with the error under a third of the noise, amber means adequate but with less margin than that (N_max between 1 and 3 somewhere up to 800 nm), red means it fails below 200 nm. Near 4 Å, green is N_max of 10,000 or more, amber 100 to 10,000, red under 100. Grey is not run.

Near 20 Å every combination we ran stays below the noise of one tilt up to 800 nm. The weak phase projection has the least margin, N_max {C['c1']['nmax20_min']:.1f} at its worst thickness. Near 4 Å it is different. The projections give N_max of {n(C['c1']['nmax4'])} and {n(C['c2']['nmax4'])} at 200 nm, single scattering {n(ss4)}, and multislice {n(ms4)}. The inelastic attenuation itself barely changes the contrast; it costs dose. Continuum water has a systematic contrast bias that limits an average to about {n(cw4)} particles at 200 nm; that bias is flat in spatial frequency, so one scale factor per thickness could correct it. For rows (a) and (b) with the approximate rungs, the error also contains solvent texture that differs from particle to particle, so the number shown is a lower bound on N_max.

Cost is in the margins. Under each column is the cost of that physics for one {CN['thickness_nm']:.0f} nm image once the atoms are in memory, relative to the reference: the projections cost about {pct(1)} of inelastic multislice, single scattering about {pct(3)}, multislice without the inelastic term about {pct(4)}. {COST_SRC} Beside each row is the cost of a whole pass with that sample, relative to atomic water on the same machine. Continuum water as we coded it saves nothing ({G['row_cost']['b'].get('rel_to_c', 1):.2f}), because rasterizing the solvent mask costs as much as making the water. In our row (c) runs, making the atomic water took {lo_c:.1f} to {hi_c:.1f} times as long as building the potentials and running multislice together (Mac and L40S workstation).

The motion row is not run on the benchmark. The closed-form estimates for a 100 nm lamella and one tilt of 3 e/Å² in 10 frames: damage lowers the signal by {100 * (1 - mot['damage20']):.0f}% near 20 Å and {100 * (1 - mot['damage4']):.0f}% near 4 Å (Grant and Grigorieff critical exposure), water motion lowers the solvent noise power to {mot['water20']:.2f} and {mot['water4']:.2f} of a static water model, and a lamella tilt of {mot['tilt_half4_mrad']:.0f} mrad during the tilt halves the 4 Å signal at the faces. Ten frames per tilt cost {mot['frames_cost']:.1f} times a static image.

The reference is converged to about the same level: on a 64 Å column, 0.25 Å pixels keep N_max above 600 up to 800 nm and 2.5 Å slices above 30,000, so N_max values far above that measure agreement with the reference, not accuracy.

Provenance: the reference and row (c) are from {G['rowc']}{', one water seed' if seed1 else ', two water seeds'}; row (b) is {G['rowb']}. The continuum-water contrast split (the {n(C['b5']['nmax4'])}) {'still uses water seed 1 only' if PROV_W else 'uses both water seeds'}. Row (a) {'is running' if G['rows'].get('a', {}).get('status') == 'pending' else 'is from ' + G['rows']['a']['tag']}. Daggers on the slide mark the stand-in cost numbers, the double dagger a number from one water seed, the star an estimate."""

NOTES_TH = "\n\n".join([
    "Five things to take home, each from one of the earlier slides.",
    f"First, for a single tomogram near 20 Å, the cheapest physics is good enough: even the weak phase projection keeps its error below the noise of one 3 e/Å² tilt up to 800 nm, and so does continuum water. The smallest N_max anywhere in the grid near 20 Å is {nmin20:.1f}.",
    f"Second, subtomogram averaging near 4 Å needs multislice with atomic water. In a 200 nm lamella the projections give N_max of {n(proj4)} and single scattering {n(ss4)}, against {n(ms4)} for multislice. The projections fail because they have no depth of field.",
    f"Third, continuum water is fine for a tomogram but biases the contrast, because it scatters nothing out of the unscattered wave. That bias limits a 4 Å average to about {n(cw4)} particles at 200 nm. It is flat in spatial frequency, so it could be corrected with one number per thickness.",
    f"Fourth, the cost is in the sample, not the physics. In our row (c) run on the L40S workstation, making the atomic water took {sc['water_over_potential']:.1f} times as long as building the potentials and {sc['water_over_physics']:.1f} times as long as potentials and multislice together; multislice itself was {100 * sc['multislice_share']:.0f}% of the run. On the busy Mac the same ratio was {scm['water_over_physics']:.1f}. This is why the water surrogate matters.",
    f"Fifth, motion. Water moves about 1.8 Å rms in each tilt of 3 e/Å², so a static water model has the wrong solvent noise near 4 Å, {mot['water4']:.2f} of the static value in one tilt, but near 20 Å it changes by {100 * (1 - mot['water20']):.0f}%. These are closed-form estimates; the frame-by-frame run is ready but not done.",
    "All errors are relative to our best model, not to experiment, at 300 kV with 3 µm underfocus measured at the mid-plane of the lamella.",
])


def main():
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    md = [f"# Take-home messages, one per main-line slide", "",
          f"Updated {stamp} by the synthesis session from `talk/synthesis/take_home.py` (numbers: "
          f"`grid_numbers.json`, reference run `{G['rowc']}`). Format: slide title, then the sentence for the first "
          "line of its speaker notes. Text in [brackets] after a line is provenance, not part of the sentence.", ""]
    for title, sent, src in LINES:
        md.append(f"- **{title}**: {sent} [{src}]")
    md += ["", "## Take Home Messages slide (five lines)", ""]
    for m in SLIDE:
        md.append(f"- {m['lead']}" + "".join(t if st != "s" else "_" + t for t, st in m["runs"]))
    (HERE / "take_home.md").write_text("\n".join(md) + "\n")
    (HERE / "take_home.json").write_text(json.dumps(dict(
        lines=[dict(title=t, sentence=s, source=src) for t, s, src in LINES], slide_title="Take Home Messages",
        slide=SLIDE, slide_footnote=FOOT, notes_grid=NOTES_GRID, notes_takehome=NOTES_TH), indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main()
