"""Build the two pass line slides of v19 (Colin's v18 notes: "still torn about the 10%", and "a new slide explaining
VERY clearly the 0.1 vs 0.1 / N, for tomograms of macro structure or subtomogram averaging of individual proteins").

    /Users/cophus/miniconda3/bin/python3 pass_line.py      (after fig_pass_line.py)

1 "Benchmark: What a 10% Error Means"   2 "Benchmark: One Tomogram or an Average"
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_pass_line_v01.pptx. The build stops if a line would wrap or a
shape ends below 6.12 in (CONVENTIONS.md).
"""
import json
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
FIG = TALK / "pass_line"
NUM = json.loads((HERE / "pass_line.json").read_text())
BLACK, INK2 = RGBColor(0, 0, 0), RGBColor(0x55, 0x55, 0x55)
GREEN, RED, CARD = RGBColor(0x00, 0x7A, 0x5E), RGBColor(0xB0, 0x1E, 0x1E), RGBColor(0xF3, 0xF4, 0xF6)
LINE = RGBColor(0xC8, 0xC8, 0xC8)
L, C, R = PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT
E = lambda v: Emu(int(round(v * 914400)))                                                  # noqa: E731
problems = []


def width_in(runs, size):
    w = 0
    for t, st in runs:
        f = ImageFont.truetype(f"/System/Library/Fonts/Supplemental/Arial{' Bold' if 'b' in st else ''}.ttf", 200)
        w += f.getlength(t) / 200 * size / 72 * (0.67 if "p" in st else 1)
    return w


def text(s, x, y, w, h, lines, size=16, align=L, color=BLACK, anchor=MSO_ANCHOR.MIDDLE, slack=0.95):
    """lines: list of str or run lists [(text, style)]; styles: b bold, m math italic, p superscript, g grey,
    G green, R red."""
    tb = s.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, runs in enumerate(lines):
        runs = [(runs, "")] if isinstance(runs, str) else runs
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, st in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = "Cambria Math" if "m" in st else "Arial"
            f.size, f.bold, f.italic = Pt(size), "b" in st, "m" in st
            f.color.rgb = GREEN if "G" in st else RED if "R" in st else INK2 if "g" in st else color
            if "p" in st:
                r._r.get_or_add_rPr().set("baseline", "30000")
        if width_in(runs, size) > slack * w:
            problems.append(f"wraps: {''.join(t for t, _ in runs)!r} {width_in(runs, size):.2f} of {w:.2f} in")
    if y + h > 6.12 and y < 6.2:
        problems.append(f"below 6.12 in: {lines[0]!r}")
    return tb


def rule(s, x0, x1, y, w=1.0):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x0), E(y), E(x1), E(y))
    ln.line.color.rgb, ln.line.width = LINE, Pt(w)


def card(s, x, y, w, h):
    c = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, E(x), E(y), E(w), E(h))
    c.fill.solid()
    c.fill.fore_color.rgb = CARD
    c.line.fill.background()
    c.shadow.inherit = False


def pic(s, name, x, y, w, alt):
    p = s.shapes.add_picture(str(FIG / name), E(x), E(y), width=E(w))
    p._element.nvPicPr.cNvPr.set("descr", alt)
    p.line.color.rgb, p.line.width = LINE, Pt(0.75)


def take_home(s, runs, size=20):
    tb = text(s, 0.35, 6.24, 12.6, 0.56, [runs], size=size)
    tb.text_frame.margin_left = E(0.05)
    p = tb.text_frame.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(E(0.25)))
    pPr.set("indent", str(-E(0.25)))
    for tag, attrs in (("a:buFont", {"typeface": "Wingdings"}), ("a:buChar", {"char": "\u00a7"})):
        pPr.append(pPr.makeelement(qn(tag), attrs))


def new(prs, title, note):
    lay = next(x for x in prs.slide_layouts if x.name == "Title and Content")
    s = prs.slides.add_slide(lay)
    for sh in list(s.shapes):
        if not (sh.is_placeholder and sh.placeholder_format.type == 1):
            sh._element.getparent().remove(sh._element)
    s.shapes.title.text_frame.text = title
    s.notes_slide.notes_text_frame.text = note
    return s


