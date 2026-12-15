"""Assemble the talk deck from the slide pieces built by the topic sessions.

    python3 assemble.py            # writes OUT (20261215_CZI_cryoET_DigitalTwin_v19.pptx) next to v02

Starts from v02 (title slide, acknowledgements, masters and layouts), copies each piece's slides in
the order of ORDER below, adds title-only placeholders for slides that do not exist yet, and drops
v02's empty title-only slides that a piece replaces. Pieces and v02 are only read, never written.
Slides are copied shape by shape; pictures are re-added as new image parts, and speaker notes are
copied as text. The pieces hold only pictures and native shapes, so nothing else needs copying.
"""
from __future__ import annotations

import copy
import io
import os
import sys
from pathlib import Path

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn

TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET")
BASE = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
OUT = TALK / "20261215_CZI_cryoET_DigitalTwin_v19.pptx"


def piece(name: str) -> Path:
    return TALK / f"20261215_CZI_cryoET_{name}.pptx"


SRC = {
    "scene": piece("scene_v01"),
    "hero": piece("hero_v01"),
    "noise": piece("noise_v01") if piece("noise_v01").exists() else Path.home() / "data/icecore/talk/noise/draft.pptx",
    "tilt": piece("tilt_geometry_v01"),
    "mip": piece("mip_v03"),
    "bench": TALK / "benchmark/benchmark_slides.pptx",
    "ladder": piece("physics_ladder_v01"),
    "potential": piece("sample_potential_v02"),
    "water": piece("water_v01"),
    "protein": piece("protein_v01"),
    "beam": piece("beam_detection_v01"),
    "motion": piece("motion_v02"),
    "golden": piece("golden_tests_v01"),
    "synthesis": piece("synthesis_v01"),
    "recommend": piece("recommendations_v01"),
    "acks": piece("acks_v01"),
    "passline": piece("pass_line_v01"),        # talk/deck/pass_line.py
}

