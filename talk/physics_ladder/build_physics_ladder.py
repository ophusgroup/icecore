"""Build the physics ladder slides as a standalone piece for the CZI digital twin talk.

    /Users/cophus/miniconda3/bin/python3 build_physics_ladder.py

Starts from a copy of the talk deck (v02) so the theme and layouts match, keeps only the
physics slides (main slides 7 and 8 and the backup slides 19 to 22, titles unchanged),
and adds native vector sketches, native equations (pptx_math.py), the figures in
Talks/2026_CZI_cryoET/physics_ladder/ (fig_*.py in this folder) and speaker notes.
The main deck is never modified. Names, bands and the error axis follow talk/deck/CONVENTIONS.md;
the writing rules follow talk/deck/FEEDBACK.md (short note fragments, every chart says what it
shows and what to take from it, every symbol defined).
"""
import copy
import json
import math
from pathlib import Path

from pptx import Presentation

import pptx_helpers as H
from pptx_helpers import B, pic, rect, seg, text, poly, notes
from pptx_math import I, Sub, Sup, Eq, Tx, eq_box, WARN

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
FIG = TALK / "physics_ladder"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
OUT = TALK / "20261215_CZI_cryoET_physics_ladder_v01.pptx"
KEEP = [7, 8, 19, 20, 21, 22]
RUNG = {1: "257DE0", 2: "F47230", 3: "00B894", 4: "191919", 5: "6A4CE2"}
GRAY, GRAY2, BLACK = "595959", "8C8C8C", "000000"
BANDS = ("20A", "7A", "3A")
BAND_TXT = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}

LS = json.loads((FIG / "ladder_summary.json").read_text())
CS = json.loads((FIG / "convergence_summary.json").read_text())
BS = json.loads((FIG / "backup_summary.json").read_text())
LK = json.loads((FIG / "inelastic_leak.json").read_text())
AP = json.loads((FIG / "aperture_loss_vs_angle.json").read_text())
PASS = LS["pass"]
STANDIN = LS["tag"].startswith("standin")
assert LK["tag"] == LS["tag"], "inelastic_leak.json and ladder_summary.json come from different runs"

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


# ====================================================================== number formats
def wall(v):
    if v < 10:
        return f"{v:.1f} s"
    if v < 120:
        return f"{v:.0f} s"
    return f"{v / 60:.1f} min"


SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci_up(x):
    """Round up to one significant figure, as m × 10ⁿ, for 'below' statements."""
    e = math.floor(math.log10(x))
    m = math.ceil(round(x / 10 ** e, 6))
    if m == 10:
        m, e = 1, e + 1
    return f"{m} × 10{str(e).translate(SUP)}" if m != 1 else f"10{str(e).translate(SUP)}"


def sig2(x):
    return float(f"{x:.2g}")


def crossing(ts, vs, level):
    """Thickness where a rising curve first crosses level, by log-log interpolation."""
    for (t0, v0), (t1, v1) in zip(zip(ts, vs), zip(ts[1:], vs[1:])):
        if v0 < level <= v1:
            f = math.log(level / v0) / math.log(v1 / v0)
            return t0 * (t1 / t0) ** f
    return None


def bullets_note(*lines):
    return "\n".join("• " + ln for ln in lines)


TH = LS["thicknesses_nm"]
T_COST = f"{LS['thickness_nm']:g} nm"   # the image the quoted times are for
SEP = ",   "
RUN = ("256 Å stand-in scene" if STANDIN else "cell1000 benchmark, row (c)") + \
    f", {LS['footprint']:g} Å field, {LS['n']}² pixels of {LS['pixel']:.3g} Å, 2.5 Å slices"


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


SK_Y, SK_H = 1.45, 0.62   # rung sketch top and height
Y_NAME = SK_Y + SK_H + 0.04  # name, phase shift, assumption and time follow below it
TAKE_BOX = (0.25, 6.1, 12.85, 0.45)   # take-home, where the other slides of the deck have it


def take_home(s, line):
    text(s, *TAKE_BOX, [{"text": line, "bullet": True}], size=20, name="Take-home")


