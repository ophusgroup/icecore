"""Assemble the talk deck from the slide pieces built by the topic sessions.

    python3 assemble.py            # writes 20261215_CZI_cryoET_DigitalTwin_v03.pptx next to v02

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
OUT = TALK / "20261215_CZI_cryoET_DigitalTwin_v07.pptx"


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
    (("recommend", 4, "Benchmark: Shot Noise and Pass Line"), ""),
    (("recommend", 3, "Benchmark: Scoring Each Model"), ""),
    # Noise
    (("hero", 2, "Example Benchmark: Noise on a Ribosome"), ""),
    (("hero", 3, "Example Benchmark: Noise on a Proteasome"), ""),
    (("noise", 1, "Noise: Poisson, Solvent, and Crowding"), ""),
    # Forward model numerics
    (("ladder", 2, "Physics: From Projection to Multislice"), ""),
    (("ladder", 3, "Physics: Slice and Pixel Size Convergence"), ""),
    (("potential", 1, "Sample: Atomic Potentials and Pixel Size"), ""),
    (("potential", 4, "Physics: Coarse Pixels, Absorbed Electrons"), ""),
    # Sample model
    (("potential", 5, "Sample: Atomic Potentials, Lookup Table or Integration"), ""),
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
    (("tilt", 2, "Sample: Scan and Tilt Geometry", ("beam", 4)), ""),
    (("beam", 5, "Detection: Detector Response Function"), ""),
    (("motion", 2, "Sample: Charging"), ""),
    (("motion", 3, "Detection: Dose Fractionation"), ""),
]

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
