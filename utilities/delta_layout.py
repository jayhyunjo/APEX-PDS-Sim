#!/usr/bin/env python3
"""Generate the SiPM position table (PMTINFO_delta) and the Vikuiti
strip GEO entries for the Reference-DELTA geometry (ratdb/Ptp/delta.geo).

Reference DELTA (FLC slides "DELTA-Simu_Advanced-Delta-1", slides 2-9):
  - WLS2 PMMA-BBT plate 450 x 495 x 5.5 mm^3
  - 27+27 Broadcom AFBR-S4N44P044M SiPMs (8.26 mm package) on the two
    z-edges (the 450 mm long sides), optical contact with the plate edge
  - Vikuiti ESR (specular, R=0.98) between/around the SiPMs and on the
    two non-instrumented y-edges

Local coordinate convention of delta.geo (plate normal = x):
  x : stack direction, PMMA plate centred at x=0 (half-thickness 2.75)
  y : 450 mm direction (half 225.0)  -> SiPM rows run along y
  z : 495 mm direction (half 247.5)  -> SiPMs sit on z = +/-247.5 edges

Usage:  python3 utilities/delta_layout.py > /tmp/delta_fragments.txt
Paste the PMTINFO_delta block into ratdb/delta.ratdb and the GEO strip
entries into ratdb/Ptp/delta.geo (already done once; rerun if the layout
changes).
"""

N_SIPM = 27          # per edge
PLATE_HALF_Y = 225.0  # mm, 450/2
PLATE_HALF_Z = 247.5  # mm, 495/2
PKG_HALF = 4.13       # mm, 8.26 mm package half-width
SIPM_HALF_THICK = 2.0  # mm, lappd 'thick' (half)
STRIP_HALF_X = 2.75   # cover the full 5.5 mm PMMA edge
STRIP_HALF_Z = 0.25   # 0.5 mm thick foil

PITCH = 2.0 * PLATE_HALF_Y / N_SIPM  # 16.6667 mm
SIPM_Z = PLATE_HALF_Z + SIPM_HALF_THICK  # 249.5 -> front face flush at 247.5

ycent = [-PLATE_HALF_Y + PITCH * (i + 0.5) for i in range(N_SIPM)]


def fmt(vals, per_line=9):
    out = []
    for i in range(0, len(vals), per_line):
        out.append(", ".join(f"{v:.4f}" for v in vals[i:i + per_line]))
    return ",\n    ".join(out)


def pmtinfo():
    x, y, z, dx, dy, dz = [], [], [], [], [], []
    for zsign in (-1, +1):
        for yc in ycent:
            x.append(0.0)
            y.append(yc)
            z.append(zsign * SIPM_Z)
            dx.append(0.0)
            dy.append(0.0)
            dz.append(-zsign)  # face the plate
    n = len(x)
    print('{')
    print('  "name": "PMTINFO_delta",')
    print('  "valid_begin": [0, 0],')
    print('  "valid_end": [0, 0],')
    for label, arr in (("x", x), ("y", y), ("z", z),
                       ("dir_x", dx), ("dir_y", dy), ("dir_z", dz)):
        print(f'  "{label}": [\n    {fmt(arr)}\n  ],')
    print(f'  "type": [\n    {fmt([1.0] * n)}\n  ]')
    print('}')


def strips():
    # y-spans of the Vikuiti strips between/around the SiPM packages
    edges = []
    lo = -PLATE_HALF_Y
    for yc in ycent:
        hi = yc - PKG_HALF
        if hi - lo > 1e-6:
            edges.append((lo, hi))
        lo = yc + PKG_HALF
    edges.append((lo, PLATE_HALF_Y))

    for zsign, tag in ((+1, "zp"), (-1, "zm")):
        zc = zsign * (PLATE_HALF_Z + STRIP_HALF_Z)
        for i, (ylo, yhi) in enumerate(edges):
            yc = 0.5 * (ylo + yhi)
            yhalf = 0.5 * (yhi - ylo)
            print(f'''{{
  name: "GEO",
  index: "vik_{tag}_{i:02d}",
  valid_begin: [0.0, 0.0],
  valid_end: [0.0, 0.0],
  mother: "inner_surface",
  type: "box",
  size: [{STRIP_HALF_X}, {yhalf:.4f}, {STRIP_HALF_Z}],
  position: [0.0, {yc:.4f}, {zc:.2f}],
  material: "Vikuiti_delta",
  surface: "Vikuiti_delta",
  color: [0.9, 0.9, 0.9, 0.3],
  drawstyle: "solid",
}}''')


if __name__ == "__main__":
    pmtinfo()
    print()
    strips()
