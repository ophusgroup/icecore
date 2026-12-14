"""Build the physics ladder slides as a standalone piece for the CZI digital twin talk.

    /Users/cophus/miniconda3/bin/python3 build_physics_ladder.py

Starts from a copy of the talk deck (v02) so the theme and layouts match, keeps only the
physics slides (main slides 7 and 8 and the backup slides 19 to 22, titles unchanged),
and adds native vector sketches, the figures in Talks/2026_CZI_cryoET/physics_ladder/
(fig_*.py in this folder) and speaker notes. The main deck is never modified.
"""
import copy
import json
from pathlib import Path

from pptx import Presentation

import pptx_helpers as H
from pptx_helpers import B, E, M, pic, rect, seg, text, poly, notes, fill_grad

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
FIG = TALK / "physics_ladder"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
OUT = TALK / "20261215_CZI_cryoET_physics_ladder_v01.pptx"
KEEP = [7, 8, 19, 20, 21, 22]
RUNG = {1: "257DE0", 2: "F47230", 3: "00B894", 4: "191919", 5: "6A4CE2"}
GRAY, GRAY2, BLACK = "595959", "8C8C8C", "000000"

LS = json.loads((FIG / "ladder_summary.json").read_text())
CS = json.loads((FIG / "convergence_summary.json").read_text())
BS = json.loads((FIG / "backup_summary.json").read_text())
STANDIN = LS["tag"].startswith("standin")

prs = Presentation(str(SRC))
ids = prs.slides._sldIdLst
for i, sid in reversed(list(enumerate(list(ids)))):
    if i + 1 not in KEEP:
        prs.part.drop_rel(sid.rId)
        ids.remove(sid)
slides = list(prs.slides)
s7, s8, b1, b2, b3, b4 = slides


def duplicate_after(src):
    """Copy a slide that holds only placeholders (no pictures) and put the copy right after it."""
    new = prs.slides.add_slide(src.slide_layout)
    # add_slide names the part slide{count + 1}.xml, which can clash with a kept slide of the deck
    new.part.partname = prs.part.package.next_partname("/ppt/slides/slide%d.xml")
    tree = new.shapes._spTree
    for el in list(tree)[2:]:
        tree.remove(el)
    for el in list(src.shapes._spTree)[2:]:
        tree.append(copy.deepcopy(el))
    lst = prs.slides._sldIdLst
    sid = lst[-1]
    lst.remove(sid)
    lst.insert(list(lst).index(next(i for i in lst if prs.slides.get(int(i.get("id"))) is src)) + 1, sid)
    return new


s7b = duplicate_after(s7)


def secs(v):
    return f"{v:.1f} s" if v < 10 else f"{v:.0f} s"


def provenance():
    if STANDIN:
        return f"Stand-in scene, {LS['footprint']:g} Å field, {LS['n']}² pixels of {LS['pixel']:g} Å, 2.5 Å slices"
    return f"cell1000 scene, {LS['footprint']:g} Å field, {LS['n']}² pixels of {LS['pixel']:g} Å, 2.5 Å slices"


# ====================================================================== slide 7: the ladder
def beam(s, bx, bw, y0, y1, tag):
    for f in (0.2, 0.5, 0.8):
        seg(s, bx + f * bw, y0, bx + f * bw, y1, GRAY, 1.25, f"{tag} beam", arrows="tailEnd")


def lamella(s, bx, by, bw, bh, tag, line=H.ICE_LINE):
    return rect(s, bx, by, bw, bh, f"{tag} lamella", fill=H.ICE, line=line, lw=0.75)


def slices(s, bx, by, bw, bh, k, tag, color=GRAY2):
    ys = [by + bh * (j + 1) / (k + 1) for j in range(k)]
    for j, y in enumerate(ys):
        seg(s, bx, y, bx + bw, y, color, 0.75, f"{tag} slice {j}", dash="dash")
    return ys