# Each entry: ("v02", slide number in v02), (source key, slide number in that piece, fallback title),
# or ("new", title). A piece slide that does not exist yet becomes a title-only placeholder.
# CUT marks main-line slides I suggest moving to backup if the talk runs long.
MAIN = [
    # Opening and methods
    (("v02", 1), ""),
    (("recommend", 1, "Opening"), ""),
    (("ladder", 1, "Physics: From Projection to Multislice"), ""),
    # The benchmark and how it is scored
    (("scene", 1, "Example Benchmark: Atomic Model of a Cell Lamella"), ""),
    (("hero", 1, "Benchmark: Images of Thicker Lamellae"), ""),
    (("passline", 1, "Benchmark: What a 10% Error Means"), ""),
    (("passline", 2, "Benchmark: One Tomogram or an Average"), ""),
    (("recommend", 3, "Benchmark: Scoring Each Model"), ""),
    # Noise
    (("hero", 2, "Example Benchmark: Noise on a Ribosome"), ""),
    (("hero", 3, "Example Benchmark: Noise on a Proteasome"), ""),
    (("noise", 1, "Noise: Poisson, Solvent, and Crowding"), ""),
    # Forward model numerics
    (("ladder", 8, "Physics: Images from Each Method"), ""),
    (("ladder", 2, "Physics: Error of Each Method"), ""),
    (("ladder", 3, "Physics: Slice and Pixel Size Convergence"), ""),
    (("potential", 1, "Sample: Atomic Potentials and Pixel Size"), ""),
    (("potential", 4, "Physics: Coarse Pixels, Absorbed Electrons"), ""),
    # Sample model
    (("potential", 5, "Sample: 2D Lookup, 2D FFT, 3D Integration"), ""),
    (("mip", 1, "Sample: Mean Inner Potential of Ice", ("potential", 3)), ""),
    (("potential", 6, "Sample: Bonding and Charged Residues"), ""),
    (("potential", 2, "Sample: Explicit or United-Atom Hydrogen"), ""),
    (("water", 1, "Sample: Water Representation"), ""),
    (("protein", 1, "Sample: Protein Representation"), ""),
    # The answer to the opening grid
    (("synthesis", 1, "Tradeoffs: Pass Line at 10% of Shot Noise"), ""),
    (("synthesis", 2, "Tradeoffs: Pass Line at 30% of Shot Noise"), ""),
    (("synthesis", 3, "Tradeoffs: Pass Line at 100% of Shot Noise"), ""),
    # Beam, motion and scale-up
    (("beam", 1, "Beam and Detection: Effects by Priority"), ""),
    (("hero", 5, "Beam Effects: Objective Aperture"), ""),
    (("motion", 1, "Sample: Beam Induced Motion and Charging"), ""),
    (("tilt", 1, "Sample: Tilt Geometry and Minimum Volume"), ""),
    (("water", 2, "Surrogates: Bulk Water as a Random Field"), ""),
    (("protein", 2, "Surrogates: Precomputed Protein Stamps"), ""),
    # Synthesis
    (("synthesis", 4, "Take Home Messages: Accuracy"), ""),
    (("synthesis", 5, "Take Home Messages: Computational Cost"), ""),
    (("golden", 1, "Golden Tests for Correctness Validation"), ""),
    (("recommend", 2, "Recommendations for the Roadmap"), ""),
    (("acks", 1, "Acknowledgements"), ""),
]
BACKUP = [
    (("v02", 18), ""),
    (("hero", 4, "Example Benchmark: Thickness Sweep"), ""),
    (("noise", 2, "Detection: Finite Dose Poisson Statistics"), ""),
    (("ladder", 4, "Physics: Weak Phase Approximation"), ""),
    (("ladder", 5, "Physics: Strong Phase Approximation"), ""),
    (("ladder", 6, "Physics: the Multislice Method"), ""),
    (("ladder", 7, "Physics: Absorptive Multislice"), ""),
    (("beam", 2, "Beam Effects: Coherent Wave Aberrations"), ""),
    (("beam", 3, "Beam Effects: Incoherence and CTF Variation"), ""),
    (("beam", 6, "Beam Effects: Energy Filter"), ""),
    (("tilt", 2, "Sample: Scan and Tilt Geometry", ("beam", 4)), ""),
    (("beam", 5, "Detection: Detector Response Function"), ""),
    (("motion", 3, "Detection: Dose Fractionation"), ""),
    (("motion", 2, "Sample: Charging"), ""),
    (("motion", 5, "Beam Effects: One Model for All Motion"), ""),
    (("motion", 4, "Beam Effects: Models Over a Tilt Series"), ""),
    (("protein", 3, "Sample: Radiation Damage, Ice and Protein"), ""),
]

# Take-home lines reworded here (Colin, v18 review: "20 what? be clearer"); the pieces keep their own text.
REWORD = {
    "Crowding reaches the shot noise of one tilt at 20 Å in 200–400 nm lamellae, not at 7 or 3 Å":
        "For 20 Å shapes, crowding reaches the shot noise of one tilt at 200 to 400 nm; not for finer detail",
    "Coarse-grained proteins: under 10% of the shot noise of one tilt only at 20 Å; finer needs atoms":
        "Coarse-grained proteins are good enough only for 20 Å shapes; helices and side chains need atoms",
    "Every band needs the CTF, magnification and tilt; 7 Å adds focus through the lamella, 3 Å Cs and astigmatism":
        "Always include the CTF, magnification and tilt; helices need focus through the lamella",
    "41 tilts of an 800 nm field: 13.9 h on one L40S with 1 Å pixels, for the 20 and 7 Å bands":
        "41 tilts of an 800 nm field: 13.9 h on one L40S with 1 Å pixels, good enough for 20 and 7 Å structures",
    "One stamp places 2× faster than atoms, so 1 or 2 stamps pay: averages of 100 at 3 Å, not 10,000":
        "1 or 2 stamps per molecule pay off: good enough for 3 Å averages of 100 particles, not 10,000",
}

