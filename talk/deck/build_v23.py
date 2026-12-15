"""Decks v23 and v24 from v22: 25 or 33 main slides instead of 36, for a 20 minute talk (Colin, 15 December).

    /Users/cophus/miniconda3/bin/python3 build_v23.py SRC OUT [--v24]

v24 stays close to v22: only proteasome noise, the 100% pass line and the two slides behind 'Sample: Bonding and Charge' move
to the backup; every other slide is as in v22.

Combined: bonding and charge (from the mean inner potential and bonding slides), slice and pixel size (from three
slides), surrogates (water and proteins), recommendations (text only). Slides left out of the main talk are in
the backup section, all linked from one index. Charts from fig_v23.py.
"""
import copy
import sys
import uuid
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
prs = Presentation(sys.argv[1])
V24 = "--v24" in sys.argv
S = {i: s for i, s in enumerate(prs.slides, 1)}
assert len(S) == 53
INK, GREY = RGBColor(0, 0, 0), RGBColor(0x55, 0x55, 0x55)


def ttl(i):
    return S[i].shapes.title.text_frame.text


assert ttl(13) == "Sample: Bonding and Charged Residues" and ttl(35) == "Recommendations for the Roadmap" and ttl(37) == "Backup Slides"


def set_title(i, new):
    r = S[i].shapes.title.text_frame.paragraphs[0].runs
    r[0].text = new
    for x in r[1:]:
        x._r.getparent().remove(x._r)


def shape(i, name):
    m = [s for s in S[i].shapes if s.name == name]
    assert len(m) == 1, (i, name, len(m))
    return m[0]


def one_line(sh, new, p=0):
    """Text of paragraph p in the style of its first run; *N* in the italic math font."""
    par = sh.text_frame.paragraphs[p]
    base = copy.deepcopy(par.runs[0]._r)
    for r in list(par.runs):
        r._r.getparent().remove(r._r)
    end = par._p.find(qn("a:endParaRPr"))
    for k, part in enumerate(new.split("*")):
        if part:
            r = copy.deepcopy(base)
            r.find(qn("a:t")).text = part
            if k % 2:
                r.rPr.set("i", "1")
                r.rPr.find(qn("a:latin")).set("typeface", "Cambria Math")
            (end.addprevious if end is not None else par._p.append)(r)


def note_paragraph(i, start, new=None, old=None):
    m = [p for p in S[i].notes_slide.notes_text_frame.paragraphs if p.text.startswith(start)]
    assert len(m) == 1, (i, start, len(m))
    txt = m[0].text.replace(old, new) if old else new
    m[0].runs[0].text = txt
    for r in m[0].runs[1:]:
        r._r.getparent().remove(r._r)


def add_note(i, text):
    S[i].notes_slide.notes_text_frame.add_paragraph().text = text