def rung_sketch(s, i, x0, w):
    bw, bh = 1.5, 1.15
    bx, by = x0 + (w - bw) / 2, 1.5
    tag = f"rung{i}"
    beam(s, bx, bw, 1.12, 1.45, tag)
    lamella(s, bx, by, bw, bh, tag)
    mid = by + bh / 2
    if i in (1, 2):
        # every atom's potential collapsed onto the mid-plane
        for xf in (0.12, 0.88):
            seg(s, bx + xf * bw, by + 0.08, bx + xf * bw, mid - 0.1, GRAY2, 1.0, f"{tag} squash top", arrows="tailEnd")
            seg(s, bx + xf * bw, by + bh - 0.08, bx + xf * bw, mid + 0.1, GRAY2, 1.0, f"{tag} squash bottom", arrows="tailEnd")
        seg(s, bx + 0.02, mid, bx + bw - 0.02, mid, RUNG[i], 3.0, f"{tag} plane")
        eq = M("1 + ", ("i", "i"), ("σV", "i"), size=15, align="c") if i == 1 else \
            M("exp(", ("iσV", "i"), ")", size=15, align="c")
        text(s, bx + 0.2, mid - 0.37, bw - 0.4, 0.3, eq, align="c", name=f"{tag} transmission")
    elif i == 3:
        ys = slices(s, bx, by, bw, bh, 4, tag, color=RUNG[3])
        for j, y in enumerate(ys):
            xs = bx + 0.25 + 0.3 * j
            seg(s, xs, y, xs + 0.1 + 0.07 * (3 - j), by + bh, RUNG[3], 1.5, f"{tag} single ray {j}")
    else:
        ys = slices(s, bx, by, bw, bh, 6, tag)
        if i == 5:
            # the zero-loss wave loses intensity with depth: bands of falling opacity
            for j, a in enumerate((0.5, 0.36, 0.24, 0.14, 0.07)):
                rect(s, bx + 0.1, by + j * bh / 5, bw - 0.2, bh / 5, f"{tag} zero-loss band {j}", fill=RUNG[5], alpha=a)
            seg(s, bx + 0.95, ys[1], bx + bw + 0.22, by + bh - 0.05, RUNG[5], 1.5, f"{tag} loss ray", dash="sysDash")
            text(s, bx + bw + 0.08, by + bh - 0.42, 0.4, 0.3, M(("ΔE", "i"), size=14), name=f"{tag} loss label")
        # a path that scatters at more than one slice
        x_a, x_b, x_c = bx + 0.42, bx + 0.72, bx + 0.5
        poly(s, [(x_a, by), (x_a, ys[1]), (x_b, ys[3]), (x_c, by + bh)], f"{tag} plural path", closed=False,
             line=RUNG[4], lw=1.6)


labels = {
    1: ("Weak phase projection", "linear in V, one plane, one CTF"),
    2: ("Strong phase projection", "full phase, one plane, one CTF"),
    3: ("Single scattering", "one event, CTF for each depth"),
    4: ("Multislice", "all elastic paths, the reference"),
    5: ("Inelastic multislice", "plus zero-loss attenuation"),
}
def ladder_slide(s7, panel):
    x_start, w_panel = 0.3, 2.55
    for i in range(1, 6):
        x0 = x_start + (i - 1) * w_panel
        rung_sketch(s7, i, x0, w_panel)
        name, assume = labels[i]
        text(s7, x0, 2.72, w_panel, 0.28, name, size=15, bold=True, color=RUNG[i], align="c", name=f"rung{i} name")
        text(s7, x0, 3.0, w_panel, 0.26, assume, size=13, align="c", name=f"rung{i} assumption")
        text(s7, x0, 3.25, w_panel, 0.24, f"{secs(LS['wall_s'][str(i)])} for 800 nm", size=12, color=GRAY,
             align="c", name=f"rung{i} cost")
    pic(s7, FIG / panel, (0.25, 3.55, 5.75, 3.5), "Images by rung", halign="l", valign="t")
    pic(s7, FIG / "ladder_error.png", (5.55, 3.6, 7.55, 3.42), "Error vs thickness", halign="r")
    text(s7, 5.6, 7.04, 7.5, 0.26, "Error is relative to multislice, our best model, not to experiment",
         size=14, color=BLACK, align="c", name="Error note")
    text(s7, 5.6, 7.29, 7.5, 0.2, provenance(), size=10, color=GRAY, align="c", name="Provenance")


