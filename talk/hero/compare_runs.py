"""Compare the noise-free images of two rendered runs at the thicknesses they share.

    python compare_runs.py cell1000_movie cell1000s_rowc [--lowpass 20]

Both are brought to the coarser stored pixel. For each thickness: mean intensity of each run,
correlation and relative rms difference of the contrast I/<I> - 1, raw and after the display filter.
Used to check that a mallard (CUDA) rerun reproduces the Mac benchmark before it replaces it on a slide.
"""
import argparse

import numpy as np

import common as C


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--lowpass", type=float, default=20.0, help="display filter, A (transfer 1/2)")
    args = ap.parse_args()

    ma, mb = C.load_meta(args.a), C.load_meta(args.b)
    pa, ba = C.stored_pixel(ma)
    pb, bb = C.stored_pixel(mb)
    b = max(ba, bb)
    pix = ma["dx"] * b
    common = sorted(set(ma["thicknesses"]) & set(mb["thicknesses"]))
    if not common:
        raise SystemExit("no shared thickness")
    print(f"{args.a} (bin {ba}) vs {args.b} (bin {bb}), compared at {pix:.3f} A pixels")
    print(f"{'t (nm)':>7} {'<I> a':>9} {'<I> b':>9} {'corr':>8} {'rms':>7} {'corr f':>8} {'rms f':>7}")
    worst = 1.0
    for t in common:
        ia = C.bin_image(C.load_intensity(args.a, t).astype(np.float64), b // ba)
        ib = C.bin_image(C.load_intensity(args.b, t).astype(np.float64), b // bb)
        ca, cb = C.contrast(ia), C.contrast(ib)
        fa, fb = C.gauss_lowpass(ca, pix, args.lowpass), C.gauss_lowpass(cb, pix, args.lowpass)
        r = np.corrcoef(ca.ravel(), cb.ravel())[0, 1]
        rf = np.corrcoef(fa.ravel(), fb.ravel())[0, 1]
        e = np.sqrt(np.mean((ca - cb) ** 2) / np.mean(cb ** 2))
        ef = np.sqrt(np.mean((fa - fb) ** 2) / np.mean(fb ** 2))
        worst = min(worst, r)
        print(f"{t / 10:7.1f} {ia.mean():9.6f} {ib.mean():9.6f} {r:8.5f} {e:7.2%} {rf:8.5f} {ef:7.2%}")
    print(f"lowest correlation: {worst:.5f}")


if __name__ == "__main__":
    main()
