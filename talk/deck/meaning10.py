"""Build "Benchmark: Meaning of 10% Error", the slide that replaces "What a 10% Error Means" (Colin, 15 Dec).

    /Users/cophus/miniconda3/bin/python3 meaning10.py      (after fig_meaning10.py and fig_water_floor.py)

1 A model error of 10% of the Poisson noise acts as 10% more noise, so it costs 10% more particles for the same
  resolution at FSC = 0.143. Anchored to a measured average in cells, because an assumed 3 A limit was "unmotivated".
2 Optional: the noise from unknown water positions, which no model can predict, is larger than 10%.
"""
import json

import pass_line as P
from pass_line import C, E, FIG, HERE, TALK, rule, text
from pptx import Presentation
from pptx.oxml.ns import qn

M = json.loads((HERE / "meaning10.json").read_text())
W = json.loads((HERE / "water_floor.json").read_text())
lim = M["limit_A"]
lo, hi = W["water_100_to_400_nm"]
at = W["at_200_nm_pct"]
water = W["water_over_poisson_pct"]
ORANGE = P.RGBColor(0xC9, 0x6A, 0x00)

TH1 = "With a 10% model error, we need 10% more particles to reach the same resolution"
NOTE1 = "\n".join([
    "Take home: " + TH1,
    "- When we compare a model to data, the difference is Poisson (shot) noise plus model error. Both are powers, and they add. An error of 10% of the Poisson noise acts as 10% more noise, so it costs 10% more particles. This is true at any resolution and for any B-factor",
    "- Measured example: 17,890 ribosomes inside M. pneumoniae cells, about 160 nm thick, 3.5 Å, B = 86 Å² (Tegunov 2021). 120 e/Å² in 3° steps, so about 3 e/Å² per tilt, the same as our benchmark",
    f"- Same 17,890 particles with a model error: {lim['0.1']:.2f} Å with 10%, {lim['0.3']:.2f} Å with 30%, {lim['1']:.2f} Å with 100%",
    "- For one tomogram, it is like 9%, 23% or 50% less dose",
    "- Lines: 1 / d² = 1 / d0² + (2 / B) ln(N / N0) (Rosenthal and Henderson 2003). With a model error ε, N becomes N / (1 + ε). The lines are calculated from the measured point and B-factor, we did not simulate this data set",
    "- This takes all the noise in the measured average as Poisson noise. If some of it is water or other molecules, the resolution changes less",
    "- An error that is the same in every copy does not lower the half-set FSC, but the map is wrong by the same amount. It has to be under 10% of the noise left in the average, 10% / N (next slide)",
    "Questions to expect",
    f"- Why not 30%? One approximation at 30% costs 30% more particles, {lim['0.3']:.2f} Å. We make several at once (physics, water, proteins, pixels, slices) and unrelated errors add, so each one needs to be smaller",
    "- Why not 1%? It saves 9% of the particles at most. Classification alone removed 26% of the particles in this data set (24,202 to 17,890)",
    "- Is 10% a choice? Yes. The recommendation does not depend on it: multislice with atomic proteins and water is far below 1% at every thickness",
])
TH2 = f"Unknown water positions add {lo:.0f} to {hi:.0f}% to the Poisson noise from 100 to 400 nm, more than our 10% limit"
NOTE2 = "\n".join([
    "Optional slide. Take home: " + TH2,
    "- Water noise: power of the difference of two simulations, same proteins and new water positions, divided by 2, over the Poisson (shot) noise power of one 3 e/Å² tilt",
    "- No model can predict it, because nobody knows where the water molecules are. An average of N lowers it as 1 / N, the same as Poisson noise",
    f"- At 200 nm: {water['20A'][3]:.0f}% for 20 Å shapes, {water['7A'][3]:.0f}% for 7 Å helices, {water['3A'][3]:.0f}% for 3 Å side chains",
    f"- Below 10% in thin lamellae: {water['20A'][0]:.0f} and {water['7A'][0]:.0f}% at 25 nm for shapes and helices. About 10% at 800 nm, where Poisson noise is larger",
    "- Static water. Real water moves during a tilt (about 1.8 Å rms), which lowers the 3 Å curve the most",
])


