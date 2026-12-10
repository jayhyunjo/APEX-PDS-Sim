#!/usr/bin/env python3
"""Band-resolved photon budget from the ptk* per-track summary.

The chain is monochromatic -- 128 nm generated, 350 nm from the pTP,
430 nm from the BBT -- so a track's *starting* wavelength names its
generation, and (band, final fate) is the whole budget.  This is the
breakdown you need to compare against an FLC pie, and the one that
localises a disagreement to a stage instead of leaving it in the PCE.

Advanced DELTA adds a second readout channel, so the arrival *position*
matters as well: the 8.26 mm package spans FusSilica + front gap + PMMA,
and `ptkSiPMEntryX` says which of the three each photon landed on.  That
separates the 350 nm silica-waveguide channel from the 430 nm PMMA
channel without any geometry change.

Needs /tracking/storeTrajectory 1 in the macro (not include_tracking).

Usage:
    python3 utilities/delta_bands.py run.root [run2.root ...]
    python3 utilities/delta_bands.py --layers advanced run.root
"""
import sys
import math
import collections

import ROOT

# x boundaries of the layers the SiPM package spans, per configuration
LAYERS = {
    # Reference: package centred on the PMMA, overhanging into the gap
    "reference": [(-99.0, -3.75, "silica"), (-3.75, -2.75, "gap"),
                  (-2.75, 99.0, "PMMA")],
    # Advanced: package spans FusSilica(1.75) + gap(1.0) + PMMA(5.5)
    "advanced": [(-99.0, -3.75, "silica"), (-3.75, -2.75, "gap"),
                 (-2.75, 99.0, "PMMA")],
}


def band_of(wl):
    return "128" if wl < 200 else ("350" if wl < 400 else "430")


def load(paths, layers):
    ngen = 0
    produced = collections.Counter()
    arrivals = collections.Counter()
    where = collections.Counter()
    fate = collections.Counter()
    detected = 0
    for path in paths:
        f = ROOT.TFile.Open(path)
        meta = f.Get("meta")
        meta.GetEntry(0)
        vol = {int(p.second): str(p.first) for p in meta.volumeCodeMap}
        proc = {int(p.second): str(p.first) for p in meta.processCodeMap}
        t = f.Get("output")
        for i in range(t.GetEntries()):
            t.GetEntry(i)
            ngen += 100
            detected += int(t.mcpecount)
            for j in range(len(t.ptkID)):
                b = band_of(t.ptkWavelength0[j])
                produced[b] += 1
                v = vol.get(t.ptkLastVolume[j], "?")
                p = proc.get(t.ptkLastProcess[j], "?")
                if "sipm" in v:
                    v = "SiPM"
                elif v.startswith("vik"):
                    v = "Vikuiti"
                tag = ("absorbed " + v) if p == "Attenuation" else ("exit " + v)
                fate[(b, tag)] += 1
                x = t.ptkSiPMEntryX[j]
                if not math.isnan(x):
                    arrivals[b] += 1
                    for lo, hi, name in layers:
                        if lo <= x < hi:
                            where[(b, name)] += 1
                            break
    return ngen, produced, arrivals, where, fate, detected


def main(argv):
    layers = LAYERS["advanced"]
    if argv and argv[0] == "--layers":
        layers = LAYERS[argv[1]]
        argv = argv[2:]
    if not argv:
        sys.exit(__doc__)
    ngen, produced, arrivals, where, fate, detected = load(argv, layers)
    pct = lambda n: 100.0 * n / ngen

    print(f"generated {ngen};  detected {detected}  "
          f"-> PCE {pct(detected):.3f} %")
    print("\n  band   produced    arrivals    where the arrivals landed")
    for b in ("350", "430"):
        if not produced[b]:
            continue
        tot = arrivals[b]
        loc = ""
        if tot:
            loc = "  ".join(f"{n}: {100*where[(b, n)]/tot:.1f} %"
                            for _, _, n in layers)
        print(f"  {b} nm  {pct(produced[b]):7.2f} %  {pct(tot):7.2f} %    {loc}")

    print("\n  final fate (% of generated)")
    for (b, tag), n in sorted(fate.items(), key=lambda kv: -kv[1]):
        if pct(n) < 0.05:
            continue
        print(f"    {b:>4s} nm  {tag:<22s} {pct(n):6.2f}")

    # arrivals are only detectable in bands the EFFICIENCY table covers;
    # the per-band in-situ PDE is detected/arrived and must be checked
    # against the spec in EVERY geometry -- it does not transfer.
    total_arr = sum(arrivals.values())
    if not sum(produced.values()):
        print("\n  WARNING: the ptk* branches are empty -- this file was run"
              "\n  without /tracking/storeTrajectory 1, so only the PCE above"
              "\n  is meaningful.  Re-run with tracking for a budget.")
    elif total_arr:
        print("\n  in-situ PDE per geometric arrival (all bands pooled): "
              f"{detected / total_arr:.4f}")


if __name__ == "__main__":
    main(sys.argv[1:])
