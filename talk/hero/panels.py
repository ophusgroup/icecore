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


def noisy(I_b, dose, pixel_A, t, seed):
    rng = np.random.default_rng([seed, int(round(dose * 100)), int(t)])
    return C.poisson_counts(I_b, dose, pixel_A, rng)


def full_field(tag, doses=(None, C.TILT_DOSE, C.SERIES_DOSE), b=8, lowpass_A=20.0, seed=1):
    """{dose: [panel per thickness]}, dose None = noise free. Returns (rows, thicknesses, pixel)."""
    m = C.load_meta(tag)
    px = m["dx"] * b
    rows = {d: [] for d in doses}
    for t in m["thicknesses"]:
        I_b = C.bin_image(C.load_intensity(tag, t), b)
        for d in doses:
            img = I_b if d is None else noisy(I_b, d, px, t, seed)
            rows[d].append(C.gauss_lowpass(C.contrast(img), px, lowpass_A).astype(np.float32))
    return rows, m["thicknesses"], px


def zooms(tag, name, size_A, doses=(None, C.TILT_DOSE), b=2, lowpass_A=20.0, seed=1):
    """Crops of side size_A about a reference target; noise and filter applied on the full field first,
    so the crop has no edge effects."""
    m = C.load_meta(tag)
    px = m["dx"] * b
    tg = next(t for t in m["targets"] if t["name"] == name)
    x0, y0 = tg["center"][0], tg["center"][1]
    rows = {d: [] for d in doses}
    for t in m["thicknesses"]:
        I_b = C.bin_image(C.load_intensity(tag, t), b)
        for d in doses:
            img = I_b if d is None else noisy(I_b, d, px, t, seed)
            c = C.gauss_lowpass(C.contrast(img), px, lowpass_A)
            rows[d].append(C.crop_periodic(c, px, x0, y0, size_A).astype(np.float32))
    return rows, m["thicknesses"], px


def dose_label(d):
    if d is None:
        return "no noise"
    return f"{d:g} e/Å²"