LK = json.loads((FIG / "inelastic_leak.json").read_text())


def num(x):
    """N_max for speech: two significant figures, with thousands separators."""
    import math
    k = math.floor(math.log10(x)) - 1
    v = round(x, -k)
    return f"{v:,.0f}" if v >= 10 else f"{v:.1f}"


def floor1(x):
    """Round down to one significant figure, for "above" statements."""
    import math
    p = 10 ** math.floor(math.log10(x))
    return f"{math.floor(x / p) * p:,.0f}"


def nmax(ratios):
    return [1 / r for r in ratios]


def crossing(ts, vs, level):
    """Thickness where a rising curve crosses level, by log-log interpolation."""
    import math
    for (t0, v0), (t1, v1) in zip(zip(ts, vs), zip(ts[1:], vs[1:])):
        if v0 < level <= v1:
            f = math.log(level / v0) / math.log(v1 / v0)
            return t0 * (t1 / t0) ** f
    return None


import math
inel_max = max(max(LS[f"ratio_{b}"]["5"]) for b in ("20A", "4A"))
LN = nmax(LK["ratio_4A"])
leak_note = (
    "The purple dashed curve is a different comparison, and an estimate. Our inelastic model removes every electron "
    "that lost more than 7.5 eV, which is what a 15 eV slit does; the 395 nm mean free path was measured that way. "
    "A 20 eV slit also passes losses from 7.5 to 10 eV. Rice et al. measured 435 nm with the 20 eV slit, so these "
    f"losses happen once every {LK['lambda_leak_nm'] / 1000:.1f} µm. At 800 nm they add "
    f"{100 * LK['leak_fraction_of_zl'][-1]:.0f}% to the zero-loss image, slightly defocused and blurred by the "
    f"inelastic scattering angle. Near 4 Å this gives N_max of {num(LN[0])} at 25 nm, {num(LN[2])} at 100 nm and "
    f"{num(LN[-1])} at 800 nm. A tomogram never sees it, but a large average from a thick lamella would.\n\n")
ladder_slide(s7, "ladder_images.png")
ladder_slide(s7b, "ladder_diff.png")
r4 = LS["ratio_4A"]
min20 = min(nmax(LS['ratio_20A']['1'] + LS['ratio_20A']['2'] + LS['ratio_20A']['3']))
i200 = [round(t) for t in LK['thickness_nm']].index(200)          # ladder thicknesses, same tag as LS
notes(s7, (
    "Each rung adds one piece of physics. The weak and strong phase projections put the whole lamella in one plane "
    "with one CTF. Single scattering keeps each slab at its own depth, so it has the right depth of field but no "
    "multiple scattering. Multislice keeps every elastic path and is our reference. The inelastic rung adds the "
    "zero-loss attenuation of an energy filter that removes every loss above 7.5 eV.\n\n"
    "The plot shows N_max for each rung: the counting noise of one 3 e/Å² tilt divided by the power of its error "
    "against multislice, in a band near 20 Å and a band near 4 Å. N_max is how many images or particles we can "
    "average before the model error shows. This error is relative to our best model, not to experiment. A tomogram "
    "near 20 Å needs N_max of at least 1, the dashed line. A subtomogram average near 4 Å needs N_max at least as "
    "large as the number of particles. We use counting noise only, which is conservative: solvent and crowding add "
    "noise and raise N_max.\n\n"
    f"Near 20 Å every approximate rung keeps N_max above {min20:.1f} up to 800 nm, "
    + ("so for a single tomogram even the weak phase projection does the job here. " if min20 >= 1 else
       "so in the thickest lamellae even a single tomogram sees the error of the approximate rungs. ")
    + "The three approximate "
    "rungs are close to each other, so this error comes from multiple scattering rather than depth of field.\n\n"
    f"Near 4 Å the projections fall to N_max of {nmax(r4['1'])[i200]:.1f} and {nmax(r4['2'])[i200]:.1f} at 200 nm, "
    "because they have no depth of field. Single "
    f"scattering stays at {num(min(nmax(r4['3'])))} or more. For subtomogram averaging none of the approximate rungs "
    f"goes far: single scattering allows about {num(nmax(r4['3'])[0])} particles at 25 nm and fewer in thicker "
    "lamellae. This is the error of the whole field, so N_max for one particle can only be higher.\n\n"
    + leak_note +
    f"The inelastic attenuation itself barely changes the contrast image, N_max above {floor1(1 / inel_max)}. "
    "It costs dose, not contrast.\n\n"
    + ("NUMBERS ARE FROM THE 256 Å STAND-IN SCENE, NOT THE cell1000 BENCHMARK. " if STANDIN else "")
    + "The images are at 3 µm underfocus, with defocus measured at the lamella mid-plane, Cs 2.7 mm and a 10 mrad "
    "aperture. They have no counting noise and are low-pass filtered at about 7 Å for display. "
    + f"Wall times: one 800 nm image, {LS['n']}² pixels, Apple M3 Max GPU."))

