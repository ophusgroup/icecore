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
BAND_LABEL = {"20A": "20 Å shapes", "7A": "7 Å helices", "3A": "3 Å side chains"}   # as slide_style.py
BAND_TXT = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}

LS = json.loads((FIG / "ladder_summary.json").read_text())
CS = json.loads((FIG / "convergence_summary.json").read_text())
BS = json.loads((FIG / "backup_summary.json").read_text())
LK = json.loads((FIG / "inelastic_leak.json").read_text())
AP = json.loads((FIG / "aperture_loss_vs_angle.json").read_text())
ALS14 = 1 / (1 / 435 + 1 / AP["L_out_nm_interference"][AP["theta_mrad"].index(14.0)])   # 20 eV slit, 14 mrad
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
img = duplicate_after(b4)   # at the end of the piece; in the deck it goes right before the error slide


def retitle(s, title):
    p = s.shapes.title.text_frame.paragraphs[0]
    p.runs[0].text = title
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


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


# ====================================================================== slides 7 and 7b: methods, then their error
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


TAKE_BOX = (0.25, 6.24, 12.85, 0.56)   # take-home band of CONVENTIONS.md: 6.24 to 6.80 in; content above 6.12


def take_home(s, line):
    text(s, *TAKE_BOX, [{"text": line, "bullet": True}], size=20, name="Take-home")


def rung_sketch(s, i, bx, by, bw, bh):
    """The drawing of method i (fig_methods.py draws the same for the PNGs); x offsets scale with bw / 1.5."""
    k = bw / 1.5
    tag = f"rung{i}"
    beam(s, bx, bw, by - 0.3, by - 0.03, tag)
    lamella(s, bx, by, bw, bh, tag)
    mid = by + bh / 2
    if i in (1, 2):
        # every atom's potential collapsed onto the mid-plane
        for xf in (0.12, 0.88):
            seg(s, bx + xf * bw, by + 0.1, bx + xf * bw, mid - 0.12, GRAY2, 1.0, f"{tag} squash top", arrows="tailEnd")
            seg(s, bx + xf * bw, by + bh - 0.1, bx + xf * bw, mid + 0.12, GRAY2, 1.0, f"{tag} squash bottom",
                arrows="tailEnd")
        seg(s, bx + 0.02, mid, bx + bw - 0.02, mid, RUNG[i], 3.0, f"{tag} plane")
    elif i == 3:
        ys = slices(s, bx, by, bw, bh, 4, tag, color=RUNG[3])
        for j, y in enumerate(ys):
            xs = bx + (0.25 + 0.3 * j) * k
            seg(s, xs, y, xs + (0.1 + 0.07 * (3 - j)) * k, by + bh, RUNG[3], 1.5, f"{tag} single ray {j}")
    else:
        ys = slices(s, bx, by, bw, bh, 6, tag)
        if i == 5:
            # the zero-loss wave loses intensity with depth: bands of falling opacity
            for j, a in enumerate((0.5, 0.36, 0.24, 0.14, 0.07)):
                rect(s, bx + 0.1, by + j * bh / 5, bw - 0.2, bh / 5, f"{tag} zero-loss band {j}", fill=RUNG[5], alpha=a)
            seg(s, bx + 0.95 * k, ys[1], bx + bw + 0.22, by + bh - 0.05, RUNG[5], 1.5, f"{tag} loss ray", dash="sysDash")
            eq_box(s, bx + bw + 0.08, by + bh - 0.45, 0.45, 0.3, [Eq("Δ", I("E"))], size=16, name=f"{tag} loss label")
        # a path that scatters at more than one slice
        x_a, x_b, x_c = bx + 0.42 * k, bx + 0.72 * k, bx + 0.5 * k
        poly(s, [(x_a, by), (x_a, ys[1]), (x_b, ys[3]), (x_c, by + bh)], f"{tag} plural path", closed=False,
             line=RUNG[4], lw=1.6)


