"""Copy the figures of the talk into the site, resized and compressed.

    .venv/bin/python scripts/sync_figures.py --deck <folder with the topic folders>

Every figure of the site that is not drawn by make_figures.py is one line in
FIGURES below: source path, site name, width in pixels, and how to compress
it. "chart" is a PNG with a 256 color palette, "trim" the same with its white
margins cut off, "photo" a JPEG for greyscale image panels. Sources that start with "repo:" come from this repository, the
rest from the deck folder (also read from $ICECORE_DECK).

Rerun it after a figure changes, look at `git diff --stat`, and rebuild. A
missing source is reported and the copy already on the site stays.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "assets" / "figures"

FIGURES = [
    # source, site name, width, kind
    ("scene/cell1000_slide.png", "cell-model.jpg", 1800, "photo"),
    ("hero/cell1000mip/fig_sweep_cell1000mip_rowc.png", "thickness-sweep.jpg", 2000, "photo"),
    ("hero/hero_sweep_still.png", "thickness-movie-still.jpg", 1600, "photo"),
    ("hero/hero_sweep.mp4", "thickness-movie.mp4", 1080, "movie"),
    ("hero/fig_targets_ribosome.png", "noise-ribosome.jpg", 1800, "photo"),
    ("hero/fig_targets_proteasome.png", "noise-proteasome.jpg", 1800, "photo"),
    ("noise/noise_scaling.png", "noise-scaling.png", 1900, "chart"),
    ("noise/poisson_dose.png", "poisson-dose.jpg", 1000, "photo"),
    ("noise/crossover_dose.png", "crossover-dose.png", 1200, "chart"),
    ("physics_ladder/methods/method_1_weak_phase_named.png", "method-1-weak-phase.png", 810, "chart"),
    ("physics_ladder/methods/method_2_strong_phase_named.png", "method-2-strong-phase.png", 810, "chart"),
    ("physics_ladder/methods/method_3_single_scattering_named.png", "method-3-single-scattering.png", 810, "chart"),
    ("physics_ladder/methods/method_4_multislice_named.png", "method-4-multislice.png", 810, "chart"),
    ("physics_ladder/methods/method_5_absorptive_multislice_named.png", "method-5-absorptive-multislice.png", 810, "chart"),
    ("physics_ladder/ladder_images.png", "method-images.jpg", 1605, "photo"),
    ("physics_ladder/ladder_diff.png", "method-differences.jpg", 1605, "photo"),
    ("physics_ladder/ladder_contrast.png", "method-contrast.png", 1000, "trim"),
    ("physics_ladder/convergence.png", "convergence.png", 1800, "chart"),
    ("physics_ladder/backup_weak_phase.png", "weak-phase.png", 1800, "chart"),
    ("physics_ladder/backup_strong_phase.png", "strong-phase.png", 1600, "chart"),
    ("physics_ladder/backup_multislice.png", "multiple-scattering.png", 1600, "chart"),
    ("physics_ladder/backup_inelastic.png", "absorptive.png", 1900, "chart"),
    ("sample_potential/fig_bandlimit.png", "band-limit.png", 1300, "chart"),
    ("sample_potential/fig_coarse_pixel.png", "coarse-pixels.png", 1700, "chart"),
    ("sample_potential/fig_hydrogen.png", "hydrogens.png", 1800, "chart"),
    ("sample_potential/fig_charge.png", "charges.png", 1500, "chart"),
    ("mip/fig_mip.png", "mean-inner-potential.png", 1900, "chart"),
    ("water/fig_surrogate.png", "water-surrogate.png", 1500, "chart"),
    ("protein/fig_representation.png", "protein-representation.png", 1500, "chart"),
    ("protein/fig_stamp.png", "protein-stamps.png", 1400, "chart"),
    ("beam_detection/fig_ranked.png", "beam-priorities.png", 2200, "chart"),
    ("hero/fig_aperture.png", "aperture.png", 1800, "chart"),
    ("beam_detection/fig_aberrations.png", "aberrations.png", 1600, "chart"),
    ("beam_detection/fig_incoherence.png", "incoherence.png", 1600, "chart"),
    ("beam_detection/fig_energy_filter.png", "energy-filter.png", 1500, "chart"),
    ("beam_detection/fig_detector.png", "detector.png", 1400, "chart"),
    ("motion/fig_motion_error.png", "motion-error.png", 1500, "chart"),
    ("motion/fig_cost.png", "dose-fractionation.png", 1500, "chart"),
    ("motion/fig_charging.png", "charging.png", 1500, "chart"),
    ("tilt_geometry/fig_zero_loss.png", "tilt-zero-loss.png", 1200, "chart"),
    ("tilt_geometry/fig_defocus.png", "tilt-defocus.png", 1200, "chart"),
    ("repo:forward/figs/grid_mip/rows_images.png", "sample-rows.jpg", 2000, "photo"),
]

# Rows of square tiles with a title over each: site name -> (tile size in pixels, rows of (source, title))
MONTAGES = {
    "pass-line.jpg": (520, [
        [("pass_line/tiles_eps_clean.png", "no shot noise"), ("pass_line/tiles_eps_0.png", "shot noise of one tilt"),
         ("pass_line/tiles_eps_10.png", "+ model error, 10%")],
        [("pass_line/tiles_eps_30.png", "+ model error, 30%"), ("pass_line/tiles_eps_100.png", "+ model error, 100%")]]),
    "averages.jpg": (460, [
        [("pass_line/tiles_avg_1.png", "1 particle"), ("pass_line/tiles_avg_100.png", "average of 100"),
         ("pass_line/tiles_avg_10000.png", "average of 10,000")],
        [("pass_line/tiles_res_1.png", "minus the bead model"), ("pass_line/tiles_res_100.png", "minus the bead model"),
         ("pass_line/tiles_res_10000.png", "minus the bead model")]]),
    "water-models.jpg": (460, [
        [("water/tile_continuum.png", "continuum water"),
         ("water/tile_united.png", "united-atom water"),
         ("water/tile_explicit.png", "explicit water")]]),
    "water-average.jpg": (460, [
        [("water/err_speckle_1.png", "water speckle, particle 1"), ("water/err_speckle_2.png", "water speckle, particle 2"),
         ("water/err_speckle_avg.png", "average of 100")],
        [("water/err_contrast.png", "contrast error, particle 1"), ("water/err_contrast.png", "contrast error, particle 2"),
         ("water/err_contrast.png", "average of 100")]]),
}


def projection_chart(deck, name="potential-methods.png", strip=330):
    """Chart of the four ways to build a slice potential, with the row names that the slide gives beside its sketches."""
    from matplotlib import font_manager
    from PIL import ImageDraw, ImageFont
    src = flat(deck / "sample_potential/fig_projection.png", 1800)
    im = Image.new("RGB", (src.width + strip, src.height), "white")
    im.paste(src, (strip, 0))
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="Arial", weight="bold")), 46)
    for y, text, rgb in ((0.195, "2D lookup\ntable", (34, 122, 224)), (0.42, "2D FFT", (0, 168, 132)),
                         (0.65, "2D\nintegration", (107, 74, 226)), (0.87, "3D\nintegration", (245, 116, 48))):
        draw.multiline_text((10, y * im.height), text, font=font, fill=rgb, anchor="lm", spacing=10)
    im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(OUT / name, optimize=True)


def montage(deck, name, size, rows, gap=24, head=56):
    from matplotlib import font_manager
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype(font_manager.findfont("Arial"), 32)
    w = max(len(r) for r in rows) * (size + gap) - gap
    im = Image.new("RGB", (w, len(rows) * (size + head + gap) - gap), "white")
    draw = ImageDraw.Draw(im)
    for j, row in enumerate(rows):
        x0 = (w - len(row) * (size + gap) + gap) // 2
        for i, (src, title) in enumerate(row):
            x, y = x0 + i * (size + gap), j * (size + head + gap)
            draw.text((x + size / 2, y + head / 2), title, font=font, fill=(25, 25, 25), anchor="mm")
            im.paste(flat(deck / src, size).resize((size, size), Image.LANCZOS), (x, y + head))
    im.save(OUT / name, quality=80, optimize=True, progressive=True)


def flat(path, width):
    im = Image.open(path).convert("RGBA")
    white = Image.new("RGBA", im.size, "white")
    white.alpha_composite(im)
    im = white.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    return im


def convert(src, dst, width, kind):
    if kind == "movie":
        if not shutil.which("ffmpeg"):
            sys.exit("ffmpeg is needed for the movie")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-an",
                        "-vf", f"scale={width}:-2,fps=15", "-c:v", "libx264", "-crf", "30",
                        "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(dst)], check=True)
        return
    im = flat(src, 10**6 if kind == "trim" else width)
    if kind == "trim":
        box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        im = im.crop((max(box[0] - 20, 0), max(box[1] - 20, 0), min(box[2] + 20, im.width), min(box[3] + 20, im.height)))
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if kind == "photo":
        im.save(dst, quality=84, optimize=True, progressive=True)
    else:
        im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(dst, optimize=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--deck", default=os.environ.get("ICECORE_DECK"), help="folder with the topic folders of the talk")
    ap.add_argument("--only", nargs="*", help="site names to update")
    a = ap.parse_args()
    if not a.deck:
        sys.exit("give --deck or set ICECORE_DECK")
    OUT.mkdir(parents=True, exist_ok=True)
    missing = []
    for src, name, width, kind in FIGURES:
        if a.only and name not in a.only:
            continue
        path = REPO / src[5:] if src.startswith("repo:") else Path(a.deck) / src
        if not path.exists():
            missing.append(src)
            continue
        convert(path, OUT / name, width, kind)
        print(f"{(OUT / name).stat().st_size / 1000:7.0f} kB  {name}")
    for name, (size, rows) in MONTAGES.items():
        if a.only and name not in a.only:
            continue
        gone = [s for r in rows for s, _ in r if not (Path(a.deck) / s).exists()]
        if gone:
            missing += gone
            continue
        montage(Path(a.deck), name, size, rows)
        print(f"{(OUT / name).stat().st_size / 1000:7.0f} kB  {name}")
    if not a.only or "potential-methods.png" in a.only:
        projection_chart(Path(a.deck))
        print(f"{(OUT / 'potential-methods.png').stat().st_size / 1000:7.0f} kB  potential-methods.png")
    if missing:
        sys.exit("missing sources, the old copies stay: " + ", ".join(missing))


if __name__ == "__main__":
    main()
