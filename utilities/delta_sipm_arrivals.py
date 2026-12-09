#!/usr/bin/env python3
"""Where do photons arrive on the SiPM face?

The Broadcom package (8.26 mm) is taller than the WLS plate edge
(5.5 mm), so it overhangs the front LAr gap and part of the fused-silica
substrate.  That overhang is what lets substrate-guided 350 nm light
reach the sensor at all -- the "sub-400 nm channel" that our PCE leans
on, and whose presence in the reference simulations is unverified.

This measures the overhang's contribution directly from the arrival
position of each photon, with no geometry change, so it is free of the
coverage confound that spoils a "shrink the SiPM" test (ratpac's lappd
solid is G4Box(width, width, thick) -- it cannot be made non-square).

Needs /tracking/storeTrajectory 1 in the macro.  With the ptk* summary
branches present that is sufficient; only the slow full-trajectory
fallback additionally needs /rat/procset include_tracking 1.

Note this counts arrivals in ALL bands, which is the point here -- the
sub-400 nm photons the overhang delivers are undetectable (the SiPM
EFFICIENCY table is zero below 400 nm).  So the total printed below is
roughly twice the "geometric arrivals" quoted in DELTA_README.md, which
is the 430 nm band alone.

Usage:  python3 utilities/delta_sipm_arrivals.py tracked.root [...]
"""
import sys
import numpy as np
import uproot

PLATE_HALF_X = 2.75  # mm, WLS plate half-thickness


def main(files):
    wl_all, xe_all, ngen = [], [], 0
    # Fast path: the ptkSiPMEntryX branch records the arrival x directly,
    # so no step-by-step trajectories are needed.
    if "ptkSiPMEntryX" in uproot.open(files[0])["output"].keys():
        print("  using the ptk* summary (no full trajectories needed)")
        for fn in files:
            a = uproot.open(fn)["output"].arrays(
                ["ptkWavelength0", "ptkSiPMEntryX", "mcpecount"], library="ak")
            ngen += len(a["mcpecount"]) * 100
            for iev in range(len(a["ptkWavelength0"])):
                wl = np.asarray(a["ptkWavelength0"][iev])
                xe = np.asarray(a["ptkSiPMEntryX"][iev])
                m = ~np.isnan(xe)
                wl_all.extend(wl[m].tolist())
                xe_all.extend(xe[m].tolist())
        _report(np.array(wl_all), np.array(xe_all), ngen)
        return
    for fn in files:
        f = uproot.open(fn)
        meta = f["meta"].arrays(library="ak")[0]
        vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                        list(meta["volumeCodeMap.first"])))
        sip = {k for k, v in vmap.items() if v.startswith("sipm_array")}
        a = f["output"].arrays(["trackKE", "trackVolume", "trackPosX",
                                "mcpecount"], library="ak")
        ngen += len(a["mcpecount"]) * 100
        for iev in range(len(a["trackKE"])):
            for i in range(len(a["trackKE"][iev])):
                ke = np.asarray(a["trackKE"][iev][i])
                if not len(ke) or ke[0] <= 0:
                    continue
                vols = np.asarray(a["trackVolume"][iev][i])
                hit = np.flatnonzero(np.isin(vols, list(sip)))
                if not len(hit):
                    continue
                j = hit[0]
                xs = np.asarray(a["trackPosX"][iev][i])
                wl_all.append(1239.841984 / (ke[0] * 1e6))
                xe_all.append(float(xs[j - 1] if j > 0 else xs[j]))
    _report(np.array(wl_all), np.array(xe_all), ngen)


def _report(wl, xe, ngen):
    plate = np.abs(xe) <= PLATE_HALF_X
    print(f"generated {ngen};  arrivals at a SiPM: {len(xe)}")
    print(f"  arrival-x span {xe.min():.2f} .. {xe.max():.2f} mm "
          f"(plate edge |x| <= {PLATE_HALF_X})")
    for lab, m in (("430 nm ", wl >= 400), ("sub-400", wl < 400)):
        t = int(m.sum())
        if not t:
            continue
        print(f"  {lab}: {t:5d} arrivals | plate edge {100*(m&plate).sum()/t:5.1f}%"
              f" | OVERHANG {100*(m&~plate).sum()/t:5.1f}%")
    f430 = float((wl >= 400).sum()) / max(len(xe), 1)
    keep = float((wl < 400).sum() and ((wl < 400) & plate).sum() / (wl < 400).sum())
    print(f"\n  if the package did NOT overhang, the sub-400 channel would retain"
          f" {100*keep:.1f}% of its photons")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