labels = {
    1: ("Weak phase", "small phase, one plane"),
    2: ("Strong phase", "full phase, one plane"),
    3: ("Single scattering", "one event, at its depth"),
    4: ("Multislice", "slice by slice"),
    5: ("Absorptive multislice", "absorbs energy losses"),
}
# the sample's phase shift as each method writes it (σV in radians)
Vn, mun, pn = Sub(I("V"), I("n")), Sub(I("μ"), I("n")), Sub(I("p"), I("n"))
FORMULA = {
    1: Eq("1+", I("iσV")),
    2: Eq("exp(", I("iσV"), ")"),
    3: Eq("1+", I("iσ"), Sub("∑", I("n")), pn, "⊗", Vn),
    4: Eq("exp(", I("iσ"), Vn, ")"),
    5: Eq("exp(", I("iσ"), Vn, "−", mun, "Δ", I("z"), "/2)"),
}
# t_max of each method against absorptive multislice, from forward's grid.json (as on the grid slides)
TMAX = {b: {int(r): v for r, v in LS[f"t_max_{b}"].items()} for b in BANDS}
fails = [TMAX[b][r][0] for b in BANDS for r in (1, 2, 3) if TMAX[b][r][1] != ">"]
if not fails:
    LADDER_TAKE = "Some approximation stays under 10% of the shot noise of one tilt at every thickness"
elif max(fails) <= TH[0] and all(TMAX[b][r][1] == "<" for b in BANDS for r in (1, 2, 3)):
    LADDER_TAKE = "Only multislice stays under 10% of the shot noise of one tilt, even at 25 nm"
else:
    LADDER_TAKE = f"Above {max(fails):.0f} nm, only multislice stays under 10% of the shot noise of one tilt"
# per-method times: forward's HPC table (one L40S, one 200 nm image of the benchmark cell, atoms already placed)
HPC = json.loads((Path(__file__).resolve().parents[2] / "forward/hpc_times.json").read_text())
assert "L40S" in HPC["machine"] and "200 nm" in HPC["image"] and T_COST == "200 nm", (HPC["machine"], HPC["image"])
HPC_S = {int(k.split()[0]): v["l40s_s"] for k, v in HPC["rungs"].items()}
HPC_EST = {int(k.split()[0]): v["label"] == "estimate" for k, v in HPC["rungs"].items()}
HPC_ST, HPC_PS = HPC["stages_200nm_rung5"], HPC["per_slice"]


def hpc(r):
    v = HPC_S[r]
    return f"{v:.1f} s" if v < 2 else f"{v:.0f} s"


def rung_time(r):
    return ("≈ " if HPC_EST[r] else "") + f"{hpc(r)} per {T_COST} image"


# ---------------------------------------------------------------- slide 7: the five methods, no results
s = s7
eq_box(s, 0.3, 1.0, 12.75, 0.3, [[
    Eq(I("σ")), Tx(": interaction constant (" ), Eq(I("σV")), Tx(" in radians)" + SEP), Eq(I("V")),
    Tx(": projected potential" + SEP), Eq(I("n")), Tx(": slice" + SEP), Eq(pn), Tx(": propagation to the exit" + SEP),
    Eq(mun), Tx(": absorption" + SEP), Eq("Δ", I("z")), Tx(": slice thickness" + SEP), Eq("Δ", I("E")),
    Tx(": energy loss")]], size=13, align="c", name="Symbols")
x_start, w_panel, SBW, SBH, SBY = 0.25, 2.55, 2.05, 1.95, 1.95
for i in range(1, 6):
    x0 = x_start + (i - 1) * w_panel
    rung_sketch(s, i, x0 + (w_panel - SBW) / 2, SBY, SBW, SBH)
    name, line1 = labels[i]
    y = SBY + SBH + 0.12
    text(s, x0, y, w_panel, 0.34, name, size=17, bold=True, color=RUNG[i], align="c", name=f"rung{i} name")
    eq_box(s, x0, y + 0.4, w_panel, 0.36, [FORMULA[i]], size=18, align="c", name=f"rung{i} phase shift")
    text(s, x0, y + 0.84, w_panel, 0.3, line1, size=15, align="c", name=f"rung{i} assumption")
    text(s, x0, y + 1.2, w_panel, 0.28, rung_time(i), size=13, color=GRAY, align="c", name=f"rung{i} time")
text(s, 0.25, SBY + SBH + 1.66, 12.75, 0.28, "One NVIDIA L40S GPU, atoms already placed.   "
     "≈: estimated time, the real one could be up to 2× shorter or longer", size=13, color=GRAY, align="c", name="Times")