# Same rule for other text on the slide faces: exact words inside one run, with the number of places expected.
REFACE = {
    "For averages of N = 10,000 at 3 Å, united atoms": ("For 3 Å averages of N = 10,000, united atoms", 1),
    "1 Å pixels, 20 and 7 Å bands": ("1 Å pixels, for 20 and 7 Å structures", 1),
    " and astigmatism cost over 10% of the shot noise of one tilt only at 3 Å":
        (" and astigmatism exceed 10% of the shot noise of one tilt only for side chains", 1),
    "of the shot noise of one tilt at 3 Å": ("of the shot noise of one tilt for side chains", 2),
    "Measured coherence stays under the 10% line; focus through the lamella crosses it at 7 and 3 Å":
        ("Measured coherence passes; focus through the lamella exceeds 10% for helices and side chains", 1),
    "At 800 nm absorption leaves 11% of the elastic beam; contrast changes under 0.03% of the shot noise of one tilt":
        ("At 800 nm absorption leaves 11% of the elastic beam; contrast error 0.02% of one tilt's shot noise", 1),
    "systematic: same in every particle; random: averages out":
        ("stays: same in every particle, stays in the average", 1),
    "systematic": ("stays", 3),
    "random": ("averages out", 1),
}

# Speaker notes: the benchmark potentials come from a 2D FFT per element (abTEM "infinite"), not a lookup table.
RENOTE = {"lookup-table projected potentials": "2D FFT projected potentials",
          "lookup-table potentials": "2D FFT potentials",
          "lookup-table potential": "2D FFT potential"}

TAKE_HOME = Path.home() / "repos/icecore/talk/synthesis/take_home.md"


def take_home_lines():
    """Slide title -> take-home sentence, from the synthesis session's take_home.md."""
    import re
    out = {}
    if TAKE_HOME.exists():
        for line in TAKE_HOME.read_text().splitlines():
            m = re.match(r"^- \*\*(.+?)\*\*: (.+)$", line)
            if m:
                out[m.group(1).strip()] = m.group(2).split(" [")[0].strip()
    return out


R_ATTRS = [qn("r:embed"), qn("r:link"), qn("r:id"), qn("r:pict")]


def layout_by_name(prs, name):
    for lay in prs.slide_layouts:
        if lay.name == name:
            return lay
    return prs.slide_layouts.get_by_name("Title and Content")


def clear_shapes(slide):
    for shp in list(slide.shapes):
        shp._element.getparent().remove(shp._element)


def set_notes(slide, text):
    if not text:
        return
    slide.notes_slide.notes_text_frame.text = text


def copy_slide(src, dst_prs):
    new = dst_prs.slides.add_slide(layout_by_name(dst_prs, src.slide_layout.name))
    clear_shapes(new)
    rmap = {}
    for rid, rel in src.part.rels.items():
        if rel.reltype in (RT.SLIDE_LAYOUT, RT.NOTES_SLIDE):
            continue
        if rel.is_external:
            rmap[rid] = new.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
        elif rel.reltype == RT.IMAGE:
            _, rmap[rid] = new.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))
        else:
            raise RuntimeError(f"unhandled relationship {rel.reltype} on slide {src.slide_id}")
    tree = new.shapes._spTree
    for el in src.shapes._spTree.iterchildren():
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        el = copy.deepcopy(el)
        for node in el.iter():
            for a in R_ATTRS:
                v = node.get(a)
                if v is not None:
                    if v not in rmap:
                        raise RuntimeError(f"slide {src.slide_id}: reference {v} has no relationship")
                    node.set(a, rmap[v])
        tree.append(el)
    bg = src._element.cSld.bg
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    if src.has_notes_slide:
        set_notes(new, src.notes_slide.notes_text_frame.text)
    return new


def placeholder(dst_prs, title, note):
    new = dst_prs.slides.add_slide(layout_by_name(dst_prs, "Title and Content"))
    for shp in list(new.shapes):
        if not (shp.is_placeholder and shp.placeholder_format.type == 1):  # keep the title only
            shp._element.getparent().remove(shp._element)
    new.shapes.title.text_frame.text = title
    set_notes(new, note)
    return new


