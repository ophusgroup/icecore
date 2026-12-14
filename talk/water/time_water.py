"""Per-slice cost of the water options on one GPU, for the slides (run where the GPU is not shared).

    python time_water.py --code <snapshot>/code --calib <calib .npz> [--n 4096 --L 1000 --dz 2.5]
                         [--slices 24 --warm 4 --device cuda:0 --out <json>]

On the benchmark grid (4096^2 pixels of 0.244 A, 2.5 A slices, 1000 x 1000 A of pure water at 0.94 g/cm^3)
it times, per slice:
    make      making the water (scene's own generator, CPU, numba threads), molecules of one slice
    explicit  building the slice potential from O and H atoms (deposit + one FFT per species)
    united    the same with one united-atom scatterer per water at its oxygen
    surrogate drawing one slice of the Gaussian surrogate (random numbers on the GPU, FFT, neighbour
              correlation, inverse FFT)
    step      one multislice step (transmission + propagation), the same for every option
The GPU is synchronized around every timed call; the first --warm slices are not counted.
Uses icefwd (forward session, read-only) and the frozen scene code; no data are written except --out.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch

FORWARD = Path(__file__).resolve().parents[2] / "forward"
sys.path.insert(0, str(FORWARD))
from icefwd import physics as ph                       # noqa: E402
from icefwd.potential import WATER_UA, Grid, SliceBuilder, sync   # noqa: E402

E0 = 300e3


def med(x):
    return float(np.median(x)) if len(x) else float("nan")


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:                              # no nvidia-smi on the Mac, etc.
        return f"unavailable: {e.__class__.__name__}"


def machine_load(dev, samples=3):
    """CPU load (uptime) and, on CUDA, the use of the GPU this job got (read-only nvidia-smi queries)."""
    out = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), uptime=_run(["uptime"]), loadavg=list(os.getloadavg()),
               cpu_count=os.cpu_count())
    if not str(dev).startswith("cuda"):
        return out
    props = torch.cuda.get_device_properties(dev)
    uuid = str(getattr(props, "uuid", "") or "")
    uuid = uuid if (not uuid or uuid.startswith("GPU-")) else f"GPU-{uuid}"
    out.update(gpu_name=props.name, gpu_uuid=uuid, cuda_visible_devices=os.environ.get("CUDA_VISIBLE_DEVICES", ""))
    util = []
    for k in range(samples):
        rows = _run(["nvidia-smi", "--query-gpu=uuid,utilization.gpu,memory.used,memory.total",
                     "--format=csv,noheader,nounits"]).splitlines()
        mine = [r for r in rows if uuid and r.split(",")[0].strip() == uuid]
        if mine:
            f = [x.strip() for x in mine[0].split(",")]
            util.append(dict(util_pct=f[1], mem_used_MiB=f[2], mem_total_MiB=f[3]))
        if k < samples - 1:
            time.sleep(1.0)
    apps = _run(["nvidia-smi", "--query-compute-apps=gpu_uuid,used_memory", "--format=csv,noheader,nounits"])
    others = [r for r in apps.splitlines() if uuid and r.split(",")[0].strip() == uuid]
    out.update(gpu_samples=util, compute_processes_on_gpu=len(others))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", help="scene snapshot code folder (water.py), to make the water")
    ap.add_argument("--box", help="instead of --code: a water box from make_water_box.py (no make timing)")
    ap.add_argument("--calib", required=True, help="surrogate calibration .npz (surrogate_test.py calibrate)")
    ap.add_argument("--n", type=int, default=4096)
    ap.add_argument("--L", type=float, default=1000.0)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--slices", type=int, default=24)
    ap.add_argument("--warm", type=int, default=4)
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--device", default=os.environ.get("ICEFWD_DEVICE", "cuda:0"))
    ap.add_argument("--out", default=str(Path("~/data/icecore/talk/water/time_water.json").expanduser()))
    a = ap.parse_args()
    dev = a.device
    thick = a.slices * a.dz
    load_before = machine_load(dev)

    # ---- making the water (CPU); --box skips it and reads a box from make_water_box.py (for tests)
    if a.box:
        d = np.load(a.box)
        pos = d["pos"][d["pos"][:, 2] < thick + 2.0]
        pos = pos[: (len(pos) // 3) * 3]
        t_make, n_gen = float("nan"), len(pos) // 3
    else:
        sys.path.insert(0, a.code)
        from water import WaterGenerator
        wg = WaterGenerator(a.L, a.L, density=0.94, seed=a.seed, n_steps=20, sigma_thermal=0.05)
        chunks = list(wg.chunk_range(0.0, thick))
        wg.chunk_atoms(chunks[0])                       # compile (numba) outside the timing
        t0 = time.perf_counter()
        pos = np.concatenate([wg.chunk_atoms(ic) for ic in chunks])
        t_make = time.perf_counter() - t0
        n_gen = len(pos) // 3                          # whole chunks (127 A) are generated
    zo = pos[0::3, 2]
    keep_mol = (zo >= 0) & (zo < thick)
    pos = pos[np.repeat(keep_mol, 3)]
    n_mol = len(pos) // 3
    Z = np.tile(np.array([8, 1, 1], np.uint8), n_mol)
    order = np.argsort(pos[:, 2], kind="stable")
    pos_s, Z_s = pos[order], Z[order]
    edges = np.searchsorted(pos_s[:, 2], np.arange(a.slices + 1) * a.dz)
    edges[0], edges[-1] = 0, len(pos_s)
    O = pos[0::3]
    oord = np.argsort(O[:, 2], kind="stable")
    O_s = O[oord]
    oedges = np.searchsorted(O_s[:, 2], np.arange(a.slices + 1) * a.dz)
    oedges[0], oedges[-1] = 0, len(O_s)

    # ---- GPU parts
    g = Grid(a.n, a.L, device=dev)
    sb = SliceBuilder(g, E0, species=(1, 8, WATER_UA), bandlimit_absorption=True, inelastic=None)
    lam = ph.wavelength(E0)
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * a.dz) * g.antialias(g.q_full), dtype=torch.complex64)
    psi = torch.ones((a.n, a.n), dtype=torch.complex64, device=dev)
    c = np.load(a.calib)
    P = np.interp(g.q_full, c["q"], c["P_V"], right=0.0)
    P[0, 0] = 0.0
    amp = torch.as_tensor(np.sqrt(P) / g.dx, dtype=torch.float32, device=dev)
    rho = torch.as_tensor(np.clip(np.interp(g.q_full, c["q"], c["rho"], right=0.0), -0.99, 0.99),
                          dtype=torch.float32, device=dev)
    rho_c = torch.sqrt(1.0 - rho ** 2)
    V0 = float(c["mean_V"])
    gen = torch.Generator(device=dev).manual_seed(a.seed)

    T = {k: [] for k in ("explicit", "united", "surrogate", "step")}
    W = None
    for s in range(a.slices):
        xy, z = pos_s[edges[s]:edges[s + 1], :2], Z_s[edges[s]:edges[s + 1]]
        xyO = O_s[oedges[s]:oedges[s + 1], :2]
        sync(dev); t0 = time.perf_counter()
        spec = sb.spectra(xy, z)
        sync(dev); t1 = time.perf_counter()
        spec_u = sb.spectra(xyO, np.full(len(xyO), WATER_UA))
        sync(dev); t2 = time.perf_counter()
        w = torch.randn((a.n, a.n), generator=gen, device=dev)
        Fw = torch.fft.fft2(w)
        W = Fw if W is None else rho * W + rho_c * Fw
        V = torch.fft.ifft2(W * amp).real + V0
        sync(dev); t3 = time.perf_counter()
        psi = torch.fft.ifft2(torch.fft.fft2(psi * sb.transmission(spec)) * prop)
        sync(dev); t4 = time.perf_counter()
        del spec_u, V
        if s >= a.warm:
            T["explicit"].append(t1 - t0)
            T["united"].append(t2 - t1)
            T["surrogate"].append(t3 - t2)
            T["step"].append(t4 - t3)
    load_after = machine_load(dev)
    gpu = torch.cuda.get_device_name(dev) if str(dev).startswith("cuda") else str(dev)
    mol_per_slice = n_mol / a.slices
    out = dict(
        grid=dict(n=a.n, L=a.L, dx=a.L / a.n, dz=a.dz, slices=a.slices, warm=a.warm),
        device=gpu, cpu_threads=int(os.environ.get("NUMBA_NUM_THREADS", os.cpu_count() or 0)),
        host=socket.gethostname().split(".")[0],
        machine=f"{socket.gethostname().split('.')[0]}, {gpu}",
        molecules=n_mol, molecules_per_slice=mol_per_slice,
        make_s_total=t_make, make_molecules_generated=n_gen, make_molecules_per_s=n_gen / t_make,
        make_s_per_slice=mol_per_slice / (n_gen / t_make),
        per_slice_s={k: med(v) for k, v in T.items()},
        per_slice_s_all={k: v for k, v in T.items()},
        atoms_per_slice=dict(explicit=3 * mol_per_slice, united=mol_per_slice),
        load_before=load_before, load_after=load_after,
        note="median over slices after warm-up; GPU synchronized around each call",
    )
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))
    ps = out["per_slice_s"]
    print(f"{gpu}: {n_gen} molecules made in {t_make:.1f} s, {mol_per_slice:.0f} per slice "
          f"({out['make_s_per_slice']:.3f} s per slice, {out['make_molecules_per_s']:.3g} molecules/s)")
    print("per slice: " + ", ".join(f"{k} {v * 1e3:.1f} ms" for k, v in ps.items()))
    for k in ("load_before", "load_after"):
        print(k, json.dumps(out[k]))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
