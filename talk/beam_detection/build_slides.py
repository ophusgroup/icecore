"""Build the beam and detection slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 10, 23, 24, 25 and 29 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds the
figures from fig_*.py, equations and sketches as native shapes and text, short bullets and speaker notes. Never
edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_beam_detection_vNN.pptx
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "beam_detection"
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore")) / "talk" / "beam_detection"
TILT = Path(__file__).resolve().parent.parent / "tilt_geometry" / "numbers.json"   # slide-tilt slice ratio
HPC = Path(__file__).resolve().parents[2] / "forward" / "hpc_times.json"            # forward HPC table (L40S)
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_beam_detection_{VERSION}.pptx"
KEEP = [10, 23, 24, 25, 29]

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)

FIG_Y, FIG_H = 1.1, 4.2
TEXT_Y = 5.42             # three one-line bullets end above the footer


# ---------------------------------------------------------------- helpers (as in talk/sample_potential)
def emu(v):
    return Emu(int(round(v * 914400)))


def set_alpha(shape, alpha):
    clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
    etree.SubElement(clr, qn("a:alpha")).set("val", str(int(alpha * 100000)))


def fill(shape, rgb, alpha=None, line=None, line_w=1.0, dash=False):
    if rgb is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb
        if alpha is not None:
            set_alpha(shape, alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
        if dash:
            shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def rect(slide, x0, y0, x1, y1, rgb, alpha=None, line=None, shape=MSO_SHAPE.RECTANGLE, **kw):
    s = slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
    return fill(s, rgb, alpha, line, **kw)


def line(slide, x0, y0, x1, y1, rgb, w=1.0, dash=False, head=None, tail=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    c.line.color.rgb = rgb
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    ln = c.line._get_or_add_ln()
    for tag, kind in (("a:headEnd", head), ("a:tailEnd", tail)):
        if kind:
            e = etree.SubElement(ln, qn(tag))
            e.set("type", kind)
            e.set("w", "med")
            e.set("len", "med")
    return c


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def add_runs(p, runs, size, color=BLACK):
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, u superscript,
    m Cambria Math (equations)."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    for text, st in runs:
        r = p.add_run()
        r.text = text
        f = r.font
        f.name = "Cambria Math" if "m" in st else "Arial"
        f.size = Pt(size)
        f.color.rgb = color
        f.italic = "i" in st
        f.bold = "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")
        if "u" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def mx(s, math=True):
    """Runs from a small markup: *x* italic, _det or _{sub} subscript, ^2 or ^{sup} superscript; an unbraced script
    takes the whole token of letters and digits after the mark (I_det, P_noise, P_shot; PowerPoint for Mac check).
    With math=True every run is Cambria Math (an equation); otherwise only italic symbols and sub- and superscripts
    are (a definition). Plain Unicode only, never math italic codepoints."""
    out, buf, ital, i = [], "", False, 0

    def flush():
        nonlocal buf
        if buf:
            out.append((buf, ("i" if ital else "") + ("m" if (math or ital) else "")))
            buf = ""
    while i < len(s):
        c = s[i]
        if c == "*":
            flush()
            ital = not ital
            i += 1
        elif c in "_^":
            flush()
            if s[i + 1] == "{":
                j = s.index("}", i)
                txt, i = s[i + 2:j], j + 1
            else:
                j = i + 1
                while j < len(s) and s[j].isalnum():
                    j += 1
                txt, i = s[i + 1:j], j
            out.append((txt, "m" + ("s" if c == "_" else "u")))
        else:
            buf += c
            i += 1
    flush()
    return out


def fragments(items):
    """Speaker notes as short bullet fragments."""
    return "\n".join("• " + x for x in items)


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = textbox(slide, x, y, w, h, align, anchor)
    add_runs(tb.text_frame.paragraphs[0], runs, size, color)
    return tb


def lines_box(slide, x, y, w, items, size=20, color=BLACK, spacing=1.15, wrap=False):
    """Several unbulleted lines (equations, definitions), one line each: word wrap off, so PowerPoint cannot wrap."""
    tb = textbox(slide, x, y, w, len(items) * size * 1.2 * spacing / 72 + 0.06)
    tf = tb.text_frame
    tf.word_wrap = wrap
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", str(int(spacing * 100000)))
        add_runs(p, runs, size, color)
    return tb


def bullets(slide, items, size=20, x=0.35, y=TEXT_Y, w=12.6):
    tb = textbox(slide, x, y, w, 0.47 * len(items) + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
        sb = etree.SubElement(pPr, qn("a:spcBef"))
        etree.SubElement(sb, qn("a:spcPts")).set("val", "0")
        bf = etree.SubElement(pPr, qn("a:buFont"))
        bf.set("typeface", "Wingdings")
        bf.set("panose", "05000000000000000000")
        bf.set("pitchFamily", "2")
        bf.set("charset", "2")
        etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
        add_runs(p, runs, size)
    return tb


def picture(slide, name, x=None, y=FIG_Y, h=FIG_H, right=13.05, w=None):
    if w is not None:
        pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), width=emu(w))
    else:
        pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = emu(x) if x is not None else Emu(int(right * 914400) - pic.width)
    return pic


ISOLATED = ("Computed with isolated atoms, before the bonding correction; method errors changed by 10 to 25% in the "
            "corrected run, not rerun here")     # every slide from the cell1000s_rowc exit waves (v19)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def table():
    return json.loads((DATA / "effects_table.json").read_text())


def nmax(err):
    """N_max = counting noise of one tilt / error power, from err = P_err / P_count; two significant figures."""
    n = 1.0 / err
    if n < 10:
        return f"{n:.2g}"
    e = int(math.floor(math.log10(n))) - 1
    return f"{round(n / 10 ** e) * 10 ** e:,.0f}"


def fmt(v):
    """Plain number for notes, two significant figures (one below 0.001): 1.3, 0.012, 0.0006."""
    if v >= 0.095:
        return f"{v:.2g}"
    e = int(math.floor(math.log10(v)))
    sig = 2 if e >= -3 else 1
    return f"{round(v, sig - 1 - e):.{sig - 1 - e}f}"


def cost():
    """One L40S GPU, from forward's HPC table: ms per absorptive multislice slice (4096^2 pixels, 2.5 A, benchmark
    cell) and per propagation step (one FFT pair and a multiply; an upper bound), s per 200 nm image; and the tilt
    slice ratio of the slide-tilt session (rotated atoms, 200 nm lamella, 800 nm field, +-60 deg)."""
    h = json.loads(HPC.read_text())
    n = json.loads(TILT.read_text())
    return {"slice_ms": h["per_slice"]["all_in_ms"], "fft_ms": h["per_slice"]["propagation_ms_per_slice"],
            "image_s": h["rungs"]["5 absorptive multislice"]["l40s_s"], "slices": 800,
            "tilt": n["lamellae"]["200"]["slices_ratio_rotate_vs_lamella_slices"],
            "path": n["mean_path_factor"]}


SLICE_WHAT = "absorptive multislice, lookup-table potentials, 4096² pixels, 2.5 Å slices, benchmark cell"
ALPHA_SIM = (0.03, 0.05, 0.1)   # mrad, as common.ALPHA_SIMULATORS (InSilicoTEM, Parakeet)
T_TILT = "Sample: Tilt Geometry and Minimum Volume"
T_PATH = "Sample: Path Length and Defocus Gradient"
T_NOISE = "Noise: Poisson, Solvent, and Crowding"
T_MOTION = "Sample: Beam Induced Motion and Charging"
T_DOSE = "Detection: Dose Fractionation"


# ---------------------------------------------------------------- slides
TOP_Y = 1.0               # plain sentences under the title (v04 review: no bullet stacks)
CONTENT_BOTTOM = 6.12     # all content above this (CONVENTIONS, PowerPoint for Mac check of v07)
TAKE_Y, TAKE_H = 6.24, 0.56   # one take-home line; the Stanford logo starts at 6.97 in


def top_lines(slide, items, size=20):
    return lines_box(slide, 0.4, TOP_Y, 12.6, items, size=size, spacing=1.2, wrap=True)


def take_home(slide, runs, size=18):
    """One take-home line, the deck's standard style (as in talk/mip and talk/water): square Wingdings bullet, no fill,
    no label, box named "Take home" at top 6.24 in, height 0.56 in (CONVENTIONS, PowerPoint for Mac check); 18 pt
    leaves 1 in of spare width, because PowerPoint for Mac wraps earlier than our measurement."""
    tb = textbox(slide, 0.35, TAKE_Y, 12.6, TAKE_H, anchor=MSO_ANCHOR.MIDDLE)
    tb.name = "Take home"
    p = tb.text_frame.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", "228600")
    pPr.set("indent", "-228600")
    ln = etree.SubElement(pPr, qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
    bf = etree.SubElement(pPr, qn("a:buFont"))
    bf.set("typeface", "Wingdings")
    bf.set("panose", "05000000000000000000")
    bf.set("pitchFamily", "2")
    bf.set("charset", "2")
    etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
    add_runs(p, runs, size)
    return tb


def slide_main(s):
    """Beam and detection: effects by priority, against the 10% line in the 20, 7 and 3 A bands."""
    c = cost()
    top_lines(s, [
        "Tier: coarsest band where the pixel by pixel error is over 10% of the shot noise of one tilt",
        f"Most effects cost under one multislice slice per image: {c['slice_ms']:.0f} ms at 4096² on one L40S GPU",
    ])
    picture(s, "fig_ranked.png", x=0.85, y=1.85, h=3.98)
    take_home(s, mx("Every band needs the CTF, magnification and tilt; 7 Å adds focus through the lamella, 3 Å *C*_s "
                    "and astigmatism", False), size=16)
    r = table()["rows"]
    bt = r["beam_tilt"]["2000"]["3A"]
    mp = r["mag_particle"]["2000"]
    notes(s, fragments([
        "Example: cell1000 exit waves from absorptive multislice (atomic water), 100, 200, 400 nm; one effect on "
        "at a time; dot 200 nm, bar 100 to 400 nm; 3 µm underfocus at the mid-plane",
        "Axis: band mean of error power / shot noise power of one tilt (3 e/Å², zero-loss image); 20 Å shape "
        "16 to 25 Å, 7 Å helices, sheets 5.6 to 8.75 Å, 3 Å side chains 2.4 to 3.75 Å",
        f"10% line and tiers: proposals; average of N particles: 10% / N; beam tilt is {fmt(bt)} of the shot noise "
        "of one tilt at 3 Å, just under the line; focus through lamella = focus change through the thickness",
        "Pixel by pixel: the error counts rigid shifts; 0.5% magnification anisotropy moves features up to 18 Å at "
        "the corners of a 1 µm field; aligning each 30 nm particle removes the shift and leaves "
        f"{fmt(mp['20A'])} / {fmt(mp['7A'])} / {fmt(mp['3A'])} of the shot noise of one tilt (20 / 7 / 3 Å)",
        f"Times: one L40S GPU, forward HPC table ({SLICE_WHAT}): {c['slice_ms']:.0f} ms per slice; a multiply in "
        f"Fourier space is one FFT pair, {c['fft_ms']:.0f} ms or less; 200 nm image {c['slices']} slices, "
        f"{c['image_s']:.0f} s",
        f"Tilt cost: rotated atoms, 200 nm lamella, 800 nm field, 41 tilts over ±60°: {c['tilt']:.1f} times the "
        f"slices of 41 untilted lamellae ({T_TILT}); the path alone, t / cos θ, is {c['path']:.2f} times",
        "CTF contrast transfer function, C_s spherical aberration (defined in the chart labels); detector blur: the "
        "MTF (modulation transfer function), see Detection: Detector Response Function",
        f"Poisson noise, dose fractionation and charging: {T_NOISE}; {T_DOSE}; {T_MOTION}",
        "Sources: Glaeser 2021 (spherical and chromatic aberration, 1 to 2 µrad), Nakane 2020 (0.7, 0.3 eV), "
        "Mastronarde 2024, Zivanov 2018, Himes and Grigorieff 2021, Falcon 4i datasheet; estimates: 1 µm field, "
        "1 Å pixel, 50 nm astigmatism, 0.2 mrad beam tilt, 0.5% magnification, 9% coincidence, MTF from DQE",
    ]))


EQ_SIZE, DEF_SIZE = 20, 16
SHARED_H = 3.9            # aberration and incoherence plots: same size and axes
EQ_Y, PLOT_Y = 2.05, 1.95


def slide_aberrations(s):
    top_lines(s, [
        f"Cost: all aberrations are one multiply in Fourier space, {cost()['fft_ms']:.0f} ms at 4096² on one "
        "L40S GPU",
        "Defocus error reaches 10% of the shot noise of one tilt at 95, 27 and 6 nm for 20, 7 and 3 Å",
    ])
    lines_box(s, 0.4, EQ_Y, 5.15, [
        mx("*χ*(*q*) = π*λq*^2(½*C*_s*λ*^2*q*^2 − Δ*f*)"),
        mx("Δ*f* → Δ*f* + ½*A* cos 2*φ*"),
        mx("*χ* → *χ* + 2π*C*_s*λ*^2*τq*^3 cos *φ*"),
    ], size=EQ_SIZE, spacing=1.4)
    lines_box(s, 0.4, EQ_Y + 1.65, 5.15, [
        mx("*χ* aberration phase", False),
        mx("*q* spatial frequency, *φ* its direction", False),
        mx("wavelength *λ* = 0.02 Å", False),
        mx("spherical aberration *C*_s = 2.7 mm", False),
        mx("defocus Δ*f*, astigmatism *A*, beam tilt *τ*", False),
    ], size=DEF_SIZE, color=INK2, spacing=1.25)
    picture(s, "fig_aberrations.png", y=PLOT_Y, h=SHARED_H)
    take_home(s, mx("Spherical aberration *C*_s and astigmatism cost over 10% of the shot noise of one tilt only at "
                    "3 Å", False))
    r = table()["rows"]
    v = lambda k, b: fmt(r[k]["2000"][b])
    notes(s, fragments([
        "Curves: error spectrum of the 200 nm example exit wave, each point the mean over ±25% in frequency "
        "(the band width), so the band values match the ranked chart",
        "Values from the CTF fit of each tilt; spherical aberration 2.7 mm (Glaeser 2021); 50 nm astigmatism and "
        "0.2 mrad beam tilt are estimates (tilt series show 20 to 220 nm, Mastronarde 2024; up to 0.25 mrad, "
        "Zivanov 2018)",
        f"Spherical aberration / astigmatism / beam tilt, of the shot noise of one tilt: 20 Å {v('cs', '20A')} / {v('astig', '20A')} / {v('beam_tilt', '20A')}; "
        f"7 Å {v('cs', '7A')} / {v('astig', '7A')} / {v('beam_tilt', '7A')}; 3 Å {v('cs', '3A')} / "
        f"{v('astig', '3A')} / {v('beam_tilt', '3A')}",
        "Beam tilt: leading term shown; the run shifts the full χ and removes the image shift; defocus error at "
        "10%: interpolated from runs at 2.5 to 900 nm",
        "Defocus error differs from tilt to tilt, so it averages like an envelope over a tilt series",
        f"Time: one FFT pair and a multiply per 4096² image, one L40S GPU: the propagation step of forward's HPC "
        f"table, an upper bound; a full multislice slice is {cost()['slice_ms']:.0f} ms",
    ]))


def slide_incoherence(s):
    eff = {t: json.loads((DATA / "effects" / f"effects_t{t}.json").read_text()) for t in (1000, 2000, 4000)}
    sp = {t: json.loads((DATA / "effects" / f"spatial_t{t}.json").read_text())["runs"] for t in (1000, 2000, 4000)}
    pc = eff[2000]["P_count"]
    ex = eff[2000]["errors"]
    sim = [sp[2000][f"{a:g}"]["err"]["3A"] / pc for a in ALPHA_SIM]
    env20 = [eff[t]["errors"]["spatial_env_0.02"]["20A"] / sp[t]["0.02"]["err"]["20A"] for t in (1000, 2000, 4000)]
    env3 = [1 - eff[t]["errors"]["spatial_env_0.02"]["3A"] / sp[t]["0.02"]["err"]["3A"] for t in (1000, 2000, 4000)]
    top_lines(s, [
        f"Cost: 3 defocus and 9 illumination angle images, each {cost()['fft_ms']:.0f} ms at 4096² on one "
        "L40S GPU",
        f"Simulators use 30 to 100 µrad, which costs {sim[0]:.0%} to {sim[-1]:.0%} of the shot noise of one tilt "
        "at 3 Å",
    ])
    lines_box(s, 0.4, EQ_Y, 5.15, [
        mx("*E*_t(*q*) = exp[−½(π*λ*Δ*q*^2)^2]"),
        mx("*E*_s(*q*) = exp[−(π*α*/*λ*)^2(*C*_s*λ*^3*q*^3 − Δ*f λq*)^2]"),
    ], size=EQ_SIZE, spacing=1.4)
    lines_box(s, 0.4, EQ_Y + 1.2, 5.15, [
        mx("*E*_t, *E*_s envelopes: energy spread, illumination", False),
        mx("focal spread Δ = 33 Å at 0.7 eV, 15 Å at 0.3 eV", False),
        mx("illumination semi-angle *α* (1/e)", False),
        mx("lamella thickness *t*: focus spread *t* / √12", False),
        mx("*q* spatial frequency, *λ* = 0.02 Å, *C*_s = 2.7 mm", False),
    ], size=DEF_SIZE, color=INK2, spacing=1.25)
    picture(s, "fig_incoherence.png", y=PLOT_Y, h=SHARED_H)
    take_home(s, "Measured coherence stays under the 10% line; focus through the lamella crosses it at 7 and 3 Å")
    notes(s, fragments([
        "Exact sums: 3 defocus values (same as 7); 3 × 3 tilts at 2 µrad (same as 7 × 7), 15 × 15 at 20 to 100 µrad "
        "(3 × 3 gave 0.15 instead of 0.53 at 3 Å, 100 µrad); focus through lamella: 58 nm rms at 200 nm, coherent, "
        "so multislice includes it and a projection leaves it out",
        "Measured: 0.71 and 0.28 eV (Nakane 2020), 1 to 2 µrad (Glaeser 2021); 2 µrad as the 1/e angle is our "
        "reading; chromatic aberration 2.7 mm",
        "Simulators: 30 to 50 µrad in the InSilicoTEM code, 100 µrad in Parakeet (Parkhurst 2021); 3 Å error "
        f"{' / '.join(fmt(v) for v in sim)} of the shot noise of one tilt at 30 / 50 / 100 µrad, 200 nm",
        f"Envelope on the wave at 20 µrad, against the sum over angles: {env20[0]:.0f} to {env20[-1]:.0f} times the "
        f"20 Å error, {env3[0]:.0%} to {env3[-1]:.0%} low at 3 Å (100 to 400 nm); it damps the interference between "
        "scattered beams",
        f"Energy spread at 3 Å: X-FEG {fmt(ex['temporal_exact']['3A'] / pc)}, cold FEG "
        f"{fmt(ex['temporal_exact_cfeg']['3A'] / pc)} of the shot noise of one tilt",
        f"Time: each image one FFT pair and a multiply from the same exit wave, {cost()['fft_ms']:.0f} ms or less per "
        "4096² image on one L40S GPU (forward HPC table)",
    ]))


def slide_tilt(s):
    # side view, beam from the top; lamella tilted by theta about an axis normal to the page
    cx, cy, Ls, ts, th = 3.0, 3.05, 4.3, 0.42, 30.0
    tt = math.radians(th)
    for xb in (cx - 1.6, cx, cx + 1.6):
        line(s, xb, 1.2, xb, 1.7, BLUE, 2.0, tail="triangle")
    label(s, cx + 1.8, 1.17, 1.4, 0.4, "300 kV", 16, INK2)
    slab = rect(s, cx - Ls / 2, cy - ts / 2, cx + Ls / 2, cy + ts / 2, SLAB, None, SLAB_LINE, line_w=1.5)
    slab.rotation = th                       # clockwise: the right end is lower, farther from the lens above
    line(s, 0.55, cy, 5.45, cy, GREY, 1.25, dash=True)
    label(s, 4.0, cy - 0.42, 1.6, 0.4, "focal plane", 15, INK2, PP_ALIGN.RIGHT)

    def mid(x):                              # slab mid-plane height at x (screen y grows downwards)
        return cy + (x - cx) * math.tan(tt)

    xo = 1.5
    for sg in (-1, 1):
        x = cx + sg * xo
        line(s, x, cy, x, mid(x), ORANGE, 2.0, head="triangle", tail="triangle")
    label(s, cx + xo + 0.12, cy + 0.2, 2.4, 0.4, [("Δ", ""), ("f", "i"), (" = Δ", ""), ("f", "i"), ("0", "s"),
                                                (" + ", ""), ("x", "i"), (" tan ", ""), ("θ", "i")], 18, ORANGE)
    # path through the slab, just left of the tilt axis
    xp = cx - 0.45
    h = ts / 2 / math.cos(tt)
    line(s, xp, mid(xp) - h, xp, mid(xp) + h, DARK, 1.75, head="triangle", tail="triangle")
    label(s, 0.45, cy + 1.0, 2.4, 0.4, [("L", "i"), (" = ", ""), ("t", "i"), (" / cos ", ""), ("θ", "i")], 18, DARK)
    line(s, xp - 0.03, mid(xp) + h * 0.6, 1.55, cy + 1.05, DARK, 0.75)
    rect(s, cx - 0.06, cy - 0.06, cx + 0.06, cy + 0.06, DARK, shape=MSO_SHAPE.OVAL)
    label(s, 0.45, 4.85, 5.4, 0.4, "Tilt axis normal to the page, 1 µm field across it", 15, INK2)
    picture(s, "fig_tilt.png")
    g = json.loads((DATA / "geometry.json").read_text())
    bullets(s, [
        "At 60° the defocus changes by 1.7 µm across a 1 µm field: one CTF per strip, from the tilt angle",
        "The path grows as 1 / cos θ, which costs 1.28 times more slices over ±60°",
        "A tilted multislice in the beam frame includes both, with the field depth as extra empty slices",
    ])
    notes(s, (
        "STEM is not part of this talk, so this slide covers the tilt geometry only. Defocus is 3 µm underfocus at "
        "the tilt axis, measured from the mid-plane of the lamella. In a tilted lamella the "
        "defocus changes across the field as x tan θ, with x the distance from the tilt axis. For a 1 µm field "
        "at 60° that is a 1.7 µm range. The plot shows the error of a twin that uses the defocus of the tilt axis "
        "for the whole field, averaged over the field, from the cell1000 exit waves, as N_max. Near 20 Å it falls "
        "to 1 at about 60°. Near 4 Å it is near 1 from about 10°. Averaged over a ±60° series near 20 Å, N_max is "
        f"{nmax(g['gradient']['2000']['20A']['series_mean'])} for 200 nm.\n\n"
        "Near 20 Å one defocus is adequate up to about 0.4 µm of error, so one CTF per tilt is fine below 45° "
        "and two strips are enough at 60°. Near 4 Å the defocus must follow each pixel. A multislice through the "
        "tilted lamella, in the frame of the beam, does this automatically: the field depth just becomes empty "
        "slices, which are one propagation each.\n\n"
        "The path through the lamella grows as 1/cos θ, a factor of 2 at 60°. Averaged over ±60° in 3° steps it "
        f"is {g['mean_path_factor']:.2f}, so a tilt series costs 28% more slices than the untilted lamella. "
        "Leaving out the longer path is like imaging a 100 nm lamella where the beam sees 200 nm: N_max near "
        f"20 Å is {nmax(g['path60']['1000']['20A'])}, and the zero-loss intensity drops "
        f"from {g['path60']['1000']['mean_I_t']:.2f} to {g['path60']['1000']['mean_I_2t']:.2f}."))


def slide_detector(s):
    top_lines(s, [
        f"Cost: MTF and DQE are one multiply each, {cost()['fft_ms']:.0f} ms at 4096² on one L40S GPU",
        "With 1 Å pixels, 3 Å sits at 0.67 of Nyquist, where the Falcon 4i DQE is about 0.65",
    ])
    lines_box(s, 0.4, EQ_Y, 6.2, [
        mx("*I*_det(*q*) = MTF(*q*) *I*(*q*) + noise"),
        mx("DQE(*q*) = MTF(*q*)^2 / NPS(*q*)"),
        mx("*P*_noise(*q*) = *P*_shot / DQE(*q*)"),
    ], size=EQ_SIZE + 2, spacing=1.4)
    lines_box(s, 0.4, EQ_Y + 1.85, 6.2, [
        mx("MTF modulation transfer function", False),
        mx("DQE detective quantum efficiency", False),
        mx("NPS noise power spectrum in units of *P*_shot", False),
        mx("*P*_shot shot noise power of one tilt", False),
        mx("Falcon 4i DQE: 0.92, 0.72, 0.50 at 0, ½, 1 Nyquist", False),
    ], size=DEF_SIZE, color=INK2, spacing=1.25)
    picture(s, "fig_detector.png", y=PLOT_Y, h=3.95)
    take_home(s, "MTF left out costs 1.5% of the shot noise of one tilt at 3 Å; DQE raises noise power 1.5 times")
    r = table()["rows"]
    notes(s, fragments([
        "Falcon 4i DQE from the datasheet; no published MTF; dashed MTF = √(DQE / DQE(0)), assumes a flat NPS",
        "1 Å pixel is an estimate: the 3 Å band reaches 2.4 Å, so pixels must be 1.2 Å or less",
        f"MTF left out, 200 nm: {fmt(r['mtf']['2000']['3A'])} of the shot noise of one tilt at 3 Å, "
        f"{fmt(r['mtf']['2000']['20A'])} at 20 Å; noise power × 1 / 0.65 = 1.5 at 3 Å",
        "Coincidence loss scales the contrast by 1 − loss: 17% at 8 e/px/s (Falcon 4i application note), "
        "9% at 4 e/px/s our estimate",
        f"MTF multiplies the image, DQE scales the noise power only; noise model in {T_NOISE}",
    ]))


def slide_energy_filter(s):
    """Slit width sweep (energy_filter.py) and filter artifacts, 200 nm unless stated."""
    ef = {t: json.loads((DATA / f"energy_filter_t{t}.json").read_text()) for t in (1000, 2000, 4000)}
    sl, sh = ef[2000]["slits"], ef[2000]["shifts"]
    top = lambda e: max(e.values())
    worst = max(top(ef[t]["slits"][w]["err"]) for t in ef for w in ("20", "15", "10"))
    nf = sl["none"]["err"]
    r = table()["rows"]
    c = cost()
    cd = json.loads((DATA / "chromatic_distortion_t2000.json").read_text())["cases"]
    on = {t: json.loads((DATA / f"energy_onset_t{t}.json").read_text()) for t in (1000, 2000, 4000)}
    on20 = [top(on[2000][o]["20"]["err"]) for o in ("7.5", "7", "6.5", "6")]
    worst = max(worst, max(top(on[t][o][w]["err"]) for t in on for o in on[t] for w in ("20", "15", "10")))
    assert 0.005 < worst < 0.01           # take-home: under 1% for a centered slit, every onset and thickness
    top_lines(s, [
        f"Cost: one image per passed loss energy, {c['fft_ms']:.0f} ms at 4096² on one L40S GPU, plus calibration",
        f"A 20 eV slit costs {min(on20) * 100:.1f} to {max(on20):.1%} of the shot noise of one tilt at 200 nm; no filter "
        f"{min(nf.values()) * 100:.0f} to {max(nf.values()):.0%}",
    ])
    picture(s, "fig_energy_filter.png", x=0.3, y=1.95, h=3.95)
    # artifacts at the limits of the Thermo datasheet (DS0352): three aligned columns
    x0, xs, ws, y0, rh, fs = 6.95, (6.95, 8.8, 11.45), (1.85, 2.6, 1.8), 1.98, 0.32, 13
    rows = [("Artifact", "Limit (Thermo datasheet)", "Error, 200 nm"),
            ("Non-isochromaticity", "< 1 eV (Selectris), < 0.3 eV (X)",
             f"{fmt(top(sh['20_1']['err_vs_centred']))} (20 eV slit)"),
            ("ZLP drift", "< ±1.5 eV per 24 h", f"{fmt(top(sh['20_1.5']['err_vs_centred']))} (20 eV slit)"),
            ("5 eV slit clips the ZLP", "2.5 eV, both limits added", "half the dose lost"),
            ("Geometric distortion", "< 0.5% (Selectris), < 0.1% (X)",
             f"{fmt(r['mag_particle']['2000']['3A'])} at 3 Å, aligned"),
            ("Chromatic distortion", "< 0.4% (Selectris), < 0.1% (X)",
             f"{cd['Selectris, 10 eV, X-FEG']['total']['3A']:.2f} at 3 Å, estimate")]
    assert abs(sh["5_2.5"]["zlp_clipped"] - 0.5) < 0.01
    for i, row in enumerate(rows):
        for x, w, txt in zip(xs, ws, row):
            tb = label(s, x, y0 + i * rh, w, rh, [(txt, "b" if i == 0 else "")], fs, INK2 if i == 0 else BLACK)
            tb.text_frame.word_wrap = False     # one line per cell; columns are spaced for the widest cell
    line(s, x0, y0 + rh - 0.01, 13.1, y0 + rh - 0.01, GREY, 0.75)
    lines_box(s, x0, y0 + len(rows) * rh + 0.1, 6.15, [
        mx("Error: largest band, over the shot noise of one tilt", False),
        mx("ZLP zero-loss peak, 0.7 eV wide; the slit is centered on it", False),
        mx("*C*_c chromatic aberration 2.7 mm: focus shift *C*_c Δ*E* / *E*", False),
        mx("non-isochromaticity: ZLP energy change across the field", False),
        mx("chromatic distortion: image position changes with energy", False),
        mx("*L*_in inelastic mean free path, 395 nm at 15 eV (Rice 2018)", False),
        mx("Loss model (estimate): peak 21 eV, onset 6 to 7.5 eV, plots 7.5 eV", False),
    ], size=14, color=INK2, spacing=1.2)
    take_home(s, f"Slits of 10 to 20 eV cost under {math.ceil(worst * 100)}% of the shot noise of one tilt "
              "to 400 nm; 5 eV slits clip with drift")
    sw = ef[2000]
    s30 = sl["30"]
    nf4 = ef[4000]["slits"]["none"]["err"]
    l20 = ef[2000]["slits"]["20"]["err"]
    notes(s, fragments([
        "Slit centered on the ZLP passes losses up to half its width; Rice's L_in (395 nm at 15 eV, 435 nm at "
        f"20 eV) puts {sw['rice_fraction_7p5_10']:.1%} of losses between 7.5 and 10 eV",
        f"Loss spectrum: one Drude peak at 21 eV, width {sw['drude_width_eV']:.0f} eV fitted to Rice, sharp onset "
        f"at 7.5 eV (estimate); a 30 eV slit then passes {s30['fraction_of_losses_passed']:.0%} of losses, "
        f"L_in {sw['L_in_nm']['30']:.0f} nm",
        "Passed electrons keep the elastic contrast (physics ladder model): chromatic defocus 0.11 µm per 10 eV, "
        "angular spread cut at 5 mrad, depth spread; three or more losses flat; error likely a lower bound "
        "for no filter",
        f"Error / shot noise of one tilt, 200 nm: no filter {' / '.join(fmt(v) for v in nf.values())}, 30 eV "
        f"{' / '.join(fmt(v) for v in s30['err'].values())}, 20 eV {' / '.join(fmt(v) for v in l20.values())} "
        f"(physics ladder 0.0011 / 0.0009 / 0.0010); 400 nm no filter {' / '.join(fmt(v) for v in nf4.values())}",
        f"Signal / shot noise power, 200 nm: zero-loss {' / '.join(f'{v:.2f}' for v in sw['snr_zero_loss'].values())}, "
        f"no filter {' / '.join(f'{v:.2f}' for v in sl['none']['snr'].values())}",
        "With the 7.5 eV onset of the plots, 15 eV and narrower pass no losses by construction; the 15 eV row of Beam and Detection: Effects by "
        "Priority uses 3% of plasmon losses as a flat background (Himes and Grigorieff 2021), 0.0003 at 20 Å",
        f"Onset of losses: the application note says 6 to 7 eV; a 20 eV slit then costs "
        f"{top(on[2000]['7']['20']['err']):.1%} to {top(on[2000]['6']['20']['err']):.1%} of the shot noise of one tilt "
        f"at 200 nm, {top(on[4000]['7']['20']['err']):.1%} to {top(on[4000]['6']['20']['err']):.1%} at 400 nm; a 15 eV "
        f"slit passes a few losses, at most {top(on[4000]['6']['15']['err']):.1%}; a centered 10 eV slit passes none",
        f"Take-home: centered slits, onset 6 to 7.5 eV, 100 to 400 nm; a 20 eV slit off by the 1.5 eV drift limit costs "
        f"up to {top(on[4000]['6']['20+1.5']['err']):.1%} at 400 nm, {top(on[2000]['6']['20+1.5']['err']):.1%} at 200 nm",
        "Limits: Thermo datasheet DS0352, filter performance table; X is the Selectris X at 300 kV; minimum slit 2 eV, "
        "1 eV (X)",
        "Selectris application note v2.1: 10 eV is the usual slit for cryoEM; non-isochromaticity can reach a few eV "
        "at the lowest magnifications",
        "Drift and non-isochromaticity applied to the whole field, an upper bound; 2.5 eV costs at most 0.4% of the "
        "shot noise of one tilt at 400 nm",
        f"ZLP 0.7 eV FWHM (Nakane 2020): a 5 eV slit loses {sh['5_1.5']['zlp_clipped']:.2%} at 1.5 eV, "
        f"{sh['5_2.5']['zlp_clipped']:.0%} at 2.5 eV (drift 1.5 eV plus non-isochromaticity 1 eV); a 10 eV slit "
        "neither clips nor passes losses up to 2.5 eV",
        "Geometric distortion: a Selectris at its limit gives the whole 0.5% of the magnification row; after "
        "per-particle alignment "
        f"{' / '.join(fmt(v) for v in r['mag_particle']['2000'].values())} (20 / 7 / 3 Å); one resampling with a "
        "measured map",
        "Chromatic distortion (estimate): the datasheet gives no energy range; 0.4% of the distance from the center "
        f"over 10 eV costs {cd['Selectris, 10 eV, X-FEG']['total']['3A']:.2f} at 3 Å, over 20 eV "
        f"{fmt(cd['Selectris, 20 eV, X-FEG']['total']['3A'])}; Selectris X "
        f"{fmt(cd['Selectris X, 10 eV, X-FEG']['total']['3A'])} or less; 1 µm field",
        "Most of it at 3 Å is the 0.7 eV width of the ZLP smearing the image, not the passed losses "
        f"({fmt(top(cd['Selectris, 10 eV, X-FEG']['losses']))} or less)",
        "Cost: 12 loss energies here; calibration is ZLP centering, isochromaticity tuning and a distortion map",
    ]))


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in KEEP:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    sl = list(prs.slides)
    slide_main(sl[0])
    slide_aberrations(sl[1])
    slide_incoherence(sl[2])
    slide_tilt(sl[3])
    if (FIGS / "fig_detector.png").exists():
        slide_detector(sl[4])
    # new slide 6: energy filter, on the layout of the backup slides
    s6 = prs.slides.add_slide(sl[1].slide_layout)
    for ph in list(s6.placeholders):
        if ph.placeholder_format.type != 1 and ph.placeholder_format.idx != 0:   # keep the title only
            ph._element.getparent().remove(ph._element)
    s6.shapes.title.text = "Beam Effects: Energy Filter"
    slide_energy_filter(s6)
    for s in (sl[0], sl[1], sl[2], sl[4], s6):   # not the tilt slide, which the tilt_geometry piece replaces
        notes(s, s.notes_slide.notes_text_frame.text + "\n• " + ISOLATED)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