def text(s, x, y, w, h, lines, size=15, color=INK, bold=False, name=None, align="l", spacing=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    for k, t in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p._p.get_or_add_pPr().set("algn", align)
        if spacing:
            p.line_spacing = spacing
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, "Arial", color
    if name:
        tb.name = name
    return tb


def new_slide(title, take, notes):
    """Empty slide with the deck's title and bottom line."""
    s = prs.slides.add_slide(S[13].slide_layout)
    for ph in list(s.placeholders):
        if ph.placeholder_format.type is not None and ph != s.shapes.title:
            ph._element.getparent().remove(ph._element)
    s.shapes.title.text_frame.text = title
    if take:
        el = copy.deepcopy(shape(13, "TextBox 58")._element)
        s.shapes._spTree.append(el)
        sh = s.shapes[-1]
        sh.name = "Take home"
        el.nvSpPr.cNvPr.set("id", "50")
        sh.text_frame.paragraphs[0].runs[0].text = take
    s.notes_slide.notes_text_frame.text = "\n".join((["Take home: " + take] if take else []) + notes)
    return s


def picture(s, src, x, y, w, h, name, alt):
    p = s.shapes.add_picture(src, Inches(x), Inches(y), Inches(w), Inches(h))
    p.name = name
    p._element.nvPicPr.cNvPr.set("descr", alt)
    return p


def blob(i, name):
    import io
    return io.BytesIO(shape(i, name).image.blob)


def notes_of(i, *starts):
    out = []
    for st in starts:
        m = [p.text for p in S[i].notes_slide.notes_text_frame.paragraphs if p.text.startswith(st)]
        assert len(m) == 1, (i, st, len(m))
        out.append(m[0])
    return out


# noise: the slide that now introduces the three bands ------------------------------------------------
if not V24:
    one_line(shape(7, "Definitions"), "We score each model in three bands: 20 Å shapes, 7 Å helices and sheets, and 3 Å side chains", 1)
    add_note(7, "- Why these bands: Pintilie and Chiu 2021; Casañal et al. 2019 ('Benchmark: Error in Each Resolution Band' in the backup)")
    add_note(7, "- Shot noise of one tilt grows as exp(t/L), with thickness t and L = 280 nm for the zero-loss image (10 mrad aperture, 15 eV slit)")

# bonding and charge ---------------------------------------------------------------------------------
T_BOND = "Bonding and charged residues are small effects, but they matter for averages"
A = new_slide("Sample: Bonding and Charge", T_BOND,
              ["- Full slides in the backup: 'Sample: Mean Inner Potential of Ice' and 'Sample: Bonding and Charged Residues'"]
              + notes_of(13, "- How we use the bonding", "- Citation:", "- Error if left out", "- An average of", "- Screening:", "- Time:"))
text(A, 0.35, 1.02, 6.2, 0.35, ["Bonding lowers the mean inner potential by 8%"], 18, bold=True, name="Left head", align="ctr")
text(A, 6.85, 1.02, 6.2, 0.35, ["Error if bonding or charge is left out"], 18, bold=True, name="Right head", align="ctr")
text(A, 0.35, 1.38, 6.2, 0.3, ["vitreous ice, 0.94 g/cm³"], 14, GREY, name="Left sub", align="ctr")
text(A, 6.85, 1.38, 6.2, 0.3, ["200 nm lamella, % of the shot noise of one tilt"], 14, GREY, name="Right sub", align="ctr")
picture(A, str(TALK / "synthesis/v23_mip.png"), 0.4, 1.75, 6.1, 3.35, "Mean inner potential",
        "Mean inner potential of vitreous ice: isolated atoms 4.59 V, liquid water scaled to ice density 4.22 V, measured ice 3.5 V")
picture(A, str(TALK / "synthesis/v23_bonding_charge.png"), 6.95, 1.75, 6.1, 3.35, "Error if left out",
        "Error if bonding or charged residues are left out, in three resolution bands, 200 nm lamella")
text(A, 0.35, 5.2, 6.2, 0.6, ["We scale f(q) at low q to match liquid water", "No added GPU time; same ratio assumed for protein"], 15, name="Left text", align="ctr")
text(A, 6.85, 5.2, 6.2, 0.6, ["Water and ions screen the charges", "4% more GPU time (estimate)"], 15, name="Right text", align="ctr")

# slice and pixel size: the results of the two pixel slides in words ------------------------------------
if not V24:
    for sh in list(S[20].shapes):
        if sh.name.startswith("table "):
            sh._element.getparent().remove(sh._element)
    text(S[20], 0.3, 4.6, 3.95, 1.4, ["0.35 Å pixels are as accurate as 0.25 Å", "when we keep 95% of the Nyquist band.",
                                      "1 Å pixels are good enough for 20 and", "7 Å if we add back absorbed electrons."], 14, name="Pixel text")
    T_SLICE = "80 Å slices are 3× faster and 0.35 Å pixels are 2× faster, with errors below the 10% limit"
    one_line(shape(20, "Take-home"), T_SLICE)
    note_paragraph(20, "Take home:", "Take home: " + T_SLICE)
    add_note(20, "• Pixels, from the backup slides 'Physics: Pixel Size and Band Limit' and 'Physics: Coarse Pixels, Absorbed Electrons': 0.35 Å at "
                 "k = 0.95 and 0.25 Å at k = 2/3 have the same band limit, 27 mrad, and agree within 0.01% of the shot noise of one tilt; 15.5 against "
                 "30.5 s. 1 Å pixels with the add-back: error up to 7.6% of the shot noise of one tilt, 5.6× faster over 25 to 800 nm, one L40S")
    add_note(20, "• Faster than 2.5 Å slices and 0.25 Å pixels, each tested alone, not combined")

    # protein: one line of introduction is enough ---------------------------------------------------------
    top = [s for s in S[16].shapes if s.has_text_frame and s.text_frame.text.startswith("Error of each protein model")]
    assert len(top) == 1 and len(top[0].text_frame.paragraphs) == 2, [s.name for s in top]
    cut = top[0].text_frame.paragraphs[1]
    add_note(16, "- " + cut.text)
    cut._p.getparent().remove(cut._p)

    # surrogates -----------------------------------------------------------------------------------------
    T_SUR = "Both are good enough for one tomogram, and stamps also for 3 Å averages of 100 particles"
    B = new_slide("Surrogates: Water and Proteins", T_SUR,
                  ["- Full slides in the backup: 'Surrogates: Bulk Water as a Random Field' and 'Surrogates: Precomputed Protein Stamps'"]
                  + notes_of(30, "• Surrogate slice", "• Test:", "• Times") + notes_of(31, "- Stamp:", "- 200 random", "- Worst direction", "- Make on", "- Place:"))
    text(B, 0.35, 1.02, 6.2, 0.35, ["Bulk water as a random field"], 18, bold=True, name="Left head", align="ctr")
    text(B, 6.85, 1.02, 6.2, 0.35, ["Precomputed protein stamps"], 18, bold=True, name="Right head", align="ctr")
    text(B, 0.35, 1.38, 6.2, 0.3, ["random noise with the power spectrum of atomic water"], 14, GREY, name="Left sub", align="ctr")
    text(B, 6.85, 1.38, 6.2, 0.3, ["all-atom potential projected into 1 or 2 slices per protein"], 14, GREY, name="Right sub", align="ctr")
    picture(B, blob(30, "Picture 29"), 0.6, 1.78, 5.47, 3.65, "Water surrogate error", "Error of continuum water, surrogate water and a second draw of atomic water")
    picture(B, blob(31, "Picture 35"), 7.4, 1.78, 5.34, 3.65, "Stamp error", "Error at 3 Å against the number of stamps per molecule, proteasome and ribosome")
    text(B, 0.35, 5.55, 6.2, 0.3, ["Saves 2 min on 32 CPU threads for a 200 nm image"], 15, name="Left text", align="ctr")
    text(B, 6.85, 5.55, 6.2, 0.3, ["Placing a stamp is 2× faster than placing its atoms"], 15, name="Right text", align="ctr")

# recommendations ------------------------------------------------------------------------------------
if not V24:
    set_title(35, "Recommendations: Supporting Data")
    C = new_slide("Recommendations for the Roadmap", None,
                  ["- The charts and costs behind these points are in the backup: 'Recommendations: Supporting Data'",
                   "- Measurements, what exists: mean inner potential 4.48 ± 0.19 V for liquid water (Yesibolati et al., PRL 2020), 3.5 ± 1.2 V for vitreous "
                   "ice (Harscher and Lichte 1998), none found for protein; zero-loss intensity against thickness for one aperture, 100 µm or about 14 mrad "
                   "(Rice et al. 2018), with inelastic mean free paths of 395 and 435 nm at 15 and 20 eV slits; lamella tilt during one exposure not measured; "
                   "no tilt series of a known particle at measured thickness found",
                   "- Cost of the recommended model: 41 tilts, 800 nm field, 200 nm lamella: 13.9 h on one L40S with 1 Å pixels (20 and 7 Å); 0.25 Å pixels "
                   "for 3 Å side chains need 416 GB, more than the 46 GB of one L40S"])
    ROWS = [("Forward model", ["Use absorptive multislice with atomic water and proteins",
                               "Keep model errors below 10% of the noise left after averaging"]),
            ("Golden tests", ["Every simulator should pass the same set of tests"]),
            ("Measurements", ["Mean inner potential of vitreous ice and of proteins, at known thickness",
                              "Zero-loss intensity against thickness, for each aperture and energy slit",
                              "Lamella motion during one tilt",
                              "Tilt series of a known protein, with measured thickness and dose"])]
    head, lines = shape(33, "Benchmark")._element, shape(33, "Benchmark lines")._element
    y, sid = 1.35, 20
    for name, items in ROWS:
        for tmpl, nm, x, w, dy, n in ((head, name, 0.35, 2.75, 0, 1), (lines, name + " lines", 3.3, 9.7, -0.06, len(items))):
            el = copy.deepcopy(tmpl)
            C.shapes._spTree.append(el)
            sid += 1
            el.nvSpPr.cNvPr.set("id", str(sid))
            sh = C.shapes[-1]
            sh.name = nm
            sh.left, sh.top, sh.width, sh.height = Inches(x), Inches(y + dy), Inches(w), Inches(0.42 * n + 0.1)
            ps = sh.text_frame.paragraphs
            for p in ps[1:]:
                p._p.getparent().remove(p._p)
            p0 = sh.text_frame.paragraphs[0]
            for r in p0.runs[1:]:
                r._r.getparent().remove(r._r)
            src = copy.deepcopy(p0._p)
            p0.runs[0].text = name if tmpl is head else items[0]
            last = p0._p
            for t in items[1:] if tmpl is lines else []:
                q = copy.deepcopy(src)
                last.addnext(q)
                q.find(qn("a:r")).find(qn("a:t")).text = t
                last = q
        y += 0.42 * len(items) + 0.48

# order, sections and the backup index ---------------------------------------------------------------
MAIN = [("Opening", [1, 2]), ("Benchmark", [3, 4, 7, 8, 9]), ("Sample", [11, "A", 15, 16]), ("Physics", [17, 18, 19, 20]),
        ("Tradeoffs", [23]), ("Beam effects", [26, 28]), ("Tilt series", [29]), ("Surrogates", ["B"]), ("Golden tests", [32]),
        ("Take home messages", [33, 34, "C", 36])]
BACK = [5, 6, 10, 38, 39, 12, 13, 14, 47, 50, 53, 21, 22, 40, 41, 42, 43, 24, 25, 27, 44, 45, 46, 51, 52, 48, 49, 30, 31, 35]
if V24:
    MAIN = [(n, {"Benchmark": [3, 4, 5, 7, 8, 9, 10], "Sample": [11, "A", 14, 15, 16], "Physics": [17, 18, 19, 20, 21, 22],
                 "Tradeoffs": [23, 24], "Beam effects": [26, 27, 28], "Surrogates": [30, 31],
                 "Take home messages": [33, 34, 35, 36]}.get(n, g)) for n, g in MAIN]
    BACKIN = {k for _, g in MAIN for k in g}
    BACK = [k for k in BACK if k not in BACKIN]
ROWS_PER_COL = (len(BACK) + 1) // 2
used = [k for _, g in MAIN for k in g] + [37] + BACK
assert len(used) == len(set(used)) == len(prs.slides) and set(range(1, 54)) <= set(used)
lst = prs.slides._sldIdLst
ids = list(lst)
by = {i: ids[i - 1] for i in range(1, 54)}
by.update(dict(zip("ABC", ids[53:])))
for e in ids:
    lst.remove(e)
for k in used:
    lst.append(by[k])

index = S[37]
tmpl = copy.deepcopy(shape(37, "Backup link 1")._element)
for sh in list(index.shapes):
    if sh.name.startswith("Backup link"):
        sh._element.getparent().remove(sh._element)
for r in [r for r in index.part.rels.values() if r.reltype == RT.SLIDE]:
    index.part.drop_rel(r.rId) if r.rId in index.part.rels else None
for k, i in enumerate(BACK):
    el = copy.deepcopy(tmpl)
    index.shapes._spTree.append(el)
    el.nvSpPr.cNvPr.set("id", str(100 + k))
    el.nvSpPr.cNvPr.set("name", f"Backup link {k + 1}")
    el.nvSpPr.cNvPr.find(qn("a:hlinkClick")).set(qn("r:id"), index.part.relate_to(S[i].part, RT.SLIDE))
    sh = index.shapes[-1]
    sh.left, sh.top, sh.height = Inches(0.45 + 6.35 * (k // ROWS_PER_COL)), Inches(1.1 + 0.36 * (k % ROWS_PER_COL)), Inches(0.36)
    r = sh.text_frame.paragraphs[0].runs
    r[0].text, r[1].text = f"B{k + 1:02d}   ", ttl(i)
    for x in r:
        x.font.size = Pt(15)
    # title of every backup slide links back to the index
    c = S[i].shapes.title._element.nvSpPr.cNvPr
    h = c.find(qn("a:hlinkClick"))
    if h is None:
        h = etree.SubElement(c, qn("a:hlinkClick"))
        c.remove(h)
        c.insert(0, h)
        h.set("action", "ppaction://hlinksldjump")
        h.set(qn("r:id"), S[i].part.relate_to(index.part, RT.SLIDE))

P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
sl = prs.part._element.find(f".//{{{P14}}}sectionLst")
for c in list(sl):
    sl.remove(c)
for name, group in MAIN + [("Backup", [37] + BACK)]:
    sec = etree.SubElement(sl, f"{{{P14}}}section", name=name, id="{" + str(uuid.uuid4()).upper() + "}")
    g = etree.SubElement(sec, f"{{{P14}}}sldIdLst")
    for k in group:
        etree.SubElement(g, f"{{{P14}}}sldId", id=by[k].get("id"))

prs.save(sys.argv[2])
print("saved", len(prs.slides), "slides,", sum(len(g) for _, g in MAIN), "main")