def slide_particles(prs):
    s = P.new(prs, "Benchmark: Meaning of 10% Error", NOTE1)
    text(s, 0.35, 1.08, 6.2, 0.34, [[("Measured average: ribosomes in cells", "b")]], size=18, align=C)
    p = s.shapes.add_picture(str(FIG / "meaning10_particles.png"), E(0.30), E(1.46), width=E(6.30))
    p._element.nvPicPr.cNvPr.set("descr", "resolution against number of particles, measured and with 10, 30 and 100% model error")
    xl, wl, x0, w = 7.00, 2.85, 9.82, 1.06
    text(s, xl, 1.08, 6.1, 0.34, [[("10% model error is the same as 10% more noise", "b")]], size=17)
    text(s, xl, 1.50, 6.1, 0.30, ["Model error power adds to the Poisson (shot) noise power"], size=15)
    text(s, xl, 2.10, wl, 0.40, [[("Model error / Poisson noise", "b")]], size=14)
    ys = (2.70, 3.42, 4.14)
    for i, (k, lab, rgb) in enumerate((("0.1", "10%", P.GREEN), ("0.3", "30%", ORANGE), ("1", "100%", P.RED))):
        e, b = float(k), "b" if i == 0 else ""
        x = x0 + i * w
        text(s, x, 2.10, w, 0.40, [[(lab, "b")]], size=20, align=C, color=rgb)
        text(s, x, ys[0], w, 0.52, [[(f"{100 * e:.0f}%", b)]], size=18, align=C)
        text(s, x, ys[1], w, 0.52, [[(f"{lim[k]:.2f} Å", b)]], size=18, align=C)
        text(s, x, ys[2], w, 0.52, [[(f"{100 * e / (1 + e):.0f}%", b)]], size=18, align=C)
    for y, a, b in ((ys[0], "More particles", "for the same resolution"), (ys[1], "Resolution", "17,890 ribosomes, 3.50 Å"),
                    (ys[2], "Less dose", "for one tomogram")):
        text(s, xl, y, wl, 0.52, [a, [(b, "g")]], size=15)
    for y in (2.60, 3.32, 4.04, 4.76):
        rule(s, xl, x0 + 3 * w, y)
    text(s, xl, 4.88, 6.1, 0.56, ["Errors from different approximations add up, so we",
                                  "keep each one to 10% of the Poisson noise"], size=16)
    text(s, xl, 5.60, 6.1, 0.46, [[("Data: Tegunov et al., Nat. Methods 2021, ", "g"), ("B", "mg"), (" = 86 Å²", "g")],
                                  [("Lines: Rosenthal and Henderson, J. Mol. Biol. 2003", "g")]], size=13)
    P.take_home(s, [(TH1, "")])


def slide_water(prs):
    s = P.new(prs, "Benchmark: 10% Error and Water Noise", NOTE2)
    text(s, 0.35, 1.08, 7.0, 0.34, [[("Noise in one tilt at 3 e/Å²", "b")]], size=18, align=C)
    p = s.shapes.add_picture(str(FIG / "meaning10_water.png"), E(0.30), E(1.46), width=E(6.95))
    p._element.nvPicPr.cNvPr.set("descr", "water noise as a percentage of Poisson noise against lamella thickness, with the 10% limit")
    x, w = 7.75, 5.25
    text(s, x, 1.80, w, 0.90, [[("Water noise", "b")], "same proteins, new water positions", "no model can predict it"], size=18)
    text(s, x, 3.10, w, 0.90, [[("Model error limit, 10%", "b")], "lower than Poisson noise everywhere", "lower than water noise for most lamellae"], size=18)
    text(s, x, 4.40, w, 0.90, [[("Average of ", "b"), ("N", "mb"), (" particles", "b")], [("Poisson and water noise both fall as 1 / ", ""), ("N", "m")],
                               [("so the limit becomes 10% / ", ""), ("N", "m")]], size=18)
    P.take_home(s, [(TH2, "")], size=18)


prs = Presentation(TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx")
ids = prs.slides._sldIdLst
old = list(ids)
slide_particles(prs)
slide_water(prs)
for el in old:
    prs.part.drop_rel(el.get(qn("r:id")))
    ids.remove(el)
print("\n".join(P.problems) or "no layout problems")
out = TALK / "20261215_CZI_cryoET_slide9_meaning_of_10pct_v03.pptx"
prs.save(out)
print("wrote", out)
