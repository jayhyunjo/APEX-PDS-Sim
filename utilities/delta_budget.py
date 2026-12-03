#!/usr/bin/env python3
"""Photon-budget analysis for the Reference-DELTA reproduction.

Classifies every optical-photon track in a tracking-enabled PTPSim output
file into the DELTA-sim budget categories of slide 8/9
(FLC-slides-DELTA-Simu_Advanced-Delta-1.pdf) and prints the PCE.

Usage:  python3 utilities/delta_budget.py <file.root> [photons_per_event]
"""
import sys
import numpy as np
import uproot

HC = 1239.841984  # eV nm


def wavelength_nm(ke_mev):
    return HC / (ke_mev * 1.0e6)


def main(fname, n_per_event=100):
    f = uproot.open(fname)
    meta = f["meta"].arrays(library="ak")[0]
    pmap = dict(zip(np.asarray(meta["processCodeMap.second"]).tolist(),
                    list(meta["processCodeMap.first"])))
    vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                    list(meta["volumeCodeMap.first"])))

    t = f["output"]
    arrs = t.arrays(["trackPDG", "trackKE", "trackProcess", "trackVolume",
                     "trackPosX", "trackPosY", "trackPosZ",
                     "mcpecount"], library="ak")

    n_events = len(arrs["mcpecount"])
    n_gen = n_events * n_per_event
    n_pe = int(np.sum(np.asarray(arrs["mcpecount"])))

    # category counters, keyed by (band, fate)
    from collections import Counter
    fates = Counter()
    visited = Counter()   # (band, volume-ever-entered)
    n_tracks = {128: 0, 350: 0, 430: 0}

    wls_code = next(k for k, v in vmap.items() if v == "WLS")
    sub_code = next(k for k, v in vmap.items() if v == "substrate")
    sipm_codes = np.array([k for k, v in vmap.items()
                           if v.startswith("sipm_array")], dtype=np.int64)

    for iev in range(n_events):
        kes = arrs["trackKE"][iev]
        procs = arrs["trackProcess"][iev]
        vols = arrs["trackVolume"][iev]
        for itr in range(len(kes)):
            ke0 = kes[itr][0]
            if ke0 <= 0:
                continue
            wl = wavelength_nm(ke0)
            if wl < 200:
                band = 128
            elif wl < 400:
                band = 350
            else:
                band = 430
            n_tracks[band] += 1
            vlist = np.asarray(vols[itr])
            if np.any(vlist == wls_code):
                visited[(band, "WLS")] += 1
            if np.any(vlist == sub_code):
                visited[(band, "substrate")] += 1
            if np.any(np.isin(vlist, sipm_codes)):
                visited[(band, "SiPM")] += 1
            lastp = pmap[int(procs[itr][-1])]
            lastv = vmap[int(vols[itr][-1])]
            if lastv.startswith("sipm_array"):
                vol = "SiPM"
            elif lastv.startswith("vik_"):
                vol = "Vikuiti"
            else:
                vol = lastv
            if vol == "world":
                # Classify the escape by which face of the detector-stack
                # bounding box the track crossed when it left for good.
                # Stack box: x in [-5.76, 2.76] (genVol..plate back),
                # |y| <= 225.05, |z| <= 247.55.  Walk the step points,
                # find the last one inside the box, and solve which face
                # the outgoing segment crosses first.
                xs = np.asarray(arrs["trackPosX"][iev][itr])
                ys = np.asarray(arrs["trackPosY"][iev][itr])
                zs = np.asarray(arrs["trackPosZ"][iev][itr])
                XL, XH, YH, ZH = -5.76, 2.76, 225.05, 247.55
                inside = (xs >= XL) & (xs <= XH) & (np.abs(ys) <= YH) & (np.abs(zs) <= ZH)
                vol = "world (never in stack)"
                idx = np.flatnonzero(inside)
                if len(idx):
                    i = idx[-1]
                    if i + 1 < len(xs):
                        dx = xs[i + 1] - xs[i]
                        dy = ys[i + 1] - ys[i]
                        dz = zs[i + 1] - zs[i]
                        best, face = np.inf, "world y/z (lateral)"
                        for d, p, lo, hi, neg, pos in (
                                (dx, xs[i], XL, XH, "world -x (backward)", "world +x (behind plate)"),
                                (dy, ys[i], -YH, YH, "world y/z (lateral)", "world y/z (lateral)"),
                                (dz, zs[i], -ZH, ZH, "world y/z (lateral)", "world y/z (lateral)")):
                            if d < -1e-12:
                                tt = (lo - p) / d
                                if tt < best:
                                    best, face = tt, neg
                            elif d > 1e-12:
                                tt = (hi - p) / d
                                if tt < best:
                                    best, face = tt, pos
                        vol = face
            fates[(band, f"{lastp} @ {vol}")] += 1

    print(f"file: {fname}")
    print(f"events: {n_events}  photons/event: {n_per_event}  N_gen = {n_gen}")
    print(f"total PE (detected): {n_pe}")
    print(f"PCE = {100.0 * n_pe / n_gen:.3f} %   (target 4.33 / 4.38 %)")
    err = 100.0 * np.sqrt(n_pe) / n_gen
    print(f"stat. err ~ +/- {err:.3f} % absolute")
    print()
    for band in (128, 350, 430):
        nb = n_tracks[band]
        print(f"--- {band} nm band: {nb} tracks "
              f"({100.0 * nb / max(n_gen, 1):.2f}% of generated) ---")
        for (b, fate), n in sorted(fates.items(), key=lambda kv: -kv[1]):
            if b == band:
                print(f"  {fate:55s} {n:8d}  "
                      f"({100.0 * n / max(nb, 1):6.2f}% of band, "
                      f"{100.0 * n / n_gen:6.2f}% of gen)")
        for (b, v), n in sorted(visited.items()):
            if b == band:
                print(f"  [ever entered {v:12s}]{'':30s} {n:8d}  "
                      f"({100.0 * n / max(nb, 1):6.2f}% of band)")
        print()

    # DELTA-sim style checks (slide 9)
    if n_tracks[128]:
        print("checks:")
        print(f"  N_350/N_gen         = {n_tracks[350]/n_gen:.3f} "
              "(DELTA-sim: 0.82 of absorbed VUV)")
        if n_tracks[350]:
            print(f"  N_430/N_350         = {n_tracks[430]/n_tracks[350]:.3f} "
                  "(<= 0.90 x fraction absorbed in WLS)")


if __name__ == "__main__":
    fname = sys.argv[1]
    npe = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    main(fname, npe)
