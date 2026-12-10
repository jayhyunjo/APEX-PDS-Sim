#!/usr/bin/env python3
"""Generate the SiPM position table (PMTINFO_advanced) for Advanced DELTA.

Advanced DELTA (FLC slides "DELTA-Simu_Advanced-Delta-1", slides 10-15)
differs from Reference DELTA in three ways; this script covers the first
two, which are both geometric:

  1. 54+54 SiPMs instead of 27+27 (f_cover of the total edge perimeter
     ~25% -> ~50%; A_SiPM ~30 -> ~60 cm^2).
  2. the fused silica is thinned 2.0 -> 1.75 mm and is now *read out*:
     the same 8.26 mm packages span PMMA(5.5) + front gap(1.0) +
     FusSilica(1.75) = 8.25 mm, so one row of SiPMs sees the 430 nm
     light in the PMMA and the 350 nm light guided in the silica.

(The third change, the PTFE back-reflector, is pure geometry in
ratdb/Ptp/advanced.geo and needs no table.)

Local coordinate convention, identical to delta_layout.py:
  x : stack direction.  PMMA stays centred at x=0 (half 2.75), so the
      layers above it are at negative x and the PTFE at positive x.
  y : 450 mm direction (half 225.0)  -> SiPM rows run along y
  z : 495 mm direction (half 247.5)  -> SiPMs sit on z = +/-247.5 edges

Why there are no Vikuiti z-edge strips here (delta_layout.py emits
them): 54 packages x 8.26 mm = 446.04 mm of the 450 mm edge, leaving
0.073 mm gaps between neighbours.  Generating 0.037 mm half-width foil
slivers would be noise, so the z-edges are simply ~99% instrumented.
The y-edges keep their Vikuiti sheets, now on both the PMMA and the
fused silica -- see advanced.geo.

Usage:  python3 utilities/advanced_layout.py > /tmp/advanced_pmtinfo.txt
"""

N_SIPM = 54           # per edge (Reference: 27)
PLATE_HALF_Y = 225.0  # mm, 450/2
PLATE_HALF_Z = 247.5  # mm, 495/2
PKG_HALF = 4.13       # mm, 8.26 mm package half-width
SIPM_HALF_THICK = 2.0  # mm, lappd 'thick' (half)

# The SiPM now spans three layers instead of sitting on the PMMA alone.
# FusSilica outer face is at x = -5.50, PMMA bottom face at x = +2.75,
# so the package is centred on the midpoint of that 8.25 mm span.
FUSSI_OUTER_X = -5.50
PMMA_BOTTOM_X = +2.75
SIPM_X = 0.5 * (FUSSI_OUTER_X + PMMA_BOTTOM_X)   # -1.375

PITCH = 2.0 * PLATE_HALF_Y / N_SIPM              # 8.3333 mm
SIPM_Z = PLATE_HALF_Z + SIPM_HALF_THICK          # 249.5 -> face flush at 247.5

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
            x.append(SIPM_X)
            y.append(yc)
            z.append(zsign * SIPM_Z)
            dx.append(0.0)
            dy.append(0.0)
            dz.append(-zsign)  # face the plate
    n = len(x)
    print('{')
    print('  "name": "PMTINFO_advanced",')
    print('  "valid_begin": [0, 0],')
    print('  "valid_end": [0, 0],')
    for label, arr in (("x", x), ("y", y), ("z", z),
                       ("dir_x", dx), ("dir_y", dy), ("dir_z", dz)):
        print(f'  "{label}": [\n    {fmt(arr)}\n  ],')
    print(f'  "type": [\n    {fmt([1.0] * n)}\n  ]')
    print('}')


def report():
    span = PMMA_BOTTOM_X - FUSSI_OUTER_X
    fill = N_SIPM * 2 * PKG_HALF
    perim = 2 * (2 * PLATE_HALF_Y) + 2 * (2 * PLATE_HALF_Z)
    print(f"// {N_SIPM} SiPMs per z-edge, pitch {PITCH:.4f} mm")
    print(f"// package span in x: {span:.3f} mm "
          f"(FusSi outer {FUSSI_OUTER_X} -> PMMA bottom {PMMA_BOTTOM_X}), "
          f"package {2*PKG_HALF:.2f} mm -> centred at x = {SIPM_X:.4f}")
    print(f"// z-edge linear fill: {fill:.2f} / {2*PLATE_HALF_Y:.0f} mm "
          f"= {100*fill/(2*PLATE_HALF_Y):.1f} %  "
          f"(gap between packages {PITCH - 2*PKG_HALF:.4f} mm)")
    print(f"// f_cover of the full edge perimeter: "
          f"{100 * 2 * fill / perim:.1f} %  (Reference: "
          f"{100 * 2 * 27 * 2 * PKG_HALF / perim:.1f} %)")
    print(f"// total SiPM package area, both edges: "
          f"{2 * N_SIPM * (2*PKG_HALF)**2 / 100:.1f} cm^2")


if __name__ == "__main__":
    report()
    print()
    pmtinfo()
