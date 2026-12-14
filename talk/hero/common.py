"""Shared paths, style and image helpers for the hero slides (thickness sweep of one lamella).

Data root: $ICECORE_DATA (default ~/data/icecore). Rendered images go to
$ICECORE_DATA/talk/hero/<tag>/, figures to $HERO_FIGS (default Talks/2026_CZI_cryoET/hero).
Image arrays follow the forward session's convention: img[ix, iy], x = ix * dx.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
RUNS = DATA / "forward" / "runs"
CACHE = DATA / "talk" / "hero"
FIGS = Path(os.environ.get("HERO_FIGS", "~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/hero")).expanduser()

INK, INK2 = "#191919", "#666666"
TILT_DOSE = 3.0        # e/A^2 per tilt image


def style(size=14):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in ("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf"):
        p = Path("/System/Library/Fonts/Supplemental") / f
        if p.exists():
            font_manager.fontManager.addfont(str(p))
    plt.rcParams.update({
        "font.family": ["Arial", "DejaVu Sans"], "font.size": size, "text.color": INK,
        "savefig.dpi": 300, "figure.facecolor": "white", "savefig.facecolor": "white",
    })
    return plt


def run_dir(arg: str) -> Path:
    """A run folder path, or a tag under $ICECORE_DATA/forward/runs."""
    p = Path(arg).expanduser()
    return p if p.exists() else RUNS / arg


def cache_dir(tag: str) -> Path:
    return CACHE / tag


def load_meta(tag: str) -> dict:
    return json.loads((cache_dir(tag) / "meta.json").read_text())


def stored_pixel(meta: dict) -> tuple[float, int]:
    """Pixel of the saved images (A) and their binning relative to the simulation grid."""
    b = int(meta.get("stored_bin", 1))
    return meta["dx"] * b, b


def load_intensity(tag: str, t: float) -> np.ndarray:
    """Noise-free intensity image (incident beam = 1) at thickness t in A, as saved (see stored_pixel)."""
    m = load_meta(tag)
    return np.load(cache_dir(tag) / m["files"][str(int(t))])


def defocus_label(meta: dict) -> str:
    """'3 µm underfocus' from the optics of a rendered run (defocus_A > 0 is underfocus, at the mid-plane)."""
    d = float(meta["optics"]["defocus_A"])
    if d == 0:
        return "in focus"
    return f"{abs(d) / 1e4:g} µm {'underfocus' if d > 0 else 'overfocus'}"


def bin_image(img: np.ndarray, b: int) -> np.ndarray:
    """Mean over b x b blocks (what a detector with b times larger pixels records)."""
    if b == 1:
        return img
    n0, n1 = img.shape[0] // b * b, img.shape[1] // b * b
    return img[:n0, :n1].reshape(n0 // b, b, n1 // b, b).mean(axis=(1, 3))


def poisson_counts(I_binned: np.ndarray, dose: float, pixel_A: float, rng) -> np.ndarray:
    """Counts per binned pixel at `dose` e/A^2 incident: Poisson(dose * pixel^2 * I).
    A sum of independent Poisson pixels is Poisson of the summed mean, so drawing on the binned
    image is the same in distribution as drawing on native pixels and then binning."""
    return rng.poisson(dose * pixel_A ** 2 * I_binned).astype(np.float32)


def contrast(img: np.ndarray) -> np.ndarray:
    return img / img.mean() - 1.0


def gauss_lowpass(img: np.ndarray, pixel_A: float, res_A: float) -> np.ndarray:
    """Gaussian low-pass whose transfer is 1/2 at q = 1/res_A (periodic image)."""
    if not res_A:
        return img
    qx = np.fft.fftfreq(img.shape[0], d=pixel_A)
    qy = np.fft.fftfreq(img.shape[1], d=pixel_A)
    q2 = qx[:, None] ** 2 + qy[None, :] ** 2
    s2 = (1.0 / res_A) ** 2 / (2 * np.log(2))
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-0.5 * q2 / s2)).real


def crop_periodic(img: np.ndarray, pixel_A: float, x0: float, y0: float, size_A: float) -> np.ndarray:
    """Square crop of side size_A centred on (x0, y0) in A, wrapping across the periodic edges."""
    m = int(round(size_A / pixel_A))
    ix = (np.arange(m) + int(round(x0 / pixel_A)) - m // 2) % img.shape[0]
    iy = (np.arange(m) + int(round(y0 / pixel_A)) - m // 2) % img.shape[1]
    return img[np.ix_(ix, iy)]


def symmetric_limit(images, pct=99.5) -> float:
    """One grey scale for a row: +-the pct percentile of |value| pooled over all panels."""
    return float(np.percentile(np.abs(np.concatenate([np.ravel(a) for a in images])), pct))


def scale_bar(ax, n_px, pixel_A, length_nm, label=True, size=12, color="white", pad=0.05, lw=None):
    """Scale bar in the lower right of an image axis drawn with imshow(origin='lower') of n_px pixels."""
    L = length_nm * 10.0 / pixel_A
    x1 = n_px * (1 - pad)
    y = n_px * pad
    ax.plot([x1 - L, x1], [y, y], color=color, lw=lw or 3.0, solid_capstyle="butt")
    if label:
        ax.text(x1 - L / 2, y + n_px * 0.025, f"{length_nm:g} nm", color=color, ha="center", va="bottom",
                fontsize=size)


def clean_axis(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