notes(s7b, (
    "Same plot, but now the images show where the error is. Each panel is the image of one model minus the "
    "multislice image, on the scale of the multislice image in that row: white is no error, and full red or blue "
    "is an error as large as the image contrast.\n\n"
    "At 25 nm every model is close. At 200 nm the projections are wrong in the fine detail, because they have no "
    "depth of field, while the single scattering error is coarser. At 800 nm all three are wrong by as "
    "much as the image itself.\n\n"
    "The last column is the image through a 20 eV slit minus our inelastic model, an estimate. It is almost white: "
    f"at 800 nm the leaked electrons add {100 * LK['leak_fraction_of_zl'][-1]:.0f}% to the image, but their image is "
    "close to the zero-loss one.\n\n"
    + ("Stand-in scene numbers. " if STANDIN else "")
    + "Images at 3 µm underfocus, with defocus measured at the lamella mid-plane, no counting noise, low-pass "
    "filtered at about 7 Å for display."))

# ====================================================================== slide 8: convergence
bx, by, bw, bh = 0.85, 1.95, 2.6, 3.0
beam(s8, bx, bw, 1.45, 1.85, "conv")
lamella(s8, bx, by, bw, bh, "conv")
blob = rect(s8, bx + 0.75, by + bh / 2 - 0.3, 1.1, 0.6, "conv protein", fill="A6A6A6", kind="oval")
ys = slices(s8, bx, by, bw, bh, 9, "conv")
# slice thickness dimension
xd = bx + bw + 0.18
seg(s8, xd, ys[0], xd, ys[1], BLACK, 1.0, "dz arrow", arrows="both")
text(s8, xd + 0.08, (ys[0] + ys[1]) / 2 - 0.17, 0.5, 0.34, M(("Δz", "i"), size=18), name="dz label")
# pixel ticks under the lamella
nt = 13
for j in range(nt + 1):
    x = bx + bw * j / nt
    seg(s8, x, by + bh, x, by + bh + 0.1, GRAY, 0.75, f"pixel tick {j}")
seg(s8, bx + bw * 6 / nt, by + bh + 0.2, bx + bw * 7 / nt, by + bh + 0.2, BLACK, 1.0, "dx arrow", arrows="both")
text(s8, bx + bw * 6.5 / nt - 0.3, by + bh + 0.26, 0.6, 0.34, M(("Δx", "i"), size=18, align="c"), align="c",
     name="dx label")
text(s8, 0.35, 5.62, 3.6, 0.6, ["64 Å column of water", "with ubiquitin at the mid-plane"], size=14,
     color=GRAY, align="c", name="Test column")
pic(s8, FIG / "convergence.png", (4.3, 1.25, 8.85, 4.3), "Convergence plots", halign="r")