def rung_sketch(s, i, x0, w):
    bw, bh = 1.5, SK_H
    bx, by = x0 + (w - bw) / 2, SK_Y
    tag = f"rung{i}"
    beam(s, bx, bw, SK_Y - 0.21, SK_Y - 0.03, tag)
    lamella(s, bx, by, bw, bh, tag)
    mid = by + bh / 2
    if i in (1, 2):
        # every atom's potential collapsed onto the mid-plane
        for xf in (0.12, 0.88):
            seg(s, bx + xf * bw, by + 0.08, bx + xf * bw, mid - 0.1, GRAY2, 1.0, f"{tag} squash top", arrows="tailEnd")
            seg(s, bx + xf * bw, by + bh - 0.08, bx + xf * bw, mid + 0.1, GRAY2, 1.0, f"{tag} squash bottom", arrows="tailEnd")
        seg(s, bx + 0.02, mid, bx + bw - 0.02, mid, RUNG[i], 3.0, f"{tag} plane")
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
            eq_box(s, bx + bw + 0.08, by + bh - 0.38, 0.45, 0.3, [Eq("Δ", I("E"))], size=14, name=f"{tag} loss label")
        # a path that scatters at more than one slice
        x_a, x_b, x_c = bx + 0.42, bx + 0.72, bx + 0.5
        poly(s, [(x_a, by), (x_a, ys[1]), (x_b, ys[3]), (x_c, by + bh)], f"{tag} plural path", closed=False,
             line=RUNG[4], lw=1.6)


labels = {
    1: ("Weak phase projection", "one plane, one CTF"),
    2: ("Strong phase projection", "one plane, one CTF"),
    3: ("Single scattering", "one event, CTF for each depth"),
    4: ("Multislice", "slice by slice, the reference"),
    5: ("Absorptive multislice", "absorbs what the filter rejects"),
}
# the sample's phase shift as each rung writes it (σV in radians)
Vn, mun, pn = Sub(I("V"), I("n")), Sub(I("μ"), I("n")), Sub(I("p"), I("n"))
FORMULA = {
    1: Eq("1+", I("iσV")),
    2: Eq("exp(", I("iσV"), ")"),
    3: Eq("1+", I("iσ"), Sub("∑", I("n")), pn, "⊗", Vn),
    4: Eq("exp(", I("iσ"), Vn, ")"),
    5: Eq("exp(", I("iσ"), Vn, "−", mun, "Δ", I("z"), "/2)"),
}
# t_max of each rung against absorptive multislice, from forward's grid.json (as on the grid slides)
TMAX = {b: {int(r): v for r, v in LS[f"t_max_{b}"].items()} for b in BANDS}
fails = [TMAX[b][r][0] for b in BANDS for r in (1, 2, 3) if TMAX[b][r][1] != ">"]
if not fails:
    LADDER_TAKE = "Some approximation stays under 10% of the shot noise of one tilt at every thickness"
elif max(fails) <= TH[0] and all(TMAX[b][r][1] == "<" for b in BANDS for r in (1, 2, 3)):
    LADDER_TAKE = "Only multislice stays under 10% of the shot noise of one tilt, even at 25 nm"
else:
    LADDER_TAKE = f"Above {max(fails):.0f} nm, only multislice stays under 10% of the shot noise of one tilt"
HW = "M3 Max"   # the per-rung times: Apple M3 Max GPU, clean run (forward cost_mac)
assert LS["device"] == "mps", "per-rung times are no longer from the Mac: fix HW"


def ladder_slide(s, panel):
    x_start, w_panel = 0.3, 2.55
    eq_box(s, 0.3, 0.98, 12.75, 0.26, [[
        Eq(I("σ")), Tx(": interaction constant (" ), Eq(I("σV")), Tx(" in radians)" + SEP), Eq(I("V")),
        Tx(": projected potential" + SEP), Eq(I("n")), Tx(": slice" + SEP), Eq(pn), Tx(": propagation to the exit" + SEP),
        Eq(mun), Tx(": absorption" + SEP), Eq("Δ", I("z")), Tx(": slice thickness" + SEP), Eq("Δ", I("E")),
        Tx(": energy loss")]], size=12, align="c", name="Symbols")
    for i in range(1, 6):
        x0 = x_start + (i - 1) * w_panel
        rung_sketch(s, i, x0, w_panel)
        name, assume = labels[i]
        text(s, x0, Y_NAME, w_panel, 0.28, name, size=15, bold=True, color=RUNG[i], align="c", name=f"rung{i} name")
        eq_box(s, x0, Y_NAME + 0.29, w_panel, 0.28, [FORMULA[i]], size=14, align="c", name=f"rung{i} phase shift")
        text(s, x0, Y_NAME + 0.57, w_panel, 0.26, assume, size=13, align="c", name=f"rung{i} assumption")
        text(s, x0, Y_NAME + 0.81, w_panel, 0.24, f"{wall(LS['wall_s'][str(i)])} per {T_COST} image, {HW}", size=11, color=GRAY,
             align="c", name=f"rung{i} cost")
    y0 = Y_NAME + 1.1
    pic(s, FIG / panel, (0.25, y0, 4.6, 6.02 - y0), "Images by rung", halign="l", valign="t")
    text(s, 4.85, y0, 8.25, 0.28, "Error against absorptive multislice, over the shot noise of one 3 e/Å² tilt",
         size=14, align="c", name="Chart shows")
    pic(s, FIG / "ladder_error.png", (4.8, y0 + 0.3, 8.3, 6.02 - y0 - 0.3), "Error vs thickness", halign="c", valign="t")
    take_home(s, LADDER_TAKE)


