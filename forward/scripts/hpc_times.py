"""One table of GPU-workstation (HPC) times for the deck, from the clean L40S runs we already have.

    python scripts/hpc_times.py

No new timing runs. Sources (all under runs/):
  cell1000mip_rowc/cost.json   row (c) pass with the bonding correction, two seeds, water cached,
                               one L40S with nothing else on its GPU: per-stage times for one
                               nested pass (3200 slices of 2.5 A, 25 to 800 nm, 12 waves)
  cell1000m_rowc/cost.json     the same pass with isolated atoms and the water made in the run
  cost_mac/cost_table.json     each rung timed alone per thickness on the M3 Max GPU (clean)

Per-image numbers are for one 200 nm image of the benchmark cell (4096^2 pixels of 0.244 A,
800 slices of 2.5 A, atoms already made). Each row is labelled:
  derived   measured L40S stage times divided out per slice (or per atom) and scaled to 200 nm
  estimate  L40S value not timed; taken from the Mac time and a Mac to L40S ratio
Writes hpc_times.json next to the forward README.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from icefwd.paths import RUNS

OUT = Path(__file__).resolve().parents[1] / "hpc_times.json"
T_NM = 200.0
SLICE_A = 2.5


def mean_timings(tag):
    c = json.loads((RUNS / tag / "cost.json").read_text())
    keys = c[0]["timings_s"].keys()
    t = {k: float(np.mean([s["timings_s"][k] for s in c])) for k in keys}
    wall = float(np.mean([s["wall_s"] for s in c]))
    untimed = float(np.mean([s["wall_s"] - sum(s["timings_s"].values()) for s in c]))
    atoms = float(np.mean([float(s["atoms"]) for s in c]))
    return t, wall, untimed, atoms


def main():
    t, wall, untimed, atoms = mean_timings("cell1000mip_rowc")
    t_iso, wall_iso, untimed_iso, _ = mean_timings("cell1000m_rowc")
    mac = json.loads((RUNS / "cost_mac" / "cost_table.json").read_text())
    row = next(r for r in mac["rows"] if r["thickness_nm"] == T_NM)
    n_pass = int(round(8000.0 / SLICE_A))                       # slices of the 800 nm lamella
    thick_nm = [25, 50, 100, 200, 400, 800]
    wave_steps = 2 * sum(int(round(10 * x / SLICE_A)) for x in thick_nm)   # 2 waves per thickness
    n = int(round(10 * T_NM / SLICE_A))
    atoms_img = float(row["atoms"])

    per = dict(
        potential_ms_per_slice=1e3 * t["potential"] / n_pass,
        transmission_ms_per_slice=1e3 * t["transmission"] / (2 * n_pass),   # one per slice per wave type
        propagation_ms_per_slice=1e3 * t["multislice"] / wave_steps,
        binning_ns_per_atom=1e9 * t["scene_bin"] / atoms,
    )
    bin_s = per["binning_ns_per_atom"] * 1e-9 * atoms_img
    pot_s = per["potential_ms_per_slice"] * 1e-3 * n
    trans_s = per["transmission_ms_per_slice"] * 1e-3 * n
    prop_s = per["propagation_ms_per_slice"] * 1e-3 * n
    r5 = bin_s + pot_s + trans_s + prop_s
    ratio = row["rung5_s"] / r5                                      # Mac / L40S for the same image
    # like for like (isolated atoms on both machines; the Mac table predates the bonding correction)
    r5_iso = (1e9 * t_iso["scene_bin"] / atoms * 1e-9 * atoms_img
              + (t_iso["potential"] / n_pass + t_iso["transmission"] / (2 * n_pass)
                 + t_iso["multislice"] / wave_steps) * n)
    r4 = r5 * row["rung4_s"] / row["rung5_s"]
    rungs = {
        "1 weak phase": dict(l40s_s=row["rung1_s"] / ratio, mac_s=row["rung1_s"], label="estimate",
                             how=f"Mac time / {ratio:.1f} (the Mac to L40S ratio of rung 5)"),
        "2 strong phase": dict(l40s_s=row["rung2_s"] / ratio, mac_s=row["rung2_s"], label="estimate",
                               how=f"Mac time / {ratio:.1f}"),
        "3 single scattering": dict(l40s_s=row["rung3_s"] / ratio, mac_s=row["rung3_s"], label="estimate",
                                    how=f"Mac time / {ratio:.1f}"),
        "4 multislice": dict(l40s_s=r4, mac_s=row["rung4_s"], label="estimate",
                             how="rung 5 times the Mac ratio rung 4 / rung 5 "
                                 f"({row['rung4_s'] / row['rung5_s']:.2f}): no zero-loss channel"),
        "5 absorptive multislice": dict(l40s_s=r5, mac_s=row["rung5_s"], label="derived",
                                        how="L40S stage times of the row (c) pass, per slice, times 800 slices, "
                                            "plus atom binning per atom"),
    }
    water_pass = untimed_iso - untimed                              # made in the run minus cached
    water = dict(
        l40s_s_800nm_pass=water_pass,
        l40s_s_200nm=water_pass * T_NM / 800.0,
        l40s_s_200nm_from_25nm_test=18.0 * T_NM / 25.0,
        label="derived",
        how="untimed wall time of the isolated-atom pass, which made its water (cell1000m_rowc), minus that of "
            "the bonding-corrected pass, which read it from the cache (cell1000mip_rowc), scaled linearly from "
            "800 to 200 nm; the 25 nm test on the same machine (18 s) scales to a similar value",
        threads="32 CPU threads (numba), no GPU")
    out = dict(
        machine="one NVIDIA L40S GPU (46 GB) with 32 CPU threads, nothing else on its GPU",
        image=f"one {T_NM:g} nm image of the benchmark cell, 4096^2 pixels of 0.244 A, {SLICE_A:g} A slices, "
              "atoms already made, bonding correction on",
        rungs=rungs,
        rung_ratios_to_weak_phase={k: v["l40s_s"] / rungs["1 weak phase"]["l40s_s"] for k, v in rungs.items()},
        mac_over_l40s_rung5=ratio,
        mac_over_l40s_rung5_isolated_atoms=row["rung5_s"] / r5_iso,
        rung_note="Only rung 5 is derived from L40S timings. Rungs 1 to 4 take the Mac time times the L40S/Mac "
                  "ratio of rung 5, so their ratios to each other are the Mac ratios. The Mac table used isolated "
                  "atoms; the L40S rung 5 has the bonding correction (its potential is 18% slower), and the scaling "
                  "assumes the same holds for every rung. Expect about 2x either way for rungs 1 to 4.",
        stages_200nm_rung5=dict(binning_atoms_s=bin_s, potential_s=pot_s, transmission_s=trans_s,
                                propagation_s=prop_s, label="derived"),
        per_slice=dict(per, all_in_ms=1e3 * r5 / n,
                       grid_work_ms=per["potential_ms_per_slice"] + per["transmission_ms_per_slice"]
                       + per["propagation_ms_per_slice"], label="derived"),
        potential_bonding_vs_isolated=t["potential"] / t_iso["potential"],
        water=water,
        scene=dict(s=20.0, label="not timed on the workstation",
                   how="build_scene.py for the 100 nm field, about 20 s on the Mac CPU (scene session); "
                       "CPU only, so expect similar or less on the workstation"),
        explicit_h_vs_united_atom=dict(
            l40s_more_pct=100 * ((7.9 + 16.4 + 9.2) / (3.3 + 16.2 + 9.2) - 1), label="estimate",
            l40s_more_pct_vs_full_slice=100 * (1e3 * r5 / n / (1e3 * r5 / n - (7.9 + 16.4 - 3.3 - 16.2)) - 1),
            mac_measured_more_pct=100 * (83.3 / 82.3 - 1),
            how="separately timed L40S slice potentials (hydrogen_study_mip): water 7.9 ms explicit against "
                "3.3 ms united atom, macromolecules 16.4 against 16.2 ms, plus one 9.2 ms transmission and "
                "propagation step per slice that both share (water_timing): 33.5 against 28.7 ms per slice. "
                "Not timed as one whole run on the L40S. The whole multislice on the Mac GPU (h_cost, 100 nm) "
                "measured 83.3 against 82.3 ms per slice, 1% more."),
        other_cpu=dict(s_per_800nm_pass=untimed, s_200nm_upper=untimed * T_NM / 800.0, label="derived, upper bound",
                       how="untimed part of the cached pass: reading the water cache, turning the scene into atoms, "
                           "start-up and saving"),
        full_pass=dict(cached_water_s=wall, water_made_s=wall + water_pass, water_made_measured_isolated_s=wall_iso,
                       note="row (c), 25 to 800 nm nested, all five rungs, 12 waves, one water arrangement; "
                            "untimed overhead with a cache (reading the water and scene, start-up, saving) "
                            f"{untimed:.0f} s"),
        sources=["runs/cell1000mip_rowc/cost.json", "runs/cell1000m_rowc/cost.json",
                 "runs/cost_mac/cost_table.json", "README: L40S 25 nm test", "hydrogen_study_mip, water_timing"],
    )
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