take_home(s, "Each method adds one effect: full phase, depth of field, multiple scattering, energy loss")
notes(s, bullets_note(
    "Weak phase: projection, first-order term of the phase (small phase); all scattering in one plane at one "
    "defocus",
    "Strong phase: projection with the full phase, still in one plane",
    "Single scattering: each electron scatters at most once, at its own depth and defocus",
    "Multislice: every elastic path, slice by slice, forward scattering only",
    "Absorptive multislice: multislice plus an absorptive potential μₙ for the electrons a 15 eV energy filter "
    "removes (Lᵢₙ = 395 nm, Rice et al. 2018); the reference for every error in this talk",
    f"Times: one {T_COST} image of the benchmark cell, 4096² pixels of 0.244 Å, 2.5 Å slices, atoms already "
    f"placed, one L40S GPU (forward hpc_times.json). Absorptive multislice from the L40S stage times of the "
    f"benchmark run: potential {HPC_ST['potential_s']:.0f} s, binning the atoms {HPC_ST['binning_atoms_s']:.0f} s, "
    f"transmission and propagation {HPC_ST['transmission_s'] + HPC_ST['propagation_s']:.0f} s, "
    f"{HPC_PS['all_in_ms']:.0f} ms per slice. The others (≈) are scaled from it by the time ratios of an earlier "
    "test run on another GPU; the real times could be up to 2× shorter or longer",
    f"Strong phase (≈ {hpc(2)}) and weak phase (≈ {hpc(1)}) do the same work: the same projected potential and "
    "the same FFTs, differing only in one element-wise step (exp(iσV) against 1 + iσV); the difference is timing "
    "noise",
))

# ---------------------------------------------------------------- slide 7b: error of each method
s = s7b
retitle(s, "Physics: Error of Each Method")
# both grids are drawn in true inches and placed at the same point, so the images of the slide before turn into
# their differences when the slide flips
GRID_X, GRID_Y, GRID_H = 0.25, 1.33, 4.75
text(s, 0.67, 1.0, 5.99, 0.3, "Each image minus absorptive multislice", size=15, align="c", name="Images show")
pic(s, FIG / "ladder_diff.png", (GRID_X, GRID_Y, 9.0, GRID_H), "Differences by method", halign="l", valign="t")
text(s, 7.65, 1.0, 5.45, 0.3, "Error against absorptive multislice", size=15, align="c", name="Chart shows")
pic(s, FIG / "ladder_error.png", (7.65, GRID_Y, 5.45, GRID_H), "Error vs thickness", halign="c", valign="t")
take_home(s, LADDER_TAKE)

inel_max = max(max(LS[f"ratio_{b}"]["4"]) for b in BANDS)   # multislice against absorptive multislice
inel_band = max(BANDS, key=lambda b: max(LS[f"ratio_{b}"]["4"]))
inel_t = TH[LS[f"ratio_{inel_band}"]["4"].index(max(LS[f"ratio_{inel_band}"]["4"]))]
inel_200 = max(LS[f"ratio_{b}"]["4"][TH.index(200.0)] for b in BANDS)
assert "divided" in LS["ratio_unit"], "ladder_summary.json holds raw error power: rerun fig_ladder_error.py"
# why the curves fall at 800 nm: growth of the shot noise and of the error power from 400 to 800 nm
shot_grow = LS["shot_psd_A2"][-1] / LS["shot_psd_A2"][-2]
err_grow = [shot_grow * LS[f"ratio_{b}"][r][-1] / LS[f"ratio_{b}"][r][-2] for b in BANDS for r in ("1", "2", "3")]
assert TH[-2:] == [400.0, 800.0] and 1 < min(err_grow) and max(err_grow) < shot_grow


def pct_up(x):
    """x as a percentage, rounded up to one significant figure, for 'under' statements."""
    v = 100 * x
    e = math.floor(math.log10(v))
    return f"{math.ceil(round(v / 10 ** e, 6)) * 10 ** e:.{max(0, -e)}f}"


INEL_TXT = (f"under {pct_up(inel_max)}% of the shot noise of one tilt (worst case {inel_max:.1e}, "
            f"{BAND_LABEL[inel_band]} at {inel_t:.0f} nm; {inel_200:.1e} at 200 nm)")