ladder_slide(s7, "ladder_images.png")
ladder_slide(s7b, "ladder_diff.png")

inel_max = max(max(LS[f"ratio_{b}"]["4"]) for b in BANDS)   # multislice against absorptive multislice
leak_max = max(max(LK[f"ratio_{b}"]) for b in BANDS)
I4, I5 = LS["mean_I4"][-1], LS["mean_I5"][-1]
notes(s7, bullets_note(
    f"Run: {RUN}; 3 µm underfocus at the lamella mid-plane, Cs 2.7 mm, 10 mrad aperture"
    + (" (STAND-IN, not the benchmark)" if STANDIN else ""),
    "Error: power of (model − absorptive multislice) contrast in the band, over shot noise power of one 3 e/Å² tilt "
    "(zero-loss image), from forward's grid, so the crossings are the grid's thickness limits; pass line 10%, for an average of "
    "N particles 10%/N; full field, so one particle can only do better",
    f"Times: one {T_COST} image, {LS['n']}² pixels, from atoms already in memory, Apple M3 Max GPU, clean run "
    f"(forward {LS['cost_tag']}); the 800 nm Mac times are memory-bound",
    "Absorptive multislice (rung 5, the reference): multislice plus μₙ for losses a 15 eV slit removes; "
    "Lᵢₙ = 395 nm, Rice et al. 2018 (Krios, 300 kV, 15 eV slit, thickness from tomograms); per-atom loss ∝ √Z "
    "and 10 Å delocalization are assumptions, not fitted",
    f"Multislice (black): zero-loss beam {100 * I5:.1f}% at 800 nm against {100 * I4:.0f}% without energy losses, "
    f"but contrast changes by less than {sci_up(inel_max)} of shot noise: losses cost dose, not accuracy",
    f"Purple (estimate): a 20 eV slit also passes 7.5 to 10 eV losses, once per {LK['lambda_leak_nm'] / 1000:.1f} µm "
    "= 1/(1/395 − 1/435 nm), Rice 2018 at 15 and 20 eV; Cc 2.7 mm and 5 mrad angular cutoff assumed; "
    f"error below {sci_up(leak_max)} of shot noise",
))
notes(s7b, bullets_note(
    "Each panel: model image minus absorptive multislice image, ±3 rms of the absorptive multislice image in that "
    "row; white is no error",
    "Projections go wrong in fine detail first (3 Å side chains above "
    f"{min(TMAX['3A'][r][0] for r in (1, 2)):.0f} nm, no depth of field); "
    f"single scattering fails at coarser detail first (20 Å shape above {TMAX['20A'][3][0]:.0f} nm)",
    f"Last column: 20 eV slit minus absorptive multislice (a 15 eV slit by construction), an estimate; the leak adds "
    f"{100 * LK['leak_fraction_of_zl'][-1]:.0f}% intensity at 800 nm but almost the same image",
    "3 µm underfocus at the lamella mid-plane, no shot noise, low-pass about 7 Å for display",
))

# ====================================================================== slide 8: convergence
bx, by, bw, bh = 0.85, 1.75, 2.6, 2.45
beam(s8, bx, bw, 1.3, 1.68, "conv")
lamella(s8, bx, by, bw, bh, "conv")
rect(s8, bx + 0.75, by + bh / 2 - 0.3, 1.1, 0.6, "conv protein", fill="A6A6A6", kind="oval")
ys = slices(s8, bx, by, bw, bh, 9, "conv")
xd = bx + bw + 0.18
seg(s8, xd, ys[0], xd, ys[1], BLACK, 1.0, "dz arrow", arrows="both")
eq_box(s8, xd + 0.08, (ys[0] + ys[1]) / 2 - 0.17, 0.5, 0.34, [Eq("Δ", I("z"))], size=18, name="dz label")
nt = 13
for j in range(nt + 1):
    x = bx + bw * j / nt
    seg(s8, x, by + bh, x, by + bh + 0.1, GRAY, 0.75, f"pixel tick {j}")
