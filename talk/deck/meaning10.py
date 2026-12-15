"""Build "Benchmark: Meaning of 10% Error", the slide that replaces "What a 10% Error Means" (Colin, 15 Dec: "not fully
justified, I think the audience will push back on this").

    /Users/cophus/miniconda3/bin/python3 meaning10.py      (after fig_meaning10.py)

The argument: FSC = 0.143 is where the data correlates 0.50 with the true structure. There the signal is a third of the
noise left, so an error of a tenth of that noise is a third of the weakest signal anyone trusts.
"""
import json

import pass_line as P
from pass_line import C, E, FIG, HERE, TALK, rule, text
from pptx import Presentation
from pptx.oxml.ns import qn

M = json.loads((HERE / "meaning10.json").read_text())
W = json.loads((HERE.parent / "synthesis/error_table.json").read_text())
water = [100 * W["solvent"][3][b] / W["shot"][3] for b in ("20A", "7A", "3A")]        # 200 nm
mc = M["monte_carlo_at_limit"]

NOTE = "\n".join([
    "Take home: At the resolution limit, a model with 10% error is still closer to the true structure than the data",
    "- Noise on this slide is Poisson (shot) noise only: electron counting, averaged over enough copies for a 3 Å limit. No detector noise, motion or alignment error. Model error is given as a fraction of this Poisson noise power",
    "- The question: how wrong may a model be before it is worse than the data we compare it to",
    "- Everyone accepts FSC = 0.143 as the resolution limit. It means the map correlates 0.50 with the true structure there (Rosenthal and Henderson 2003), so signal power is 2 × 0.143 / (1 − 0.143) = 33% of the noise left",
    "- 10% error is a third of that weakest signal, and the model correlates 0.88 with the truth. 30% error is as large as the signal. At 100% the model is as wrong as the data",
    "- Same rule for any N: noise left is the shot noise of one tilt for one tomogram, 1 / N of it for an average (next slide)",
    "- Powers, in each resolution band. C = √(S / (S + E)), error unrelated to the signal; worst case for a 10% error is 0.84, not 0.88",
    f"- Checked with noisy half sets of the 20S proteasome: FSC {mc['half_set_fsc']:.2f}, data {mc['data']:.2f}, models {mc['model_0.1']:.2f}, {mc['model_0.3']:.2f}, {mc['model_1']:.2f}",
    "- Chart: simulated 20S proteasome, B = 100 Å², noise set for a 3 Å limit",
    "Questions to expect",
    "- Why not 5% or 20%? It is a round number on a smooth scale, a proposal for the panel. The recommendation does not depend on it: multislice with atomic proteins and water passes at 10, 30 and 100%. The line only decides which shortcuts are allowed",
    f"- Why not much stricter? Nobody knows where the water molecules are. Another water arrangement changes a 200 nm tilt by {water[0]:.0f}, {water[1]:.0f}, {water[2]:.0f}% of its shot noise (20 Å shapes, 7 Å helices, 3 Å side chains), and averages down the same way. In lamellae under 100 nm the water noise is smaller, 4 to 10% at 25 nm",
    "- Why the noise of one tilt and not of the whole series? With 3° steps and a 200 nm lamella, any detail finer than about 10 nm is measured by one tilt only (slices of Fourier space 1 / 200 nm thick). The other tilts do not average it",
    "- Could you still detect a 10% error? Yes, if you know its pattern and sum over a whole particle. The rule is for each resolution band, where the eye and the FSC work",
    "- Template matching at high resolution does sum over a whole particle, so there the error must be small against the signal of that particle: for one 20S proteasome in one tilt of 100 nm, about 33% of the shot noise for 20 Å shapes, 6% for 7 Å helices, 3% for 3 Å side chains. Use the strict models",
])


def slide(prs):
    s = P.new(prs, "Benchmark: Meaning of 10% Error", NOTE)
    text(s, 0.35, 1.08, 5.75, 0.34, [[("Accuracy limited by Poisson (shot) noise", "b")]], size=18, align=C)
    p = s.shapes.add_picture(str(FIG / "meaning10.png"), E(0.30), E(1.46), width=E(5.80))
    p._element.nvPicPr.cNvPr.set("descr", "correlation with the true structure against resolution, for the data and for models with 10, 30 and 100% error")
    text(s, 0.35, 5.80, 5.75, 0.28, [[("Average of simulated 20S proteasomes, 3 Å limit", "g")]], size=13, align=C)

    xl, wl, x0, w = 6.45, 3.05, 9.46, 1.16
    text(s, xl, 1.08, 6.5, 0.34, [[("At the resolution limit, FSC = 0.143", "b")]], size=18)
    text(s, xl, 1.46, 6.5, 0.30, ["Signal power is only 33% of the Poisson noise power"], size=16)
    text(s, xl, 2.02, wl, 0.40, [[("Model error / Poisson noise", "b")]], size=15)
    cols = (("0.1", "10%", P.GREEN), ("0.3", "30%", P.RGBColor(0xC9, 0x6A, 0x00)), ("1", "100%", P.RED))
    ys = (2.60, 3.28)
    for i, (k, lab, rgb) in enumerate(cols):
        x = x0 + i * w
        text(s, x, 2.02, w, 0.40, [[(lab, "b")]], size=20, align=C, color=rgb)
        b = "b" if i == 0 else ""
        text(s, x, ys[0], w, 0.50, [[(f"{M['error_over_weakest_signal'][k]:.1f}×", b)]], size=18, align=C)
        text(s, x, ys[1], w, 0.50, [[(f"{M['less_dose_pct'][k]:.0f}%", b)]], size=18, align=C)
    text(s, xl, ys[0], wl, 0.50, ["Error / signal power"], size=16)
    text(s, xl, ys[1], wl, 0.50, ["Same as losing this", "much dose or particles"], size=15)
    for y in (2.50, 3.19, 3.87):
        rule(s, xl, x0 + 3 * w, y)
    text(s, xl, 4.02, 6.5, 0.56, ["We do not know the water positions, which change",
                                  f"one 200 nm tilt by {water[0]:.0f} to {water[2]:.0f}% of its Poisson noise"], size=16)
    text(s, xl, 4.74, 6.5, 0.56, ["Multislice with atomic proteins and water passes all three,",
                                  "so the limit only affects which approximations we can use"], size=16)
    text(s, xl, 5.55, 6.5, 0.50, [[("Poisson noise: one tilt / ", "g"), ("N", "mg"), (" for an average of ", "g"), ("N", "mg")],
                                  [("Rosenthal and Henderson, J. Mol. Biol. 2003", "g")]], size=13)
    P.take_home(s, [("At the resolution limit, a model with 10% error is still closer to the true structure than the data", "")])


prs = Presentation(TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx")
ids = prs.slides._sldIdLst
old = list(ids)
slide(prs)
for el in old:
    prs.part.drop_rel(el.get(qn("r:id")))
    ids.remove(el)
print("\n".join(P.problems) or "no layout problems")
out = TALK / "20261215_CZI_cryoET_slide9_meaning_of_10pct.pptx"
prs.save(out)
print("wrote", out)
