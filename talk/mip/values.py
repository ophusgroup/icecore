"""Literature values of the mean inner potential of water and ice, as reported, and their scaling to 0.94 g/cm^3.

Each value is scaled with MIP proportional to mass density: v094 = v * 0.94 / rho. Where a paper's density comes from
another paper, the comment says so. Full citations and status are in literature.md.
"""
from __future__ import annotations

import common as C

COLORS = {"iam": C.INK, "meas": C.BLUE, "dft": C.ORANGE, "sim": C.GREEN}
REC_ERR = 0.18        # V; the measurement (0.19 V at 0.997 g/cm^3) scaled to 0.94; 0.20 V with the +-0.02 g/cm^3 density

# label, group, list of (value V, 1 sigma V, density g/cm^3) plotted on one row
RAW = [
    ("Isolated atoms, no bonding\n(Kirkland scattering factors)", "iam", [(None, 0.0, C.RHO_WATER_MEAS)]),
    # Yesibolati et al. PRL 2020, nanochannel thickness method, liquid water at 25 C [R]
    ("Liquid water, holography\nYesibolati et al. 2020", "meas", [(4.48, 0.19, 0.997)]),
    # Harscher and Lichte 1998, 3.5 +- 1.2 V on vitreous ice at 0.94 g/cm^3 [S: Yesibolati et al. 2020, Table I]
    ("Vitreous ice, holography\nHarscher and Lichte 1998", "meas", [(3.5, 1.2, 0.94)]),
    # Remsing et al. JPCL 2014: 3.84 V bulk + 0.48 V surface dipole, at 1 g/cm^3 [S: Yesibolati et al. 2020]
    ("Calculated with core electrons\nRemsing et al. 2014", "dft", [(4.32, 0.20, 1.0)]),
    # Values at 1 g/cm^3 from Yesibolati et al. Table I (their density correction):
    # Leung 2010 3.94, Kathmann et al. 2009 erratum 3.87, Sellner and Kathmann 2014 3.8, Pham et al. 2014 ~3.4
    ("Calculated, no core electrons or low\ndensity: Kathmann, Leung, Pham, Sellner", "dft",
     [(3.94, 0.0, 1.0), (3.87, 0.0, 1.0), (3.8, 0.0, 1.0), (3.4, 0.0, 1.0)]),
]


def rows(iam_ice):
    out = []
    for label, group, pts in RAW:
        vals = []
        for v, e, rho in pts:
            if v is None:
                v = iam_ice * rho / C.RHO_ICE
            s = C.RHO_ICE / rho
            vals.append({"v": v, "e": e, "rho": rho, "v094": v * s, "e094": e * s})
        out.append({"label": label, "group": group, "points": vals})
    return out


# Bonded solids: measured or calculated MIP over isolated atoms (Kirkland f(0), our calculation at the density named).
# label, group, list of (ratio, 1 sigma). Sources and densities in literature.md.
FACTOR_COLORS = {"meas": C.BLUE, "rheed": C.GREEN, "dft": C.ORANGE}
FACTORS = [
    # 4.48 +- 0.19 V / 4.865 V at 0.997 g/cm^3 [R]
    ("Liquid water, holography\nYesibolati et al. 2020", "meas", [(None, None)]),
    # 6.48 +- 0.24 V at 5.3 K / 7.07 V at 1.05 g/cm^3 (room-temperature density; colder is denser, so this is an upper
    # bound: 0.89 at 1.08 g/cm^3) [R abstract]
    ("Polystyrene at 5 K, holography\nLu et al. 2026", "meas", [(6.48 / 7.072, 0.24 / 7.072)]),
    # 5.55 +- 0.07 V at room temperature / 7.07 V at 1.05 g/cm^3 [R abstract]
    ("Polystyrene at 300 K, holography\nLu et al. 2026", "meas", [(5.55 / 7.072, 0.07 / 7.072)]),
    # 9.09 V at 1.75 g/cm^3 / 10.55 V [R abstract]
    ("Amorphous carbon, holography\nWanner et al. 2006", "meas", [(9.09 / 10.550, 0.0)]),
    # RHEED Kikuchi patterns: anthracene 5.9 +- 0.3 V / 8.18 V at 1.25 g/cm^3; naphthalene 5.4 +- 0.3 V / 7.56 V at
    # 1.145 g/cm^3 (densities ours, the lower end of handbook values, so the ratios are upper ends) [R abstract]
    ("Anthracene, naphthalene, RHEED\nLunt et al. 2009", "rheed", [(5.9 / 8.181, 0.3 / 8.181), (5.4 / 7.560, 0.3 / 7.560)]),
    # carbamazepine crystal, periodic DFT: sum |F_DFT| / sum |F_IAM| over d = 8.5 to 1.5 A, not a q = 0 ratio [R]
    ("Organic crystal, DFT\nGruza et al. 2020", "dft", [(0.92, 0.0)]),
    # Si, Ge, III-V: DFT MIP "approximately 10% smaller" than isolated atoms [R abstract]
    ("Si, Ge and III-V crystals, DFT\nKruse et al. 2006", "dft", [(0.90, 0.0)]),
]