def slide_ten_percent(prs):
    e = NUM["eps"]
    s = new(prs, "Benchmark: What a 10% Error Means", "\n".join([
        "- Error: power of model image minus reference image, in one resolution band, over the shot noise power of one 3 e/Å² tilt",
        "- Images: benchmark cell, 200 nm lamella, absorptive multislice, 50 nm crop, low-pass 10 Å for display; the error is added as white noise, a stand-in for a model error",
        "- Less dose: noise power × (1 + ε) is the same as dose / (1 + ε): 9, 23, 50% less. Thicker lamella: shot noise grows as exp(t / L), L = 280 nm, so ε is L ln(1 + ε) more thickness: 27, 73, 194 nm",
        "- Why 10%: small enough that one tilt looks the same; 30% and 100% are shown in the tradeoff slides for anyone who wants a looser line. It is a proposal, open for the panel",
        "- In an average, a 10% loss of signal to noise moves a 3 Å map to 3.03 Å, 100% to 3.21 Å (B = 100 Å², Rosenthal & Henderson 2003)",
        "- L: decay length of the zero-loss image, 10 mrad aperture, 15 eV slit, fit to the benchmark cell; Rice 2018: 322 nm measured at 14 mrad, 20 eV",
    ]))
    s.shapes.add_picture(str(FIG / "shot_noise.png"), E(0.30), E(1.15), height=E(4.45))
    text(s, 0.35, 5.64, 4.2, 0.28, [[("L", "mg"), (": decay length of the zero-loss image", "g")]], size=13, align=C)
    x0, w, gap = 6.12, 1.62, 0.09
    text(s, 4.85, 1.10, 8.15, 0.34, [[("One 200 nm tilt at 3 e/Å²: shot noise, plus a model error", "b")]], size=18, align=C)
    text(s, 4.62, 1.62, 1.42, 0.50, ["Model error /", "shot noise"], size=14, align=R)
    for i, (k, lab) in enumerate((("0", "no error"), ("0.1", "10%"), ("0.3", "30%"), ("1", "100%"))):
        x = x0 + i * (w + gap)
        text(s, x, 1.70, w, 0.40, [[(lab, "b")]], size=20, align=C)
        pic(s, f"tiles_eps_{round(100 * float(k))}.png", x, 2.18, w, f"cell image with a model error of {lab}")
        dose, nm = e[k]["less_dose_pct"], e[k]["thicker_nm"]
        text(s, x, 4.02, w, 0.36, [[("–" if i == 0 else f"{dose:.0f}% less", "b" if i == 1 else "")]], size=18, align=C)
        text(s, x, 4.60, w, 0.36, [[("–" if i == 0 else f"+{nm:.0f} nm", "b" if i == 1 else "")]], size=18, align=C)
    text(s, 4.72, 3.92, 1.32, 0.50, ["Same as a", "lower dose"], size=14, align=R)
    text(s, 4.62, 4.53, 1.42, 0.50, ["Same as a", "thicker lamella"], size=14, align=R)
    rule(s, 4.85, 12.97, 4.46)
    text(s, 4.85, 5.24, 8.15, 0.64, [[("We propose 10%. The tradeoff slides also show 30% and 100%.", "")],
                                    [("Error and noise are powers (variances), in each resolution band", "g")]],
         size=15, align=C)
    take_home(s, [("An error of 10% of the shot noise of one tilt is like 9% less dose, or a 27 nm thicker lamella", "")])