leak_max = max(max(LK[f"ratio_{b}"]) for b in BANDS)
I4, I5 = LS["mean_I4"][-1], LS["mean_I5"][-1]
notes(s, bullets_note(
    "Left: each method's image minus the absorptive multislice image, ±3 rms of the reference image in that row; "
    "white is no error; 3 µm underfocus at the lamella mid-plane, no shot noise, low-pass about 7 Å for display",
    "Same region, scale and panel positions as 'Physics: Images from Each Method'",
    "Right: error power in the band (20 Å shapes 16–25 Å, 7 Å helices and sheets 5.6–8.75 Å, 3 Å side chains "
    "2.4–3.75 Å) over the shot noise power of one 3 e/Å² tilt, zero-loss image, from forward's grid; pass line 10%, "
    "for an average of N particles 10% / N; full field, so one particle can only do better",
    "Projections fail first in fine detail (3 Å side chains above "
    f"{min(TMAX['3A'][r][0] for r in (1, 2)):.0f} nm, no depth of field); single scattering fails first for "
    f"20 Å shapes (above {TMAX['20A'][3][0]:.0f} nm)",
    f"Likely question, why the curves fall at {TH[-1]:.0f} nm: the error still grows, by {min(err_grow):.1f} to "
    f"{max(err_grow):.1f}× from {TH[-2]:.0f} to {TH[-1]:.0f} nm, but the shot noise grows {shot_grow:.1f}× because "
    f"the zero-loss beam drops from {100 * LS['mean_I5'][-2]:.0f}% to {100 * I5:.0f}%. Every curve that crosses 10% "
    "stays above it",
    f"Multislice (black): the zero-loss beam is {100 * I5:.1f}% at 800 nm against {100 * I4:.0f}% without energy "
    f"losses, and the contrast changes by {INEL_TXT}",
    f"Purple (estimate): a 20 eV slit also passes 7.5 to 10 eV losses, once per {LK['lambda_leak_nm'] / 1000:.1f} µm "
    "= 1/(1/395 − 1/435 nm), Rice et al. 2018 at 15 and 20 eV; Cc 2.7 mm and 5 mrad angular cutoff assumed; error "
    f"below {sci_up(leak_max)} of the shot noise; it adds {100 * LK['leak_fraction_of_zl'][-1]:.0f}% intensity at "
    "800 nm but almost the same image",
    f"Run: {RUN}; Cs 2.7 mm, 10 mrad aperture" + (" (STAND-IN, not the benchmark)" if STANDIN else ""),
))

# ====================================================================== slide 8: convergence
bx, by, bw, bh = 0.85, 1.75, 2.6, 1.8
beam(s8, bx, bw, 1.3, 1.68, "conv")
lamella(s8, bx, by, bw, bh, "conv")
rect(s8, bx + 0.75, by + bh / 2 - 0.27, 1.1, 0.54, "conv protein", fill="A6A6A6", kind="oval")
ys = slices(s8, bx, by, bw, bh, 7, "conv")
xd = bx + bw + 0.15
seg(s8, xd, ys[0], xd, ys[1], BLACK, 1.0, "dz arrow", arrows="both")
text(s8, xd + 0.1, (ys[0] + ys[1]) / 2 - 0.16, 0.8, 0.32, "slice", size=15, name="dz label")
nt = 13
for j in range(nt + 1):
    x = bx + bw * j / nt
    seg(s8, x, by + bh, x, by + bh + 0.1, GRAY, 0.75, f"pixel tick {j}")
seg(s8, bx + bw * 6 / nt, by + bh + 0.2, bx + bw * 7 / nt, by + bh + 0.2, BLACK, 1.0, "dx arrow", arrows="both")
text(s8, bx + bw * 6.5 / nt - 0.5, by + bh + 0.24, 1.0, 0.3, "pixel", size=15, align="c", name="dx label")
text(s8, 0.3, by + bh + 0.58, 3.75, 0.3, "64 Å column of water with ubiquitin", size=14, align="c", name="Test column")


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
DZ_MAX = max(e_slc)
# per band: the thickest tested slice whose worst error stays under the pass line, and its speedup over 2.5 Å
DZ_BAND = {b: max(float(d) for d, bands in CS["slice"].items() if max(bands[b]) <= PASS) for b in BANDS}
SPEED = {b: c_slc[2.5] / c_slc[DZ_BAND[b]] for b in BANDS}
DZ_ALL = min(DZ_BAND.values())          # passes in every band
FLAT = 40.0                             # past this slice thickness the time hardly falls
assert c_slc[FLAT] / c_slc[DZ_MAX] < 1.2, "time no longer flat past 40 Å: reword"


def secs(v):
    return f"{v:.2g} s" if v < 10 else (f"{v:.0f} s" if v < 120 else f"{v / 60:.1f} min")


