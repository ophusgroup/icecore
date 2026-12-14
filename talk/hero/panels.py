"""Display panels shared by the sweep figure, the zoom figure and the movie.

Every panel is a contrast image c = I/<I> - 1 of the zero-loss image, binned to the display pixel and
low-pass filtered with the same Gaussian (transfer 1/2 at `lowpass_A`). Noisy panels draw Poisson counts
from the binned noise-free intensity at the stated dose (incident electrons per A^2), with a fixed seed
per dose and thickness so a re-render gives the same noise.
"""
from __future__ import annotations

import numpy as np

import common as C

DEFAULT = dict(bin=8, lowpass_A=20.0, seed=1)
BENCHMARK_A = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)


def pick(m, thick):
    """Thicknesses to show: `thick` (A) if given, else the six benchmark ones when the run has them all."""
    have = [float(t) for t in m["thicknesses"]]
    if thick:
        return [t for t in have if any(abs(t - float(x)) < 1e-3 for x in thick)]
    six = [t for t in have if any(abs(t - x) < 1e-3 for x in BENCHMARK_A)]
    return six if len(six) == len(BENCHMARK_A) else have


def noisy(I_b, dose, pixel_A, t, seed):
    rng = np.random.default_rng([seed, int(round(dose * 100)), int(t)])
    return C.poisson_counts(I_b, dose, pixel_A, rng)


def binning(m, b):
    """Extra binning of the saved images to reach b times the simulation pixel, and the resulting pixel."""
    p0, sb = C.stored_pixel(m)
    be = max(1, int(round(b / sb)))
    return be, p0 * be


def full_field(tag, doses=(None, C.TILT_DOSE, C.SERIES_DOSE), b=8, lowpass_A=20.0, seed=1, thick=None, all_thick=False):
    """{dose: [panel per thickness]}, dose None = noise free; b is relative to the simulation pixel.
    Returns (rows, thicknesses, pixel)."""
    m = C.load_meta(tag)
    b, px = binning(m, b)
    th = [float(t) for t in m["thicknesses"]] if all_thick else pick(m, thick)
    rows = {d: [] for d in doses}
    for t in th:
        I_b = C.bin_image(C.load_intensity(tag, t), b)
        for d in doses:
            img = I_b if d is None else noisy(I_b, d, px, t, seed)
            rows[d].append(C.gauss_lowpass(C.contrast(img), px, lowpass_A).astype(np.float32))
    return rows, th, px


def zooms(tag, name, size_A, doses=(None, C.TILT_DOSE), b=2, lowpass_A=20.0, seed=1, thick=None):
    """Crops of side size_A about a reference target; noise and filter applied on the full field first,
    so the crop has no edge effects."""
    m = C.load_meta(tag)
    b, px = binning(m, b)
    tg = next(t for t in m["targets"] if t["name"] == name)
    x0, y0 = tg["center"][0], tg["center"][1]
    th = pick(m, thick)
    rows = {d: [] for d in doses}
    for t in th:
        I_b = C.bin_image(C.load_intensity(tag, t), b)
        for d in doses:
            img = I_b if d is None else noisy(I_b, d, px, t, seed)
            c = C.gauss_lowpass(C.contrast(img), px, lowpass_A)
            rows[d].append(C.crop_periodic(c, px, x0, y0, size_A).astype(np.float32))
    return rows, th, px


def dose_label(d):
    if d is None:
        return "no noise"
    return f"{d:g} e/Å²"