seg(s8, bx + bw * 6 / nt, by + bh + 0.2, bx + bw * 7 / nt, by + bh + 0.2, BLACK, 1.0, "dx arrow", arrows="both")
eq_box(s8, bx + bw * 6.5 / nt - 0.3, by + bh + 0.26, 0.6, 0.34, [Eq("Δ", I("x"))], size=18, align="c",
       name="dx label")
text(s8, 0.35, by + bh + 0.7, 3.6, 0.5, ["64 Å column of water", "with ubiquitin at the mid-plane"], size=14,
     align="c", name="Test column")
eq_box(s8, 0.35, by + bh + 1.25, 3.6, 0.55, [[Eq("Δ", I("z"))] + [Tx(": slice thickness")],
                                            [Eq("Δ", I("x")), Tx(": pixel size")]], size=15, align="c", name="Symbols")


def worst(d):
    return {float(k): max(max(v) for v in bands.values()) for k, bands in d.items()}


e_slc, e_pix = worst(CS["slice"]), worst(CS["pixel"])
c_slc = {float(k): v for k, v in CS["s_200nm_F1024_slice"].items()}
c_pix = {float(k): v for k, v in CS["s_200nm_F1024_pixel"].items()}
dz_ok = max([d for d, e in e_slc.items() if e <= PASS], default=None)
px_ok = max([x for x, e in e_pix.items() if e <= PASS], default=None)
dz_x = crossing(sorted(e_slc), [e_slc[d] for d in sorted(e_slc)], PASS)
px_x = crossing(sorted(e_pix), [e_pix[x] for x in sorted(e_pix)], PASS)
th_s = CS["thickness_A_slice"]
GPU = CS["cost_device"].replace("NVIDIA ", "")


def secs(v):
    return f"{v:.2g} s" if v < 10 else (f"{v:.0f} s" if v < 120 else f"{v / 60:.1f} min")


text(s8, 4.4, 1.12, 8.7, 0.6, [
    f"Largest error over lamellae from {th_s[0] / 10:g} to {th_s[-1] / 10:g} nm, over the shot noise of one tilt",
    f"Reference: 0.625 Å slices, 0.05 Å pixels.  Top: seconds, water only, one 200 nm image, one {GPU}",
], size=14, align="c", name="Chart shows")
pic(s8, FIG / "convergence.png", (4.3, 1.8, 8.85, 4.2), "Convergence plots", halign="r", valign="t")


def near(x):
    return f"{float(f'{x:.1g}') if x < 1 else float(f'{x:.2g}'):g}"


if dz_x and px_x:
    take = [f"Error reaches 10% of the shot noise of one tilt near {near(dz_x)} Å slices and {near(px_x)} Å pixels"]
else:
    take = [f"Slices up to {dz_ok:g} Å and pixels up to {px_ok:g} Å stay under 10% of the shot noise of one tilt"]
take_home(s8, take[0])
notes(s8, bullets_note(
    "Test: 64 Å column of water with ubiquitin at the mid-plane, multislice with the band-limit absorptive term, "
    f"water bonding '{CS['slice_bonding']}'; lamellae {', '.join(f'{t / 10:g}' for t in th_s)} nm "
    f"(each half a whole number of {max(c_slc):g} Å slices)",
    "Plot: largest error over all thicknesses for each setting, per band; reference 0.625 Å slices, 0.05 Å pixels",
    (f"Error reaches 10% of the shot noise of one tilt near {sig2(dz_x):g} Å slices and {sig2(px_x):g} Å pixels "
     "(interpolated)") if dz_x and px_x else "Crossings: see the plot",
    f"Times: {GPU}, one 200 nm image of water, 1024 Å field, one exit wave (potential, transmission, propagation); "
    f"{secs(c_slc[2.5])} with 2.5 Å slices, {secs(c_slc[max(d for d in c_slc if d <= (dz_x or 0))])} with "
    f"{max(d for d in c_slc if d <= (dz_x or 0)):g} Å; thicker slices hold more atoms, so the potential changes "
    "little and only transmission and propagation scale with the number of slices",
    f"Pixels: 1 Å runs {c_pix[0.25] / c_pix[1.0]:.1f}× faster than 0.25 Å here (one wave through water). Slide 10's "
    "5.6× is also one L40S, for the full cell over all six lamellae (25 to 800 nm) with proteins, two waves per "
    "lamella and the add-back; both are right for what they count",
    "Grey bands: the benchmark setting, 2.5 Å slices and 0.244 Å pixels",
    "Pixel panel: forward pixel study with isolated-atom water (before the MIP fix); benchmark 0.244 Å pixels, "
    "2.5 Å slices",
))