# per-band table, left column
ty = by + bh + 0.98
text(s8, 2.0, ty, 1.0, 0.42, ["thickest", "slice"], size=12, color=GRAY, align="c", name="table head slice")
text(s8, 2.95, ty, 1.15, 0.42, ["faster than", "2.5 Å"], size=12, color=GRAY, align="c", name="table head speed")
for k, b in enumerate(BANDS):
    y = ty + 0.45 + 0.3 * k
    text(s8, 0.3, y, 1.75, 0.3, BAND_LABEL[b], size=14, name=f"table band {b}")
    dz_txt = (f"≥ {DZ_BAND[b]:g} Å" if DZ_BAND[b] == DZ_MAX else f"{DZ_BAND[b]:g} Å")
    text(s8, 2.0, y, 1.0, 0.3, dz_txt, size=14, align="c", name=f"table slice {b}")
    text(s8, 2.95, y, 1.15, 0.3, f"{SPEED[b]:.1f}×", size=14, align="c", name=f"table speed {b}")

text(s8, 4.3, 1.1, 8.95, 0.62, [
    f"Largest error, {th_s[0] / 10:g} to {th_s[-1] / 10:g} nm lamellae, over the shot noise of one tilt",
    f"Against 0.625 Å slices, 0.05 Å pixels.  Time flat past {FLAT:g} Å slices.",
], size=14, align="c", name="Chart shows")
pic(s8, FIG / "convergence.png", (4.3, 1.8, 8.85, 4.2), "Convergence plots", halign="r", valign="t")
SPEED_ALL = c_slc[2.5] / c_slc[DZ_ALL]
# full benchmark cell at DZ_ALL (estimate): forward's L40S stage times, potential split with this water timing
N_ATOMS = HPC_ST["binning_atoms_s"] / (HPC_PS["binning_ns_per_atom"] * 1e-9)
N_SL = 2000 / 2.5
CELL_ATOM_MS = N_ATOMS * CS["potential_ns_per_atom"] * 1e-6 / N_SL
CELL_CHAN_MS = HPC_PS["potential_ms_per_slice"] - CELL_ATOM_MS
CELL_T = (HPC_ST["binning_atoms_s"] + N_ATOMS * CS["potential_ns_per_atom"] * 1e-9
          + (2000 / DZ_ALL) * (CELL_CHAN_MS + HPC_PS["transmission_ms_per_slice"]
                               + HPC_PS["propagation_ms_per_slice"]) * 1e-3)
COST_TAKE = (f"{DZ_ALL:g} Å slices stay under 10% of the shot noise of one tilt, "
             f"{SPEED_ALL:.0f}× faster than 2.5 Å (one {GPU})")
take_home(s8, COST_TAKE)
notes(s8, bullets_note(
    "Test: 64 Å column of water with ubiquitin at the mid-plane, multislice with the band-limit absorptive term, "
    f"water bonding '{CS['slice_bonding']}'; lamellae {', '.join(f'{t / 10:g}' for t in th_s)} nm "
    f"(each half a whole number of {DZ_MAX:g} Å slices)",
    "Plot: largest error over all thicknesses for each setting, per band; reference 0.625 Å slices, 0.05 Å pixels",
    "Table: thickest tested slice whose error stays under 10% of the shot noise of one tilt at every thickness; "
    + "; ".join(f"{BAND_LABEL[b]} {DZ_BAND[b]:g} Å, {secs(c_slc[DZ_BAND[b]])} against {secs(c_slc[2.5])}"
                for b in BANDS)
    + f"; {DZ_MAX:g} Å is the largest slice tested" + (
        f"; the worst band crosses near {sig2(dz_x):g} Å (interpolated)" if dz_x else ""),
    f"Times: one {GPU}, one 200 nm image of water, 1024 Å field, 0.25 Å pixels, one exit wave (potential, "
    f"transmission, propagation); {secs(c_slc[2.5])} with 2.5 Å slices, {secs(c_slc[FLAT])} with {FLAT:g} Å, "
    f"{secs(c_slc[DZ_MAX])} with {DZ_MAX:g} Å; thicker slices hold more atoms, so building the potential costs the "
    "same and only transmission and propagation fall with the number of slices",
    f"Full benchmark cell (estimate, one L40S): {HPC_S[5]:.0f} s per {T_COST} image at 2.5 Å slices; with "
    f"{DZ_ALL:g} Å slices about {CELL_T:.0f} s, {HPC_S[5] / CELL_T:.0f}× faster. Split: forward's potential of "
    f"{HPC_PS['potential_ms_per_slice']:.0f} ms per slice is {CELL_ATOM_MS:.0f} ms of atom deposit (the "
    f"{CS['potential_ns_per_atom']:.0f} ns per atom of this water timing) and {CELL_CHAN_MS:.0f} ms fixed per slice "
    "(one FFT per species channel); only the fixed part, transmission and propagation fall with fewer slices",
    "Is the test column representative (judgement, not tested): the cell is mostly water and proteins have a "
    "similar C, N, O mix, so the 20 Å and 7 Å limits should carry over; RNA and membranes carry "
    "phosphorus and dense regions scatter more, so the 3 Å slice limit may be lower there",
    (f"Pixels: error reaches 10% near {sig2(px_x):g} Å pixels; " if px_x else "Pixels: ")
    + f"1 Å runs {c_pix[0.25] / c_pix[1.0]:.1f}× faster than 0.25 Å here (one wave through water). The 5.6× "
    "on 'Physics: Coarse Pixels, Absorbed Electrons' is also one L40S, for the full cell over all six lamellae "
    "(25 to 800 nm) with proteins, two waves per lamella and the add-back; they time different workloads",
    "Grey bands: the benchmark setting, 2.5 Å slices and 0.244 Å pixels",
    "Pixel panel: forward pixel study with isolated-atom water (before the bonding correction); 2.5 Å slices",
))


