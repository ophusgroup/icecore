"""Non-learned water surrogate: a seeded Gaussian random field with the measured slice statistics
of our explicit water, used as the slice potential, against explicit water in multislice.

    python surrogate_test.py calibrate --box <calib box .npz> --n 512 --dz 2.5 [--device cpu]
    python surrogate_test.py explicit  --box <test box .npz>  --n 512 --dz 2.5 --thick 250 500 1000 2000
    python surrogate_test.py surrogate --calib <calib .npz> --n 512 --dz 2.5 --thick ... --seed 11 [--rho]
    python surrogate_test.py continuum --calib <calib .npz> --n 512 --dz 2.5 --thick ...

Boxes come from make_water_box.py (the scene's own water generator, pure bulk water). All runs use
the forward session's potential engine (icefwd, read-only): Kirkland potentials, cubic B-spline
deposit, 2/3-Nyquist band limit and the band-limit absorptive term, 300 kV, no inelastic term.

calibrate: per-slice statistics of the explicit water slice potential V_s (V*A):
    mean <V>, mean absorptive potential <A>, ring-averaged power spectrum P_V(q) of V_s - <V>,
    and the correlation rho(q) between neighbouring slices.
surrogate: V_s = <V> + Gaussian field with spectrum P_V(q), independent between slices, or with
    --rho an AR(1) chain V_{s+1}(q) = rho(q) V_s(q) + sqrt(1 - rho^2) W(q) (neighbour correlation);
    A_s = <A> (uniform). Drawn from --seed.
continuum: V_s = <V>, A_s = <A> (uniform water, no fluctuations).
Every mode saves the exit-wave statistics at each thickness (see wave_stats) to --out.
Device and data paths are arguments; nothing is tied to the Apple GPU.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

FORWARD = Path(__file__).resolve().parents[2] / "forward"
sys.path.insert(0, str(FORWARD))
from icefwd import metrics as M            # noqa: E402
from icefwd import physics as ph           # noqa: E402
from icefwd.optics import Optics           # noqa: E402
from icefwd.potential import Grid, SliceBuilder   # noqa: E402

OUT = Path("~/data/icecore/talk/water/surrogate").expanduser()
BANDS = M.BANDS
E0 = 300e3


def slices_of_box(box, dz):
    d = np.load(box)
    pos, Z, L, thick = d["pos"], d["Z"], float(d["L"]), float(d["thick"])
    zo = pos[:, 2]
    order = np.argsort(zo, kind="stable")
    pos, Z, zo = pos[order], Z[order], zo[order]
    ns = int(round(thick / dz))
    edges = np.searchsorted(zo, np.arange(ns + 1) * dz)
    # atoms just outside [0, thick) (hydrogens of face molecules) go to the first or last slice
    edges[0], edges[-1] = 0, len(zo)
    for s in range(ns):
        yield s, pos[edges[s]:edges[s + 1], :2], Z[edges[s]:edges[s + 1]]


class Engine:
    def __init__(self, n, L, dz, device):
        self.g = Grid(n, L, device=device)
        self.sb = SliceBuilder(self.g, E0, species=(1, 8), bandlimit_absorption=True, inelastic=None)
        lam = ph.wavelength(E0)
        g = self.g
        self.prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * dz) * g.antialias(g.q_full),
                             dtype=torch.complex64)
        self.aa = g.tensor(g.antialias(g.q_full))
        self.sigma = self.sb.sigma
        self.dz = dz
        self.psi = torch.ones((n, n), dtype=torch.complex64, device=device)

    def step_real(self, V, A):
        """One slice from real-space potential V (V*A) and absorptive potential A."""
        t = torch.polar(torch.exp(-0.5 * A), V * self.sigma)
        t = torch.fft.ifft2(torch.fft.fft2(t) * self.aa)
        self.psi = torch.fft.ifft2(torch.fft.fft2(self.psi * t) * self.prop)

    def step_spec(self, spec):
        self.psi = torch.fft.ifft2(torch.fft.fft2(self.psi * self.sb.transmission(spec)) * self.prop)


def ring_setup(n, dx):
    idx, qc, edges = M.ring_bins(n, dx)          # bins of width 1/L up to Nyquist
    return idx, qc, len(qc)


def wave_stats(psi, n, dx, t, optics, idx, qc, nb):
    """Exit-wave statistics of one thickness: transmission inside the aperture, diffuse spectrum,
    image (contrast) spectrum at the benchmark optics, band means, amplitude and phase histograms."""
    lam = ph.wavelength(E0)
    q = np.sqrt(np.fft.fftfreq(n, dx)[:, None] ** 2 + np.fft.fftfreq(n, dx)[None, :] ** 2)
    dq = 1.0 / (n * dx)
    F = np.fft.fft2(psi)
    ap = optics.aperture(q, dq)
    psi_ap = np.fft.ifft2(F * ap)
    # image at 3 um underfocus referenced to the mid-plane of the slab
    back = np.exp(-1j * math.pi * lam * q ** 2 * (-t / 2.0))
    I = np.abs(np.fft.ifft2(F * back * optics.transfer(q, dq))) ** 2
    c = I / I.mean() - 1.0
    out = dict(
        I_total=float(np.mean(np.abs(psi) ** 2)),
        T_ap=float(np.mean(np.abs(psi_ap) ** 2)),
        I_mean=float(I.mean()),
        psd_wave=M.radial_psd(psi_ap - psi_ap.mean(), dx, idx, nb),
        psd_img=M.radial_psd(c, dx, idx, nb),
        coherent=float(np.abs(psi.mean()) ** 2),
    )
    for name, (lo, hi) in BANDS.items():
        out[f"band_{name}_img"] = M.band_mean(out["psd_img"], qc, lo, hi)
        out[f"band_{name}_wave"] = M.band_mean(out["psd_wave"], qc, lo, hi)
    # amplitude and phase of the aperture-limited wave, phase relative to the mean wave
    m = psi_ap.mean()
    amp = np.abs(psi_ap) / np.sqrt(np.mean(np.abs(psi_ap) ** 2))
    ph_ = np.angle(psi_ap * np.conj(m))
    out["hist_amp"] = np.histogram(amp, bins=120, range=(0, 3))[0]
    out["hist_phase"] = np.histogram(ph_, bins=120, range=(-math.pi, math.pi))[0]
    out["amp_moments"] = np.array([amp.mean(), amp.std(), np.mean((amp - amp.mean()) ** 3) / amp.std() ** 3])
    out["phase_std"] = float(ph_.std())
    return out


def save(tag, a, stats, extra):
    OUT.mkdir(parents=True, exist_ok=True)
    flat = dict(thick=np.array(a.thick), n=a.n, dz=a.dz, info=json.dumps(extra))
    for t, s in stats.items():
        for k, v in s.items():
            flat[f"{k}_{int(t)}"] = np.asarray(v)
    f = OUT / f"{tag}.npz"
    np.savez(f, **flat)
    print("wrote", f, json.dumps(extra), flush=True)


def run_waves(a, eng, step_iter, tag, extra):
    g = eng.g
    idx, qc, nb = ring_setup(g.n, g.dx)
    optics = Optics()
    stats = {}
    t0 = time.time()
    want = sorted(a.thick)
    s = 0
    for s in step_iter:
        z = (s + 1) * a.dz
        for t in want:
            if abs(z - t) < 1e-6:
                stats[t] = wave_stats(eng.psi.cpu().numpy().astype(np.complex128), g.n, g.dx, t, optics, idx, qc, nb)
                print(f"{tag}: {t / 10:g} nm  T_ap {stats[t]['T_ap']:.4f}  {time.time() - t0:.1f} s", flush=True)
        if z >= want[-1] - 1e-6:
            break
    extra = dict(extra, seconds=time.time() - t0, q=None)
    stats_q = {t: dict(st, q=qc) for t, st in stats.items()}
    save(tag, a, stats_q, extra)


def cmd_calibrate(a):
    box = Path(a.box)
    d = np.load(box)
    L = float(d["L"])
    eng = Engine(a.n, L, a.dz, a.device)
    g = eng.g
    idx, qc, nb = ring_setup(g.n, g.dx)
    sumP = np.zeros(nb)
    sumX = np.zeros(nb)
    meanV, meanA, m4 = [], [], []
    prevF = None
    ns = 0
    t0 = time.time()
    for s, xy, Z in slices_of_box(box, a.dz):
        spec = eng.sb.spectra(xy, Z)
        V = eng.sb.real(spec["V"]).cpu().numpy().astype(np.float64)
        A = eng.sb.real(spec["A"]).cpu().numpy().astype(np.float64)
        meanV.append(V.mean())
        meanA.append(A.mean())
        dV = V - V.mean()
        m4.append(np.mean(dV ** 4) / np.mean(dV ** 2) ** 2)
        F = np.fft.fft2(dV)
        sumP += M._ring_mean(np.abs(F) ** 2 * g.dx ** 2 / F.size, idx, nb)[0]
        if prevF is not None:
            sumX += M._ring_mean((F * np.conj(prevF)).real * g.dx ** 2 / F.size, idx, nb)[0]
        prevF = F
        ns += 1
    P = sumP / ns
    X = sumX / max(ns - 1, 1)
    rho = np.where(P > 0, X / np.maximum(P, 1e-300), 0.0)
    out = OUT / f"calib_{box.stem}_n{a.n}_dz{a.dz:g}.npz"
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(out, q=qc, P_V=P, rho=rho, mean_V=np.mean(meanV), mean_A=np.mean(meanA), std_meanV=np.std(meanV),
             kurtosis_V=np.mean(m4), slices=ns, L=L, n=a.n, dz=a.dz, box=str(box), seconds=time.time() - t0)
    print(f"wrote {out}: {ns} slices, <V> {np.mean(meanV):.3f} V*A per slice, <A> {np.mean(meanA):.3e}, "
          f"kurtosis {np.mean(m4):.1f}, {time.time() - t0:.1f} s")


def cmd_explicit(a):
    box = Path(a.box)
    L = float(np.load(box)["L"])
    eng = Engine(a.n, L, a.dz, a.device)

    def it():
        for s, xy, Z in slices_of_box(box, a.dz):
            eng.step_spec(eng.sb.spectra(xy, Z))
            yield s
    run_waves(a, eng, it(), f"explicit_{box.stem}_n{a.n}", dict(mode="explicit", box=str(box)))


def _calib(a):
    c = np.load(a.calib)
    return c, float(c["L"])


def cmd_surrogate(a):
    c, L = _calib(a)
    eng = Engine(a.n, L, a.dz, a.device)
    g = eng.g
    qf = g.q_full
    # spectrum on the full grid by interpolation of the ring average, zero outside the band limit
    P = np.interp(qf, c["q"], c["P_V"], right=0.0)
    P[0, 0] = 0.0
    amp = torch.as_tensor(np.sqrt(P) / g.dx, dtype=torch.float32, device=g.device)
    rho_np = np.clip(np.interp(qf, c["q"], c["rho"], right=0.0), -0.99, 0.99) if a.rho else np.zeros_like(qf)
    rho = torch.as_tensor(rho_np, dtype=torch.float32, device=g.device)
    rho_c = torch.sqrt(1.0 - rho ** 2)
    V0 = float(c["mean_V"])
    A0 = torch.full((g.n, g.n), float(c["mean_A"]), dtype=torch.float32, device=g.device)
    gen = torch.Generator(device="cpu").manual_seed(int(a.seed))
    ns = int(round(max(a.thick) / a.dz))

    def it():
        W = None
        for s in range(ns):
            w = torch.randn((g.n, g.n), generator=gen).to(g.device)
            Fw = torch.fft.fft2(w)
            W = Fw if W is None else rho * W + rho_c * Fw
            V = torch.fft.ifft2(W * amp).real + V0
            eng.step_real(V, A0)
            yield s
    tag = f"surrogate{'_rho' if a.rho else ''}_seed{a.seed}_n{a.n}"
    run_waves(a, eng, it(), tag, dict(mode="surrogate", rho=bool(a.rho), seed=a.seed, calib=str(a.calib)))


def cmd_continuum(a):
    c, L = _calib(a)
    eng = Engine(a.n, L, a.dz, a.device)
    g = eng.g
    V = torch.full((g.n, g.n), float(c["mean_V"]), dtype=torch.float32, device=g.device)
    A = torch.full((g.n, g.n), float(c["mean_A"]), dtype=torch.float32, device=g.device)
    ns = int(round(max(a.thick) / a.dz))

    def it():
        for s in range(ns):
            eng.step_real(V, A)
            yield s
    run_waves(a, eng, it(), f"continuum_n{a.n}", dict(mode="continuum", calib=str(a.calib)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["calibrate", "explicit", "surrogate", "continuum"])
    ap.add_argument("--box")
    ap.add_argument("--calib")
    ap.add_argument("--n", type=int, default=512)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--thick", type=float, nargs="+", default=[250.0, 500.0, 1000.0, 2000.0])
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--rho", action="store_true")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default=None)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    global OUT
    if a.out:
        OUT = Path(a.out).expanduser()
    dict(calibrate=cmd_calibrate, explicit=cmd_explicit, surrogate=cmd_surrogate, continuum=cmd_continuum)[a.mode](a)


if __name__ == "__main__":
    main()