# ====================================================================== backups
def retitle(s, title):
    p = s.shapes.title.text_frame.paragraphs[0]
    p.runs[0].text = title
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def P(t, first=False, size=16, color=BLACK):
    return {"runs": [{"text": t}], "size": size, "color": color, **({} if first else {"space_before": 8})}


def paras(*ts, size=16):
    return [P(t, i == 0, size=size) for i, t in enumerate(ts)]


def cost_line(r):
    return f"Time per {T_COST} image, {HW} GPU: {wall(LS['wall_s'][str(r)])} (multislice {wall(LS['wall_s']['4'])})"


def backup(s, eqs, defs, text_paras, fig, shows, take, cite=None, note=None, eq_size=22):
    eq_box(s, 0.55, 1.25, 6.2, 1.0, eqs, size=eq_size, name="Equations", spacing=1.15)
    eq_box(s, 0.55, 2.3, 6.2, 1.1, defs, size=14, name="Symbols", spacing=1.1)
    text(s, 6.9, 1.25, 6.2, 2.15, text_paras, size=16, name="Text")
    text(s, 0.4, 3.45, 12.5, 0.3, shows, size=15, align="c", name="Chart shows")
    pic(s, FIG / fig, (0.4, 3.78, 12.5, 2.72), "Chart")
    text(s, 0.4, 6.52, 12.5, 0.34, [{"text": take, "bullet": True}], size=18, name="Take-home")
    if cite:
        text(s, 7.4, 7.12, 5.5, 0.25, cite, size=12, align="r", name="Citation")
    if note:
        notes(s, note)


def d(*segs):
    return list(segs)


R_Q = [Eq(I("r")), Tx(": position" + SEP), Eq(I("q")), Tx(": spatial frequency")]

# ---------------------------------------------------------------- weak phase
wp = BS["weak_phase"]["rms_phase_rad"]
wnl = BS["weak_phase"]["r1_vs_r2_over_shot"]
w_cross = crossing(TH, [max(wnl[b][k] for b in BANDS) for k in range(len(TH))], PASS)
backup(b1, [
    Eq(I("ψ"), "(", I("r"), ")≈1+", I("iσ"), Sub(I("V"), "p"), "(", I("r"), ")"),
    Eq(I("I"), "(", I("q"), ")=", I("δ"), "(", I("q"), ")+2", I("σ"), Sub(I("V"), "p"), "(", I("q"), ")", I("A"),
       "(", I("q"), ")sin ", I("χ"), "(", I("q"), ")"),
], [
    d(Eq(I("ψ")), Tx(": exit wave" + SEP), Eq(I("σ")), Tx(": interaction constant" + SEP), Eq(Sub(I("V"), "p")),
      Tx(": projected potential")),
    d(Eq(I("I")), Tx(": image" + SEP), Eq(I("δ")), Tx(": unscattered beam" + SEP), Eq(I("A")), Tx(": aperture" + SEP),
      Eq(I("χ")), Tx(": lens aberrations")),
    R_Q,
], paras(
    "The image is linear in the projected potential, with one plane and one CTF for the whole lamella.",
    f"The phase is not weak: {wp[5]:.1f} rad rms at 800 nm.",
    cost_line(1),
), "backup_weak_phase.png",
    "Left: rms phase of the lamella.  Right: weak phase image against strong phase image, over the shot noise of one tilt",
    (f"Against the strong phase image, weak phase exceeds 10% of the shot noise of one tilt above about "
     f"{float(f'{w_cross:.1g}'):g} nm" if w_cross else
     "Against the strong phase image, weak phase stays under 10% of the shot noise of one tilt at every thickness"),
    note=bullets_note(
        "Weak phase: first-order term of exp(iσVₚ) only, so one CTF and a linear image",
        "Left: rms of σVₚ inside the 10 mrad aperture, from the projected potentials of the run",
        "Right: 20 Å shape (16–25 Å), 7 Å helices, sheets (5.6–8.75 Å), 3 Å side chains (2.4–3.75 Å), as on slide 3; "
        "against absorptive multislice the 3 Å band fails much earlier (grid), from the missing depth of field",
        "Same size as single scattering against multislice: both leave out the terms beyond first order",
        RUN + (" (STAND-IN)" if STANDIN else ""),
    ))

# ---------------------------------------------------------------- strong phase
fz = BS["strong_phase"]["first_zero_nm"]
LAMBDA = 0.019687  # Å, 300 kV


def envelope(d_A, t_nm):
    x = LAMBDA * t_nm * 10 / (2 * d_A ** 2)
    return math.sin(math.pi * x) / (math.pi * x)


