"""Literature values of the mean inner potential of water and ice, as reported, and their scaling to 0.94 g/cm^3.

Each value is scaled with MIP proportional to mass density: v094 = v * 0.94 / rho. Where a paper's density comes from
another paper, the comment says so. Full citations and status are in literature.md.
"""
from __future__ import annotations

import common as C

COLORS = {"iam": C.INK, "meas": C.BLUE, "dft": C.ORANGE, "sim": C.GREEN}
REC_ERR = 0.20        # V; measurement 0.18 V at 0.94 g/cm^3 plus the liquid to vitreous transfer

# label, group, list of (value V, 1 sigma V, density g/cm^3) plotted on one row
RAW = [
    ("Isolated atoms, our model\n(Kirkland scattering factors)", "iam", [(None, 0.0, C.RHO_ICE)]),
    # Yesibolati et al. PRL 2020, nanochannel thickness method, liquid water at 25 C [R]
    ("Liquid water, holography\nYesibolati et al. 2020", "meas", [(4.48, 0.19, 0.997)]),
    # Harscher and Lichte 1998, 3.5 +- 1.2 V on vitreous ice at 0.94 g/cm^3 [S: Yesibolati et al. 2020, Table I]
    ("Vitreous ice, holography\nHarscher and Lichte 1998", "meas", [(3.5, 1.2, 0.94)]),
    # Remsing et al. JPCL 2014: 3.84 V bulk + 0.48 V surface dipole, at 1 g/cm^3 [S: Yesibolati et al. 2020]
    ("DFT, core and surface terms\nRemsing et al. 2014", "dft", [(4.32, 0.20, 1.0)]),
    # Values at 1 g/cm^3 from Yesibolati et al. Table I (their density correction):
    # Leung 2010 3.94, Kathmann et al. 2009 erratum 3.87, Sellner and Kathmann 2014 3.8, Pham et al. 2014 ~3.4
    ("Other DFT, 2009 to 2014\nKathmann, Leung, Pham, Sellner", "dft",
     [(3.94, 0.0, 1.0), (3.87, 0.0, 1.0), (3.8, 0.0, 1.0), (3.4, 0.0, 1.0)]),
]


def rows(iam_ice):
    out = []
    for label, group, pts in RAW:
        vals = []
        for v, e, rho in pts:
            if v is None:
                v, rho = iam_ice, C.RHO_ICE
            s = C.RHO_ICE / rho
            vals.append({"v": v, "e": e, "rho": rho, "v094": v * s, "e094": e * s})
        out.append({"label": label, "group": group, "points": vals})
    return out
