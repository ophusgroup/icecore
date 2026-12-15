"""Build "Benchmark: Meaning of 10% Error" as one picture (Colin, 15 Dec: "make it much EASIER to understand, rethink it").

    /Users/cophus/miniconda3/bin/python3 meaning10_bars.py

Poisson noise as a bar, model error stacked on top, and the particles needed for the same resolution: (1 + e) times.
All bars and labels are PowerPoint shapes, drawn to scale. Replaces the chart and table of meaning10.py, whose numbers
(measured ribosome average, Tegunov 2021) stay in the notes.
"""
import json

import pass_line as P
from pass_line import C, E, HERE, TALK, text
from pptx import Presentation
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Pt

M = json.loads((HERE / "meaning10.json").read_text())["limit_A"]
GREY, WHITE = P.RGBColor(0x8A, 0x8F, 0x98), P.RGBColor(255, 255, 255)
ORANGE, TINT = P.RGBColor(0xC9, 0x6A, 0x00), P.RGBColor(0xE4, 0xF2, 0xEE)
TH = "With a 10% model error, we need 10% more particles to reach the same resolution"
NOTE = "\n".join([
    "Take home: " + TH,
    "- The data has Poisson (shot) noise. An error in the model adds to it, because both are powers (variances)",
    "- So a 10% error is the same as 10% more noise, and averaging 10% more particles gets the resolution back",
    "- 1,000 particles is only an example, the ratio is the same for any number and any resolution",
    f"- Real example: 17,890 ribosomes in cells, 3.5 Å (Tegunov 2021, B = 86 Å²). The same particles give {M['0.1']:.2f} Å with a 10% error, {M['0.3']:.2f} Å with 30%, {M['1']:.2f} Å with 100%",
    "- For one tomogram, a 10% error is like 9% less dose",
    "Questions to expect",
    "- Doesn't SNR go as √N? Yes, SNR in amplitude goes as √N, which is the same as noise power falling as 1 / N. The 10% is a power. In amplitude it is √1.1, or 5% more noise, and √N makes that up with 10% more particles",
    "- How does resolution scale with N? It depends on how the signal falls at high resolution (B-factor: 1 / d² grows as ln N; no B-factor: a power law). The 10% more particles does not depend on this, because the model error acts as N / 1.1 particles in any of these laws",
    "- Why not 30%? We make several approximations at once (physics, water, proteins, pixels, slices) and unrelated errors add, so each one has to be small",
    "- Why not 1%? It saves 9% of the particles at most. Classification alone removed 26% in the ribosome data set",
    "- Is 10% a choice? Yes. The recommendation does not depend on it: multislice with atomic proteins and water is far below 1% at every thickness",
    "- An error that is the same in every copy does not average out, so it has to be under 10% of the noise left in the average, 10% / N (next slide)",
])


def box(s, x, y, w, h, rgb):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(x), E(y), E(w), E(h))
    b.fill.solid()
    b.fill.fore_color.rgb = rgb
    b.line.fill.background()
    b.shadow.inherit = False
    return b


def slide(prs):
    s = P.new(prs, "Benchmark: Meaning of 10% Error", NOTE)
    text(s, 0.40, 1.08, 12.5, 0.42, ["Model error power adds to the Poisson (shot) noise power in the data"], size=22)
    text(s, 0.40, 1.52, 9.6, 0.34, [[("Averaging ", "g"), ("N", "mg"), (" particles lowers the noise power (variance) as 1 / ", "g"), ("N", "mg"),
                                     (", so SNR grows as √", "g"), ("N", "mg")]], size=16)
    y0, unit, w = 4.98, 1.42, 1.60                             # baseline, height of 100% noise, bar width
    xs = (3.75, 6.15, 8.55, 10.95)
    box(s, xs[1] - 0.22, 2.28, w + 0.44, 3.80, TINT)
    for x, e, rgb, n in zip(xs, (0.0, 0.1, 0.3, 1.0), (P.BLACK, P.GREEN, ORANGE, P.RED), ("1,000", "1,100", "1,300", "2,000")):
        box(s, x, y0 - unit, w, unit, GREY)
        if e:
            box(s, x, y0 - unit * (1 + e), w, unit * e, rgb)
        top = y0 - unit * (1 + e)
        text(s, x - 0.3, top - 0.46, w + 0.6, 0.40, [[(f"{100 * e:.0f}% error" if e else "no error", "b")]], size=22, align=C, color=rgb)
        text(s, x - 0.3, y0 + 0.14, w + 0.6, 0.50, [[(n, "b")]], size=28, align=C, color=rgb)
    text(s, xs[1] - 0.22, y0 + 0.68, w + 0.44, 0.34, [[("our limit", "b")]], size=18, align=C, color=P.GREEN)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(xs[0]), E(y0 - unit), E(xs[-1] + w), E(y0 - unit))
    ln.line.color.rgb, ln.line.width, ln.line.dash_style = P.BLACK, Pt(1.5), MSO_LINE.DASH
    text(s, 0.40, y0 - unit - 0.62, 3.1, 0.40, [[("Model error", "b")]], size=20)
    text(s, 0.40, y0 - unit / 2 - 0.20, 3.1, 0.40, [[("Poisson noise", "b")]], size=20, color=GREY)
    text(s, 0.40, y0 + 0.06, 3.2, 0.66, [[("Particles needed", "b")], "for the same resolution"], size=18)
    P.take_home(s, [(TH, "")])


prs = Presentation(TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx")
ids = prs.slides._sldIdLst
old = list(ids)
slide(prs)
for el in old:
    prs.part.drop_rel(el.get(qn("r:id")))
    ids.remove(el)
print("\n".join(P.problems) or "no layout problems")
out = TALK / "20261215_CZI_cryoET_slide9_meaning_of_10pct_v05.pptx"
prs.save(out)
print("wrote", out)