backup(b2, [
    Eq(I("ψ"), "(", I("r"), ")=exp[", I("iσ"), Sub(I("V"), "p"), "(", I("r"), ")−", Sub(I("μ"), "p"), "(", I("r"),
       ")/2]"),
    Eq(I("I"), "(", I("r"), ")=|", Sup("ℱ", "−1"), "[", I("Ψ"), "(", I("q"), ")", I("A"), "(", I("q"), ")",
       Sup(I("e"), ["−", I("iχ"), "(", I("q"), ")"]), "]", Sup("|", "2")),
], [
    d(Eq(I("σ")), Tx(": interaction constant" + SEP), Eq(Sub(I("V"), "p")), Tx(": projected potential" + SEP),
      Eq(Sub(I("μ"), "p")), Tx(": absorption")),
    d(Eq(I("Ψ")), Tx(": Fourier transform of "), Eq(I("ψ")), Tx(SEP), Eq(Sup("ℱ", "−1")), Tx(": inverse transform" + SEP),
      Eq(I("A")), Tx(": aperture")),
    d(Eq(I("χ")), Tx(": lens aberrations" + SEP), Eq(I("r")), Tx(": position" + SEP), Eq(I("q")),
      Tx(": spatial frequency")),
], paras(
    "The full phase of the projected potential, but all scattering in one plane at one defocus: no depth of field.",
    f"Side-chain contrast (3 Å) is gone at {fz['3A']:.0f} nm, helix and sheet contrast (7 Å) at {sig2(fz['7A']):g} nm.",
    cost_line(2),
), "backup_strong_phase.png",
    "Contrast transfer of scatterers spread evenly through the lamella, against a projection (orange)",
    f"For side chains (3 Å), a 50 nm lamella keeps only {100 * envelope(3, 50):.0f}% of the contrast a projection gives",
    note=bullets_note(
        "Strong phase: full phase grating with absorption, all in one plane, one CTF",
        "Envelope: CTF averaged over defocus spread evenly through thickness t, sinc(λq²t/2)",
        f"First zeros: 3 Å side chains at {fz['3A']:.0f} nm, 7 Å helices, sheets at {sig2(fz['7A']):g} nm, "
        f"20 Å shape at {fz['20A'] / 1000:.1f} µm",
        "Single scattering puts each slab at its own defocus and fixes this",
    ))

# ---------------------------------------------------------------- multislice
ms = BS["multislice"]
L_all = ms["mfp_elastic_nm"]
p2_800 = 1 - math.exp(-800 / L_all) * (1 + 800 / L_all)
dz = ["Δ", I("z")]
backup(b3, [
    Eq(Sub(I("ψ"), [I("n"), "+1"]), "(", I("r"), ")=", Sub(I("p"), dz), "(", I("r"), ")⊗[", Sub(I("t"), I("n")),
       "(", I("r"), ")", Sub(I("ψ"), I("n")), "(", I("r"), ")]"),
    [Eq(Sub(I("t"), I("n")), "(", I("r"), ")=exp[", I("iσ"), Sub(I("V"), I("n")), "(", I("r"), ")]"), Tx("      "),
     Eq(Sub(I("P"), dz), "(", I("q"), ")=exp(−", I("i"), "π", I("λ"), Sup(I("q"), "2"), "Δ", I("z"), ")")],
], [
    d(Eq(Sub(I("ψ"), I("n"))), Tx(": wave at slice "), Eq(I("n")), Tx(SEP), Eq(Sub(I("t"), I("n"))),
      Tx(": its transmission" + SEP), Eq(Sub(I("V"), I("n"))), Tx(": its potential")),
    d(Eq(Sub(I("p"), dz)), Tx(": propagator over a slice "), Eq(*dz), Tx(SEP), Eq(Sub(I("P"), dz)),
      Tx(": its Fourier transform")),
    d(Eq("⊗"), Tx(": convolution" + SEP), Eq(I("σ")), Tx(": interaction constant" + SEP), Eq(I("λ")),
      Tx(": wavelength")),
    R_Q,
], paras(
    "Every elastic path, slice by slice, forward scattering only.",
    f"Elastic mean free path in ice: {10 * round(L_all / 10):.0f} nm (first-Born, 0.94 g/cm³).",
    f"At 400 nm, {100 * ms['p2plus_inside_400nm']:.0f}% of electrons scatter twice inside 10 mrad.",
    f"Time per {T_COST} image, {HW} GPU: {wall(LS['wall_s']['4'])} ({LS['n']}²\u00a0pixels, 2.5\u00a0Å\u00a0slices)",
), "backup_multislice.png",
    f"Fraction of electrons scattered once and more than once, for a {L_all:.0f} nm elastic mean free path",
    f"At 800 nm, {100 * p2_800:.0f}% of electrons scatter more than once: only multislice follows them",
    note=bullets_note(
        f"Mean free paths, first-Born calculation with interference, {ms['density_g_cm3']} g/cm³: "
        f"{L_all:.0f} nm total, {ms['mfp_beyond_10mrad_nm']:.0f} nm outside 10 mrad, "
        f"{ms['mfp_inside_10mrad_nm']:.0f} nm inside; independent atoms {ms['mfp_elastic_independent_nm']:.0f} nm",
        "No published measurement of the total elastic mean free path of vitreous ice at 300 kV",
        "Rice et al. 2018: attenuation length 322 nm (Krios, 20 eV slit, 100 µm aperture); with their 20 eV "
        f"Lᵢₙ 435 nm we get 322 nm at {AP['theta_mrad_for_322_with_L_in_435']:.0f} mrad "
        f"({AP['theta_mrad_for_322_with_L_in_465']:.1f} to {AP['theta_mrad_for_322_with_L_in_405']:.1f} within error)",
        "Rice gives no angle; 100 µm is about 14 mrad on a Krios, where we get 346 nm, 7% long; "
        f"their unfiltered value (another microscope) needs about {AP['theta_mrad_for_unfiltered_3329']:.0f} mrad",
        "Curves: Poisson statistics of the mean free paths",
    ))