def main():
    prs = Presentation(BASE)
    v02 = list(prs.slides)
    v02_ids = [s.slide_id for s in v02]
    cache = {}
    report = []
    order = []  # slide ids in final order
    used = set()

    def build(entry, flag):
        kind = entry[0]
        if kind == "v02":
            s = v02[entry[1] - 1]
            if entry[1] == 1:  # title slide: v02 has "Model  to" with a double space
                for shp in s.shapes:
                    if shp.has_text_frame:
                        for para in shp.text_frame.paragraphs:
                            for r in para.runs:
                                if "  " in r.text:
                                    r.text = r.text.replace("  ", " ")
            order.append(s.slide_id)
            report.append(("v02", entry[1], s.shapes.title.text_frame.text if s.shapes.title else "", flag))
            return
        key, n, fallback = entry[:3]
        if flag == "SKIP_IF_USED" and (key, n) in used:
            return
        path = SRC[key]
        if len(entry) > 3 and not (path.exists() and n <= len(Presentation(path).slides)):
            key, n = entry[3]
            path = SRC[key]
        if path.exists():
            if key not in cache:
                cache[key] = Presentation(path)
            slides = list(cache[key].slides)
            if n <= len(slides):
                new = copy_slide(slides[n - 1], prs)
                used.add((key, n))
                if flag == "CUT":
                    old = new.notes_slide.notes_text_frame.text if new.has_notes_slide else ""
                    set_notes(new, "[Candidate to move to backup if the talk runs long]\n" + old)
                order.append(new.slide_id)
                t = new.shapes.title.text_frame.text if new.shapes.title is not None else "(no title)"
                report.append((key, n, t, flag))
                return
        new = placeholder(prs, fallback, f"Placeholder: the {key} piece ({path.name}) does not have this slide yet.")
        order.append(new.slide_id)
        report.append((key, n, fallback + "  [PLACEHOLDER]", flag))

    n_main = []
    for entry, flag in MAIN:
        build(entry, flag)
    n_main.append(len(order))
    for entry, flag in BACKUP:
        build(entry, flag)

    reword(prs, order)
    reface(prs)
    renote(prs)

    # Put each main-line slide's own bottom line (the take-home, top 5.7 to 6.6 in) at the top of its notes.
    by_sid = {sl.slide_id: sl for sl in prs.slides}
    EMU = 914400
    done, missing = [], []
    for sid in order[: n_main[0]]:
        sl = by_sid[sid]
        t = sl.shapes.title.text_frame.text.strip() if sl.shapes.title is not None else ""
        if not t or t.startswith(("Take Home", "Acknowledgements", "Digital Twin")) or "|" in t:
            continue
        cands = [sh for sh in sl.shapes
                 if sh.has_text_frame and sh.top is not None and 5.7 * EMU < sh.top < 6.6 * EMU
                 and sh.text_frame.text.strip() and sh.width > 6 * EMU]
        if not cands:
            missing.append(t)
            continue
        line = " ".join(max(cands, key=lambda sh: sh.top).text_frame.text.split())
        old = sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""
        old = "\n".join(l for l in old.split("\n") if not l.startswith("Take home:"))
        set_notes(sl, f"Take home: {line}\n{old}")
        done.append(t)
    print(f"take-home lines added to {len(done)} slides; no bottom line found: {missing}")

    # Reorder sldIdLst to `order` and drop v02 slides not used.
    sldIdLst = prs.slides._sldIdLst
    by_id = {int(e.get("id")): e for e in sldIdLst}
    for e in list(sldIdLst):
        sldIdLst.remove(e)
    for sid in order:
        sldIdLst.append(by_id[sid])
    for sid in v02_ids:
        if sid not in order:
            prs.part.drop_rel(by_id[sid].get(qn("r:id")))

    backup_index(prs)
    align_take_homes(prs)

    # Slide numbers on the "Title and Content" layout clip at the right edge in PowerPoint for Mac (v07 check).
    for lay in prs.slide_layouts:
        for sh in lay.shapes:
            if sh.name == "TextBox 15":
                sh.left, sh.width = int(11.95 * 914400), int(1.10 * 914400)

    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    prs.save(out)
    for i, (key, n, t, flag) in enumerate(report, 1):
        print(f"{i:2d}  {key:9s} {n:<2d} {t}{'   [cut?]' if flag == 'CUT' else ''}")
    print(f"wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB, {len(order)} slides)")
    powerpoint_checks(out)