# ====================================================================== backups
def P(t, first=False, size=16, color=BLACK):
    return {"runs": [{"text": t}], "size": size, "color": color, **({} if first else {"space_before": 8})}


def paras(*ts, size=16):
    return [P(t, i == 0, size=size) for i, t in enumerate(ts)]


def cost_line(r):
    """Time of one 200 nm image on one L40S, against multislice, from forward's HPC table."""
    def lab(k):
        return hpc(k) + (" (estimate)" if HPC_EST[k] else "")
    if r == 4:
        return f"One L40S, {T_COST} image: {lab(4)}"
    if HPC_EST[r] and HPC_EST[4]:
        return f"One L40S, {T_COST} image: {hpc(r)}, multislice {hpc(4)} (estimates)"
    return f"One L40S, {T_COST} image: {lab(r)}, multislice {lab(4)}"


def backup(s, eqs, defs, text_paras, fig, shows, take, cite=None, note=None, eq_size=22):
    eq_sp = 1.15
    if len(eqs) > 2:   # three lines still fit the 1 in above the symbols
        eq_size, eq_sp = min(eq_size, 18), 1.05
    eq_box(s, 0.55, 1.25, 6.2, 1.0, eqs, size=eq_size, name="Equations", spacing=eq_sp)
    eq_box(s, 0.55, 2.3, 6.2, 1.1, defs, size=14, name="Symbols", spacing=1.1)
    text(s, 6.9, 1.25, 6.2, 2.15, text_paras, size=16, name="Text")
    text(s, 0.4, 3.45, 12.5, 0.3, shows, size=15, align="c", name="Chart shows")
    pic(s, FIG / fig, (0.4, 3.78, 12.5, 6.12 - 3.78), "Chart")
    text(s, *TAKE_BOX, [{"text": take, "bullet": True}], size=18, name="Take-home")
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
    "Linear in the projected potential, one plane at one defocus.",
    f"The phase is not weak: {wp[5]:.1f} rad rms at 800 nm.",
    cost_line(1),
), "backup_weak_phase.png",
    "Left: rms phase of the lamella.  Right: weak phase image against strong phase image, over the shot noise of one tilt",
    (f"Against the strong phase image, weak phase exceeds 10% of the shot noise of one tilt above about "
     f"{float(f'{w_cross:.1g}'):g} nm" if w_cross else
     "Against the strong phase image, weak phase stays under 10% of the shot noise of one tilt at every thickness"),
    note=bullets_note(
        "Weak phase: first-order term of exp(iσVₚ) only, so one contrast transfer function (CTF) and a linear image",
        "Left: rms of σVₚ inside the 10 mrad aperture, from the projected potentials of the run",
        "Right: 20 Å shapes (16–25 Å), 7 Å helices and sheets (5.6–8.75 Å), 3 Å side chains (2.4–3.75 Å); "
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
    "The full phase, but all scattering in one plane at one defocus.",
    f"3 Å side chains vanish at {fz['3A']:.0f} nm, 7 Å helices at {sig2(fz['7A']):g} nm.",
    cost_line(2),
), "backup_strong_phase.png",
    "Contrast transfer of scatterers spread evenly through the lamella, against a projection (orange)",
    f"For 3 Å side chains, a 50 nm lamella keeps only {100 * envelope(3, 50):.0f}% of the contrast a projection gives",
    note=bullets_note(
        "Strong phase: full phase grating with absorption, all in one plane, one contrast transfer function (CTF); "
        "no depth of field",
        "Envelope: CTF averaged over defocus spread evenly through thickness t, sinc(λq²t/2)",
        f"First zeros: 3 Å side chains at {fz['3A']:.0f} nm, 7 Å helices at {sig2(fz['7A']):g} nm, "
        f"20 Å shapes at {fz['20A'] / 1000:.1f} µm",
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
    Eq(Sub(I("t"), I("n")), "(", I("r"), ")=exp[", I("iσ"), Sub(I("V"), I("n")), "(", I("r"), ")]"),
    Eq(Sub(I("P"), dz), "(", I("q"), ")=exp(−", I("i"), "π", I("λ"), Sup(I("q"), "2"), "Δ", I("z"), ")"),
], [
    d(Eq(Sub(I("ψ"), I("n"))), Tx(": wave at slice "), Eq(I("n")), Tx(SEP), Eq(Sub(I("t"), I("n"))),
      Tx(": its transmission" + SEP), Eq(Sub(I("V"), I("n"))), Tx(": its potential")),
    d(Eq(Sub(I("p"), dz)), Tx(": propagator over a slice "), Eq(*dz), Tx(SEP), Eq(Sub(I("P"), dz)),
      Tx(": its Fourier transform")),
    d(Eq("⊗"), Tx(": convolution" + SEP), Eq(I("σ")), Tx(": interaction constant" + SEP), Eq(I("λ")),
      Tx(": wavelength")),
    R_Q,
], paras(
    "Every elastic path, slice by slice.",
    f"Elastic mean free path in ice: {10 * round(L_all / 10):.0f} nm.",
    cost_line(4),
), "backup_multislice.png",
    f"Fraction of electrons scattered once and more than once, for a {10 * round(L_all / 10):.0f} nm elastic mean "
    "free path",
    f"At 800 nm, {100 * p2_800:.0f}% of electrons scatter more than once: only multislice follows them",
    note=bullets_note(
        f"Mean free paths, first-Born calculation with interference, {ms['density_g_cm3']} g/cm³: "
        f"{L_all:.0f} nm total, {ms['mfp_beyond_10mrad_nm']:.0f} nm outside 10 mrad, "
        f"{ms['mfp_inside_10mrad_nm']:.0f} nm inside; independent atoms {ms['mfp_elastic_independent_nm']:.0f} nm",
        "No published measurement of the total elastic mean free path of vitreous ice at 300 kV",
        "Rice et al. 2018: attenuation length 322 nm (Krios, 20 eV slit, 100 µm aperture); with their 20 eV "
        f"Lᵢₙ 435 nm we get 322 nm at {AP['theta_mrad_for_322_with_L_in_435']:.0f} mrad "
        f"({AP['theta_mrad_for_322_with_L_in_465']:.1f} to {AP['theta_mrad_for_322_with_L_in_405']:.1f} within error)",
        f"Rice gives no angle; 100 µm is about 14 mrad on a Krios, where we get {ALS14:.0f} nm, "
        f"{100 * (ALS14 / 322 - 1):.0f}% long; "
        f"their unfiltered value (another microscope) needs about {AP['theta_mrad_for_unfiltered_3329']:.0f} mrad",
        f"Elastic mean free path: first-Born, 0.94 g/cm³; at 400 nm, {100 * ms['p2plus_inside_400nm']:.0f}% of "
        "electrons scatter twice inside 10 mrad; multislice is forward scattering only",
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
text(s, 2.4, 5.92, 1.3, 0.2, "zero-loss image", size=12, name="inel detector label")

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
    "Multislice plus an absorptive potential for the electrons the energy filter removes.",
    "Phonon losses (meV) pass any slit; plasmon losses near 20\u00a0eV do not.",
    size=15), size=15, name="Text")