# ---------------------------------------------------------------- absorptive multislice, with a sketch of the column
inl = BS["inelastic"]
s = b4
retitle(s, "Physics: Absorptive Multislice")
cx = 1.5
for xb in (cx - 0.55, cx, cx + 0.55):
    seg(s, xb, 1.35, xb, 1.75, GRAY, 1.25, "inel beam", arrows="tailEnd")
rect(s, cx - 0.9, 1.8, 1.8, 1.1, "inel lamella", fill=H.ICE, line=H.ICE_LINE, lw=0.75)
text(s, cx + 0.95, 2.9, 1.2, 0.25, "high angle", size=11, color=GRAY, name="inel high-angle label")
text(s, cx - 0.85, 2.62, 1.0, 0.25, "lamella", size=12, color=GRAY, name="inel lamella label")
# unscattered and elastic zero-loss electrons: straight to the detector
seg(s, cx, 1.8, cx, 6.02, BLACK, 1.6, "inel zero-loss ray")
# high-angle elastic: stopped by the objective aperture
poly(s, [(cx + 0.35, 1.8), (cx + 0.35, 2.2), (cx + 0.95, 3.45)], "inel high-angle ray", closed=False, line=GRAY2, lw=1.6)
# energy loss: passes the aperture, is bent by the filter and stopped by the slit
poly(s, [(cx - 0.3, 1.8), (cx - 0.3, 2.35), (cx - 0.24, 3.45), (cx - 0.2, 4.0), (cx - 0.16, 4.55), (cx + 0.5, 5.12)],
     "inel loss ray", closed=False, line=RUNG[5], lw=1.6, dash="sysDash")
eq_box(s, cx - 0.82, 2.15, 0.45, 0.3, [Eq("Δ", I("E"))], size=15, color=RUNG[5], name="inel loss label")
for x0, x1 in ((cx - 1.15, cx - 0.5), (cx + 0.5, cx + 1.15)):
    rect(s, x0, 3.45, x1 - x0, 0.09, "inel aperture blade", fill="404040")
text(s, cx + 1.2, 3.28, 1.0, 0.45, ["objective", "aperture"], size=12, name="inel aperture label")
rect(s, cx - 0.55, 4.0, 1.1, 0.55, "inel filter", fill="E6E0F8", line="6A4CE2", lw=1.0)
text(s, cx - 0.55, 4.13, 1.1, 0.3, "energy filter", size=11, align="c", name="inel filter label")
for x0, x1 in ((cx - 1.15, cx - 0.2), (cx + 0.2, cx + 1.15)):
    rect(s, x0, 5.12, x1 - x0, 0.09, "inel slit blade", fill="404040")
text(s, cx + 1.2, 5.0, 1.2, 0.3, "15 eV slit", size=12, name="inel slit label")
eq_box(s, cx + 0.45, 4.62, 1.5, 0.3, [[Eq("Δ", I("E")), Tx(" > 7.5 eV", color=RUNG[5])]], size=12, color=RUNG[5],
       name="inel slit cut label")
rect(s, cx - 0.75, 6.02, 1.5, 0.1, "inel detector", fill="191919")
text(s, cx - 1.0, 6.17, 2.0, 0.3, "zero-loss image", size=12, align="c", name="inel detector label")