def reword(prs, order):
    """Apply REWORD to the take-home boxes of the slides in `order`; report any line that no longer matches."""
    from pptx.util import Pt
    left = dict(REWORD)
    for sl in prs.slides:
        if sl.slide_id not in order:
            continue
        for sh in sl.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                t = " ".join(p.text.split())
                if t in left and p.runs:
                    p.runs[0].text = left.pop(t)
                    p.runs[0].font.size = Pt(20)                  # fit_one_line shrinks it again if the line is long
                    for r in p.runs[1:]:
                        r._r.getparent().remove(r._r)
    print(f"reworded {len(REWORD) - len(left)} take-home lines; not found: {list(left) or 'none'}")


def walk(shapes):
    """Every paragraph of text in `shapes`, inside groups and tables too."""
    for sh in shapes:
        if sh.shape_type == 6:
            yield from walk(sh.shapes)
        elif sh.has_text_frame:
            yield from sh.text_frame.paragraphs
        elif getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for c in row.cells:
                    yield from c.text_frame.paragraphs


def reface(prs):
    """Apply REFACE: long keys replace part of a run, one-word keys only a whole run; report any count that is off."""
    seen = dict.fromkeys(REFACE, 0)
    for s in prs.slides:
        for p in walk(s.shapes):
            for r in p.runs:
                for a, (b, _) in REFACE.items():
                    if (r.text.strip() == a) if " " not in a else (a in r.text):
                        r.text = r.text.replace(a, b)
                        seen[a] += 1
                        break
    off = {a: (seen[a], n) for a, (_, n) in REFACE.items() if seen[a] != n}
    print(f"labels reworded: {sum(seen.values())}; count off (found, expected): {off or 'none'}")


def renote(prs):
    """Apply RENOTE to every speaker note."""
    n = 0
    for s in prs.slides:
        if not s.has_notes_slide:
            continue
        for par in s.notes_slide.notes_text_frame.paragraphs:
            for r in par.runs:
                t = r.text
                for a, b in RENOTE.items():
                    t = t.replace(a, b)
                if t != r.text:
                    r.text, n = t, n + 1
    print(f"notes corrected (lookup table -> 2D FFT): {n} lines")


def fit_one_line(sh, max_in):
    """Scale a one-line text box's font (20 pt, not under 18) so the line keeps spare width: PowerPoint for Mac
    wraps earlier than Arial metrics predict. Returns 1 if it changed the size."""
    from PIL import ImageFont
    from pptx.util import Pt
    runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
    base = max((r.font.size.pt for r in runs if r.font.size is not None), default=20.0)
    width = 0.0
    for r in runs:
        size = r.font.size.pt if r.font.size is not None else base
        bold = "Bold" if r.font.bold else ""
        f = ImageFont.truetype(f"/System/Library/Fonts/Supplemental/Arial{' ' + bold if bold else ''}.ttf", 200)
        width += f.getlength(r.text) / 200 * size / 72
    if width <= max_in:
        return 0
    scale = max(max_in / width, 18.0 / base)
    for r in runs:
        size = r.font.size.pt if r.font.size is not None else base
        r.font.size = Pt(round(size * scale * 2) / 2 if size * scale >= 18 else 18)
    if width * scale > 12.0:
        print(f"still {width * scale:.1f} in wide, may wrap: {sh.text_frame.text}")
    return 1