def slide_average(prs):
    b = NUM["beads_error_over_shot"]
    pct = 100 * b["7A"]
    s = new(prs, "Benchmark: One Tomogram or an Average", "\n".join([
        "- One tomogram, cell structure: membranes, filaments, where the ribosomes are. Every feature is there once, so the shot noise stays and hides a small model error. Limit: 10% of the shot noise of one tilt",
        "- Subtomogram averaging, structure of one protein: N copies averaged, noise power falls as 1 / N, but the model makes the same error in every copy, so it stays. Limit: 10% / N",
        "- Both are one rule: model error under a tenth of the noise that is left",
        f"- Example: 20S proteasome, 100 nm of ice, one bead per residue instead of all atoms. Error / shot noise of one tilt: {100 * b['20A']:.1f}% for 20 Å shapes, {pct:.1f}% for 7 Å helices, {100 * b['3A']:.1f}% for 3 Å side chains. Under 10% / N up to N = {int(0.1 / b['7A'])}",
        "- This is one proteasome alone. In the crowded cell the errors of all the proteins along the beam add up, so coarse-grained proteins fail the 10% line for 7 Å helices there (tradeoff slides)",
        "- Lower row: each image on its own gray scale, or the N = 10,000 one would be too faint to see",
        "- Images: 3 µm underfocus, CTF phases flipped so protein is white, low-pass 6 Å; only shot noise added. Solvent noise also differs in every copy and averages out",
        "- If asked how N counts tilts: two tilts see the same detail only when d / (D Δθ) > 1 (D object size, d resolution, Δθ tilt step). 20 Å detail of a 100 Å object at 3° steps: about 4 tilts, so the strict limit is 10% / 4. For averages, N copies at 41 tilts give about 41 N d / (2D) views of each detail, close to N",
    ]))
    lab_w = 2.55
    cols = (3.10, 6.95, 10.20)
    tw = 1.42
    cw = (3.05, 2.85, 2.85)
    card(s, cols[0] - 0.05, 1.02, cw[0] + 0.10, 5.06)
    card(s, cols[1] - 0.35, 1.02, 6.45, 5.06)
    text(s, cols[0], 1.07, cw[0], 0.34, [[("One tomogram", "b")]], size=18, align=C)
    text(s, cols[0], 1.40, cw[0], 0.28, [[("cell structure, seen once", "g")]], size=14, align=C)
    text(s, cols[1] - 0.30, 1.07, 6.35, 0.34, [[("Subtomogram averaging", "b")]], size=18, align=C)
    text(s, cols[1] - 0.30, 1.40, 6.35, 0.28, [[("structure of one protein, from ", "g"), ("N", "mg"), (" copies", "g")]],
         size=14, align=C)
    y_n, y1, y2 = 1.68, 2.00, 3.48
    rows = (5.14, 5.45, 5.76)
    for x, w, N, left, allow, ok in ((cols[0], cw[0], 1, "100%", "10%", True),
                                     (cols[1], cw[1], 100, "1%", "0.1%", False),
                                     (cols[2], cw[2], 10000, "0.01%", "0.001%", False)):
        text(s, x, y_n, w, 0.32, [[("N", "m"), (f" = {N:,}", "")]], size=16, align=C)
        xt = x + (w - tw) / 2
        pic(s, f"tiles_avg_{N}.png", xt, y1, tw, f"proteasome image, N = {N}")
        pic(s, f"tiles_res_{N}.png", xt, y2, tw, f"image minus approximate model, N = {N}")
        text(s, x, rows[0], w, 0.30, [left], size=16, align=C)
        text(s, x, rows[1], w, 0.30, [[(allow, "b")]], size=18, align=C)
        text(s, x, rows[2], w, 0.30, [[(f"{pct:.0f}%", ""), ("  passes" if ok else "  fails", "bG" if ok else "bR")]],
             size=16, align=C)
    for y, h, t in ((y1, tw, [[("20S proteasome", "b")], [("alone in 100 nm of ice", "g")], [("with shot noise", "g")]]),
                    (y2, tw, [[("Minus the model", "b")], [("one bead per residue", "g")], [("instead of all atoms", "g")]])):
        text(s, 0.35, y, lab_w, h, t, size=15)
    text(s, 0.35, 4.84, 2.65, 0.28, [[("% of the shot noise of one tilt:", "g")]], size=13, slack=0.99)
    text(s, 0.35, rows[0], lab_w, 0.30, ["Noise left"], size=15)
    text(s, 0.35, rows[1], lab_w, 0.30, [[("Error allowed: a tenth", "b")]], size=15)
    text(s, 0.35, rows[2], lab_w, 0.30, ["Model error, 7 Å helices"], size=15)
    take_home(s, [("Model error under a tenth of the noise left: 10% for one tomogram, 10% / ", ""), ("N", "m"),
                  (" for an average of ", ""), ("N", "m")])


def main():
    prs = Presentation(TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx")
    ids = prs.slides._sldIdLst
    old = list(ids)
    slide_ten_percent(prs)
    slide_average(prs)
    for el in old:
        prs.part.drop_rel(el.get(qn("r:id")))
        ids.remove(el)
    if problems:
        print("\n".join(problems))
    out = TALK / "20261215_CZI_cryoET_pass_line_v01.pptx"
    prs.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