eq_box(s, 3.75, 1.25, 4.45, 0.95, [
    Eq(Sub(I("t"), I("n")), "(", I("r"), ")=exp[", I("iσ"), Sub(I("V"), I("n")), "(", I("r"), ")−",
       Sub(I("μ"), I("n")), "(", I("r"), ")Δ", I("z"), "/2]"),
    [Eq(Sub(I("L"), "in"), "=395 nm"), Tx("   vitreous ice, 300 kV, 15 eV slit", size=14)],
], size=20, name="Equations", spacing=1.15)
eq_box(s, 3.75, 2.25, 4.45, 1.15, [
    d(Eq(Sub(I("μ"), I("n"))), Tx(": absorption in slice "), Eq(I("n")), Tx(SEP), Eq(*dz), Tx(": slice thickness")),
    d(Eq(Sub(I("L"), "in")), Tx(": mean distance between losses the filter")),
    d(Tx("    removes (WJ Rice et al., J. Struct. Biol. 2018)")),
    d(Eq(I("σ")), Tx(": interaction constant" + SEP), Eq(Sub(I("V"), I("n"))), Tx(": potential")),
], size=13, name="Symbols", spacing=1.1)
text(s, 8.3, 1.25, 4.95, 2.2, paras(
    "Multislice plus an absorptive potential that removes the electrons the energy filter rejects. "
    "A full inelastic calculation, which follows those electrons, costs far more.",
    "A 3\u00a0meV phonon loss passes any slit, with zero-loss contrast; about 90% of that scattering falls "
    "outside 10\u00a0mrad, where the aperture removes it. Inelastic here means plasmon losses near "
    "20\u00a0eV, about 97% removed by a 15\u00a0to\u00a020\u00a0eV slit.",
    size=14), size=14, name="Text")
text(s, 3.75, 3.2, 4.5, 0.26, f"{HW} GPU, {T_COST} image: {wall(LS['wall_s']['5'])} (multislice {wall(LS['wall_s']['4'])})",
     size=13, name="Cost")
text(s, 3.6, 3.56, 9.5, 0.3, "Left: beam left in the zero-loss image.  Right: a 20 eV slit against the absorptive model (estimate)",
     size=14, align="c", name="Chart shows")
pic(s, FIG / "backup_inelastic.png", (3.6, 3.86, 9.5, 2.62), "Chart")
text(s, 0.4, 6.52, 12.5, 0.34, [{"text": f"Energy losses cost dose ({100 * inl['I5'][-1] / inl['I4'][-1]:.0f}% of "
                                         "the elastic beam left at 800 nm), not accuracy", "bullet": True}],
     size=18, name="Take-home")
notes(s, bullets_note(
    "Absorptive multislice: μₙ removes the losses the filter rejects; a full inelastic calculation would "
    "propagate the loss electrons too, far more costly. Others: InSilicoTEM absorptive term with B-factor blur; "
    "cisTEM Debye-Waller plus frozen plasmons; Parakeet still atoms, no band limit, no aperture",
    "Lᵢₙ = 395 ± 11 nm: Rice et al. 2018 (J Struct Biol 204:38), Krios, 300 kV, 15 eV slit (the benchmark), log "
    "ratio against tomogram thickness; 435 ± 30 nm with 20 eV, used only for the estimate below. Per-atom loss ∝ √Z "
    "and 10 Å delocalization are assumptions",
    "Phonons: meV to 0.1 eV, pass any slit; 89 to 92% of thermal diffuse scattering lands outside 10 mrad "
    "(calculation, LITERATURE.md); a 15 to 20 eV slit removes about 97% of plasmon losses (Himes & Grigorieff "
    "2021, IUCrJ)",
    f"Dose: zero-loss beam {100 * inl['I5'][-1]:.1f}% at 800 nm against {100 * inl['I4'][-1]:.0f}% elastic only, "
    f"{inl['noise_penalty_800nm']:.1f}× the shot noise power; contrast change below {sci_up(inel_max)} of shot noise",
    f"20 eV slit against the absorptive model (estimate): 7.5 to 10 eV losses once per {LK['lambda_leak_nm'] / 1000:.1f} µm = 1/(1/395 − 1/435 nm); "
    f"Cc 2.7 mm, Lorentzian angles cut at 5 mrad, both assumed; error below {sci_up(leak_max)} of shot noise; "
    "the leak rate is a difference of two measurements, so its error scales as its square",
))

prs.save(str(OUT))
print("wrote", OUT)
for w in WARN:
    print("WARNING", w)