def cross(table, key, band, level):
    """First thickness (nm) at which the error reaches level, or None."""
    th = [x / 10 for x in CS["thickness_A"]]
    for t, v in zip(th, table[key][band]):
        if v >= level:
            return t
    return None


N_slice = 1 / max(max(v) for v in CS["slice"]["2.5"].values())
N_pix = 1 / max(max(v) for v in CS["pixel"]["0.25"].values())
N_pix25 = 1 / max(v[0] for v in CS["pixel"]["0.25"].values())
N_pix8 = 1 / max(max(v) for v in CS["pixel"]["0.125"].values())
NMAX = [{"text": "N"}, {"text": "max", "sub": True}]
text(s8, 4.6, 5.75, 8.4, 1.3, [
    B("Reference: 0.625 Å slices and 0.05 Å pixels"),
    B("2.5 Å slices: ", *NMAX, f" above {floor1(N_slice)} up to 800 nm"),
    B("0.25 Å pixels: ", *NMAX, f" above {floor1(N_pix)} up to 800 nm"),
], size=18, name="Convergence bullets")
notes(s8, (
    "We test the numerical settings of the multislice reference on a 64 Å column of water with ubiquitin. "
    "The reference uses 0.625 Å slices and 0.05 Å pixels. N_max is defined as on the previous slide: the counting "
    "noise of one 3 e/Å² tilt divided by the power of the contrast difference in a band near 20 Å or near 4 Å.\n\n"
    f"With 2.5 Å slices N_max stays above {floor1(N_slice)} at every thickness, so the slices are not a concern. "
    f"With 0.25 Å pixels N_max is above {floor1(N_pix25)} at 25 nm and above {floor1(N_pix)} at 800 nm: fine for "
    "a tomogram, and for averages of a few hundred particles even in thick lamellae. Pixels of 0.125 Å keep N_max "
    f"above {floor1(N_pix8)} up to 800 nm and cost six times more per slice. In these tests the pixel error stays a "
    "hundred times or more below the error of the best approximate rung, so it does not change the ladder. The "
    "band-limit absorptive term is what lets us use 0.25 Å pixels at all: it turns electrons scattered beyond the "
    "grid's band limit into an absorption, so the transmission stays right.\n\n"
    "The cost of a slice grows quickly as pixels shrink: 0.033 s per slice at 0.25 Å and 0.95 s at 0.0625 Å for a "
    "1024 Å field, measured on an Apple M3 Max GPU. Halving the slice thickness doubles the number of slices. "
    "The benchmark uses 0.244 Å pixels (4096² over 1000 Å) and 2.5 Å slices."))

# ====================================================================== backups
def backup(s, eqs, bullets, fig, cite=None, note=None, fig_w=8.6):
    text(s, 0.55, 1.3, 6.2, 1.9, eqs, name="Equations", line_spacing=1.3)
    text(s, 6.9, 1.3, 6.2, 1.9, bullets, size=18, name="Bullets")
    pic(s, FIG / fig, (0.4, 3.35, 12.5, 3.65), "Failure mode figure")
    if cite:
        text(s, 1.67, 7.12, 10.0, 0.3, cite, size=14, align="c", name="Citation")
    if note:
        notes(s, note)


wp = BS["weak_phase"]["rms_phase_rad"]
backup(b1, [
    M(("ψ", "i"), "(", ("r", "i"), ") ≈ 1 + ", ("iσV", "i"), ("p", "sub"), "(", ("r", "i"), ")"),
    M(("I", "i"), "(", ("q", "i"), ") = ", ("δ", "i"), "(", ("q", "i"), ") + 2", ("σV", "i"), ("p", "sub"), "(", ("q", "i"),
      ") ", ("A", "i"), "(", ("q", "i"), ") sin ", ("χ", "i"), "(", ("q", "i"), ")"),
], [
    B("Linear in the projected potential"),
    B("One plane and one CTF for the lamella"),
    B(f"rms phase: {wp[3]:.2f} rad at 200 nm, {wp[5]:.2f} at 800 nm"),
], "backup_weak_phase.png", note=(
    "The weak phase approximation keeps only the first-order term of the transmission function, so the image is "
    "linear in the projected potential and one CTF applies to the whole lamella. Left: the rms phase of the projected "
    "potential inside the 10 mrad aperture grows about as the square root of thickness, "
    f"from {wp[0]:.2f} rad at 25 nm to {wp[5]:.2f} rad at 800 nm, so the phase is not weak in thick lamellae. Right: "
    "N_max for the difference between the weak and strong phase images. "
    + ("Stand-in scene numbers." if STANDIN else "")))