text(s, 3.75, 3.2, 6.0, 0.26, cost_line(5), size=13, name="Cost")
text(s, 3.6, 3.56, 9.5, 0.3, "Left: beam left in the zero-loss image.  Right: a 20 eV slit against the absorptive model (estimate)",
     size=14, align="c", name="Chart shows")
pic(s, FIG / "backup_inelastic.png", (3.6, 3.86, 9.5, 6.12 - 3.86), "Chart")
text(s, *TAKE_BOX, [{"text": f"At 800 nm absorption leaves {100 * inl['I5'][-1] / inl['I4'][-1]:.0f}% "
                                         "of the elastic beam; contrast changes under "
                                         f"{pct_up(inel_max)}% of the shot noise of one tilt", "bullet": True}],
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
    f"{inl['noise_penalty_800nm']:.1f}× the shot noise power; contrast change {INEL_TXT}",
    f"20 eV slit against the absorptive model (estimate): 7.5 to 10 eV losses once per {LK['lambda_leak_nm'] / 1000:.1f} µm = 1/(1/395 − 1/435 nm); "
    f"Cc 2.7 mm, Lorentzian angles cut at 5 mrad, both assumed; error below {sci_up(leak_max)} of shot noise; "
    "the leak rate is a difference of two measurements, so its error scales as its square",
))