def align_take_homes(prs):
    """Put every one-line take-home in the same box: top 6.24 in, height 0.56 in, same bullet edge (CONVENTIONS.md)."""
    E = 914400
    moved, two, fitted = 0, [], 0
    for i, sl in enumerate(prs.slides, 1):
        cands = [sh for sh in sl.shapes
                 if sh.has_text_frame and sh.top is not None and 5.7 * E < sh.top < 6.7 * E
                 and sh.text_frame.text.strip() and sh.width > 6 * E]
        if not cands:
            continue
        sh = max(cands, key=lambda x: x.top)
        if len([p for p in sh.text_frame.paragraphs if p.text.strip()]) > 1:
            two.append(i)
            continue
        fitted += fit_one_line(sh, 11.5)
        sh.top, sh.height = int(6.24 * E), int(0.56 * E)
        body = sh.text_frame._txBody.bodyPr
        body.set("anchor", "ctr")
        if sh.left < E:
            sh.left, sh.width = int(0.35 * E), int(12.6 * E)
            body.set("lIns", "45720")
        moved += 1
    print(f"take-homes aligned: {moved}; with two lines, not moved: {two or 'none'}; set smaller to fit: {fitted}")


def backup_index(prs):
    """List the backup slides on the "Backup Slides" divider, each title a link to its slide (from v17)."""
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt
    slides = list(prs.slides)
    k = next(i for i, sl in enumerate(slides)
             if sl.shapes.title is not None and sl.shapes.title.text_frame.text.strip() == "Backup Slides")
    div, backups = slides[k], slides[k + 1:]
    if len(backups) > 20:
        raise SystemExit(f"backup index holds 20 slides, got {len(backups)}")
    rows = (len(backups) + 1) // 2
    step = min(0.46, 4.6 / max(rows, 1))
    for j, sl in enumerate(backups):
        t = " ".join(sl.shapes.title.text_frame.text.split()) if sl.shapes.title is not None else f"Backup {j + 1}"
        col, row = divmod(j, rows)
        box = div.shapes.add_textbox(Inches(0.55 + 6.3 * col), Inches(1.30 + step * row), Inches(6.2), Inches(0.42))
        box.name = f"Backup link {j + 1}"
        tf = box.text_frame
        tf.word_wrap = False
        para = tf.paragraphs[0]
        for txt, bold, color in ((f"B{j + 1:02d}   ", True, RGBColor(0x8C, 0x15, 0x15)), (t, False, RGBColor(0, 0, 0))):
            r = para.add_run()
            r.text = txt
            r.font.size, r.font.bold, r.font.name = Pt(16), bold, "Arial"
            r.font.color.rgb = color
        box.click_action.target_slide = sl
        if sl.shapes.title is not None:
            sl.shapes.title.click_action.target_slide = div   # click a backup title to return to the index
    note = div.shapes.add_textbox(Inches(0.55), Inches(0.92), Inches(12.0), Inches(0.36))
    note.name = "Backup index note"
    r = note.text_frame.paragraphs[0].add_run()
    r.text = "Click a title to jump to it"
    r.font.size, r.font.name = Pt(16), "Arial"
    r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    print(f"backup index: {len(backups)} links")


def powerpoint_checks(path):
    """Problems PowerPoint for Mac shows and our renders do not (v07 check, CONVENTIONS.md)."""
    import re
    import zipfile
    from pptx import Presentation as P
    bad_math = []
    with zipfile.ZipFile(path) as z:
        names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                       key=lambda n: int(re.findall(r"\d+", n)[-1]))
        for n in names:
            if re.search("[\U0001D400-\U0001D7FF]", z.read(n).decode("utf8")):
                bad_math.append(n.split("/")[-1])
    low, small = [], []
    for i, sl in enumerate(P(path).slides, 1):
        for sh in sl.shapes:
            if sh.top is None or sh.height is None:
                continue
            if (sh.top + sh.height) / 914400 > 6.85 and sh.has_text_frame and sh.text_frame.text.strip():
                low.append((i, sh.name, round((sh.top + sh.height) / 914400, 2)))
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size is not None and r.font.size.pt < 10 and r.text.strip():
                            small.append((i, sh.name, r.font.size.pt))
                            break
    print(f"math italic codepoints (dropped by PowerPoint for Mac): {bad_math or 'none'}")
    print(f"text boxes ending below 6.85 in (logo at 6.97 in): {low or 'none'}")
    print(f"runs under 10 pt: {sorted(set(small)) or 'none'}")


if __name__ == "__main__":
    main()