fz = BS["strong_phase"]["first_zero_nm"]
backup(b2, [
    M(("ψ", "i"), "(", ("r", "i"), ") = exp[", ("iσV", "i"), ("p", "sub"), "(", ("r", "i"), ") − ", ("μ", "i"),
      ("p", "sub"), "(", ("r", "i"), ")/2]"),
    M(("I", "i"), "(", ("r", "i"), ") = |", ("F", "i"), ("−1", "sup"), "[", ("ψ", "i"), "(", ("q", "i"), ") ",
      ("A", "i"), "(", ("q", "i"), ") ", ("e", "i"), ("−iχ(q)", "isup"), "]|", ("2", "sup")),
], [
    B("Full phase grating with absorption"),
    B("All scattering in one plane at one defocus"),
    B(f"Depth averaging zeroes 4 Å at {fz['4A']:.0f} nm"),
], "backup_strong_phase.png", fig_w=7.0, note=(
    "The strong phase approximation keeps the full phase grating of the projected potential, with the absorptive "
    "term, but it still puts all scattering in one plane. Scatterers spread evenly through a lamella of thickness t "
    "see defocus values spread over t, which multiplies the CTF by sinc(λq²t/2). The projection leaves this "
    f"envelope out. Its first zero at 4 Å is at {fz['4A']:.0f} nm and at 20 Å it is at {fz['20A'] / 1000:.1f} µm. "
    "The single scattering rung puts each slab at its own defocus and fixes this."))

ms = BS["multislice"]
AP = json.loads((FIG / "aperture_loss_vs_angle.json").read_text())   # aperture_loss_vs_angle.py
backup(b3, [
    M(("ψ", "i"), ("n", "sub"), ("+1", "subr"), "(", ("r", "i"), ") = ", ("p", "i"), ("Δz", "sub"), "(", ("r", "i"),
      ") ⊗ [", ("t", "i"), ("n", "sub"), "(", ("r", "i"), ") ", ("ψ", "i"), ("n", "sub"), "(", ("r", "i"), ")]"),
    M(("t", "i"), ("n", "sub"), " = exp[", ("iσV", "i"), ("n", "sub"), "(", ("r", "i"), ")],   ", ("p", "i"),
      ("Δz", "sub"), "(", ("q", "i"), ") = exp(−", ("iπλq", "i"), ("2", "sup"), ("Δz", "i"), ")"),
], [
    B("All elastic paths, forward scattering only"),
    B(f"Calculated elastic mean free path: {10 * round(ms['mfp_elastic_nm'] / 10):.0f} nm"),
    B(f"At 400 nm, {100 * ms['p2plus_inside_400nm']:.0f}% scatter twice inside 10 mrad"),
], "backup_multislice.png", note=(
    "Multislice alternates transmission through thin slices with Fresnel propagation between them, so it keeps every "
    "elastic path, including electrons that scatter more than once. It assumes forward scattering and no energy loss.\n\n"
    f"We calculated the elastic mean free path of ice at 300 kV from first-Born cross-sections of the scene's water, "
    f"including interference between neighboring molecules: {ms['mfp_elastic_nm']:.0f} nm at {ms['density_g_cm3']} g/cm³, the density of our model "
    f"({ms['mfp_beyond_10mrad_nm']:.0f} nm for scattering outside 10 mrad, {ms['mfp_inside_10mrad_nm']:.0f} nm inside). "
    f"Independent atoms give {ms['mfp_elastic_independent_nm']:.0f} nm. These are our calculations, not measurements; we found no published measurement "
    "of the total elastic mean free path of vitreous ice at 300 kV. At 400 nm, "
    f"{100 * ms['p2plus_all_400nm']:.0f}% of electrons scatter elastically more than once, "
    f"but only {100 * ms['p2plus_inside_400nm']:.0f}% do so inside the 10 mrad aperture.\n\n"
    "How does this compare with experiment? Rice et al. measured an attenuation length of 322 nm on a Krios with a 20 eV "
    "slit and a 100 µm objective aperture. Their inelastic mean free path with the same slit, 435 nm, combined with "
    f"our loss outside the aperture gives 322 nm if the aperture is near {AP['theta_mrad_for_322_with_L_in_435']:.0f} "
    f"mrad, or {AP['theta_mrad_for_322_with_L_in_465']:.1f} to {AP['theta_mrad_for_322_with_L_in_405']:.1f} mrad "
    "within their uncertainty. This is consistent, but not confirmed: Rice does not state the aperture angle, and "
    f"their number without a filter, from another microscope, would need about "
    f"{AP['theta_mrad_for_unfiltered_3329']:.0f} mrad."))