# ====================================================================== last slide of the piece: the images
# themselves, for the place right before "Physics: Error of Each Method"
IM = json.loads((FIG / "ladder_images.json").read_text())
assert IM["tag"] == LS["tag"], "ladder_images.json is for another run"
i_rms, i_dif, i_cor = IM["rms_over_ref"], IM["rms_diff_over_ref"], IM["correlation"]
# the take-home is what the images show: check it against the numbers
assert min(i_cor[f"r{r}_25nm"] for r in range(1, 5)) > 0.98 and max(i_dif[f"r{r}_25nm"] for r in range(1, 5)) < 0.2
assert all(round(i_rms[f"r{r}_800nm"]) == 2 for r in (1, 3)) and all(abs(i_rms[f"r{r}_800nm"] - 1) < 0.05 for r in (2, 4))
s = img
retitle(s, "Physics: Images from Each Method")
pic(s, FIG / "ladder_images.png", (GRID_X, GRID_Y, 9.0, GRID_H), "Images by method", halign="l", valign="t")
text(s, 0.67, 1.0, 7.5, 0.3, "3 µm underfocus at the lamella mid-plane, no shot noise", size=15, align="c",
     name="Images show")
text(s, 9.4, 1.6, 3.75, 0.9, [
    {"text": f"Same {IM['crop_A']:g} Å region in all panels", "bullet": True},
    {"text": "One gray scale per row", "bullet": True},
], size=16, name="Beside images")
take_home(s, "All alike at 25 nm; at 800 nm weak phase and single scattering have 2× the contrast of multislice")
notes(s, bullets_note(
    f"Contrast images (intensity over its mean, minus 1) of the same {IM['crop_A']:g} Å region of the benchmark cell, "
    "low-pass about 7 Å for display; 25, 200 and 800 nm lamellae about the same mid-plane",
    "Gray scale: each row uses ±3 rms of its absorptive multislice image, so contrast compares along a row, not "
    "between rows",
    f"25 nm: every method correlates with absorptive multislice at {min(i_cor[f'r{r}_25nm'] for r in range(1, 5)):.2f} or "
    "better in this region",
    f"800 nm: rms contrast against absorptive multislice is {i_rms['r1_800nm']:.1f}× for weak phase, "
    f"{i_rms['r3_800nm']:.1f}× for single scattering, {i_rms['r2_800nm']:.1f}× for strong phase and "
    f"{i_rms['r4_800nm']:.1f}× for multislice. Those two are first order, so scattering never depletes their "
    "unscattered beam and the contrast keeps growing with thickness",
    f"Strong phase looks similar at 800 nm, but its fine detail is wrong: correlation {i_cor['r2_800nm']:.2f}, difference "
    f"{i_dif['r2_800nm']:.2f} of the image rms; the next slide, 'Physics: Error of Each Method', shows it",
    f"Run: {RUN}; Cs 2.7 mm, 10 mrad aperture" + (" (STAND-IN, not the benchmark)" if STANDIN else ""),
))

prs.save(str(OUT))
print("wrote", OUT)
for w in WARN:
    print("WARNING", w)