inl = BS["inelastic"]
backup(b4, [
    M(("t", "i"), ("n", "sub"), "(", ("r", "i"), ") = exp[", ("iσV", "i"), ("n", "sub"), "(", ("r", "i"), ") − ",
      ("μ", "i"), ("n", "sub"), "(", ("r", "i"), ") ", ("Δz", "i"), "/2]"),
    M(("L", "i"), ("in", "subr"), " = 395 nm in vitreous ice at 300 kV", size=20),
], [
    B("Removes losses above 7.5 eV, as a 15 eV slit does"),
    B(f"Counting noise of one tilt: {inl['noise_penalty_800nm']:.1f}× higher at 800 nm"),
    B("A 20 eV slit also passes 7.5 to 10 eV losses"),
], "backup_inelastic.png",
    cite="WJ Rice et al., J. Struct. Biol. 204, 38 (2018)",
    note=(
    "The inelastic rung adds a zero-loss attenuation to every slice. The cross-section of each atom scales as Z^0.5 and "
    "is set so that pure ice gives an inelastic mean free path of 395 nm, the value Rice et al. measured at 300 kV with "
    "a 15 eV slit. The loss is delocalized over about 10 Å, which is an "
    "assumption. The filter removes every electron that lost more than 7.5 eV.\n\n"
    f"Because the attenuation is nearly uniform, the contrast image barely changes: N_max above {floor1(1 / inel_max)}. "
    f"What changes is the dose: at 800 nm only {100 * inl['I5'][-1]:.1f}% of the beam reaches the zero-loss image inside the "
    f"aperture, against {100 * inl['I4'][-1]:.0f}% without inelastic scattering, so the power of the counting noise "
    f"of one tilt is {inl['noise_penalty_800nm']:.1f} times higher.\n\n"
    "The right plot is an estimate of where the model fails. A 20 eV slit passes losses from 7.5 to 10 eV, which our "
    f"model removes. From the two slits of Rice et al. these happen once every {LK['lambda_leak_nm'] / 1000:.1f} µm. "
    "We add their image to the zero-loss image: the same exit wave, with the chromatic defocus of the loss "
    "(Cc = 2.7 mm, about 0.1 µm) and blurred by the inelastic scattering angle (a Lorentzian with a 5 mrad cutoff, "
    "averaged over the depth of the event). Near 4 Å N_max falls from "
    f"{num(LN[0])} at 25 nm to {num(LN[-1])} at 800 nm: far above 1, so a tomogram does not see it, but a large "
    "average from a thick lamella would. The cutoff and the sign of the defocus change it by less than 25%; "
    "the leak rate comes from the difference of two measured mean free paths, and the error scales as its square. "
    f"Without an energy filter this model does not apply: at 800 nm, {100 * (1 - inl['I5'][-1] / inl['I4'][-1]):.0f}% of "
    "the electrons inside the aperture have lost energy."))

prs.save(str(OUT))
print("wrote", OUT)
