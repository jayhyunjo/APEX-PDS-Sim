#!/usr/bin/env python3
"""Aggregate PCE from one or more PTPSim Reference-DELTA output files.

PCE = total MC photoelectrons / total generated photons.
Each event carries `photons_per_event` primaries (gun2 multiplicity).

Usage:  python3 utilities/delta_pce.py <file1.root> [file2.root ...] [-n PHOTONS_PER_EVENT]
"""
import sys
import numpy as np
import uproot


def main(argv):
    n_per_event = 100
    files = []
    it = iter(argv)
    for a in it:
        if a == "-n":
            n_per_event = int(next(it))
        else:
            files.append(a)

    tot_pe = 0
    tot_gen = 0
    tot_nuv = 0   # PE from photons below 400 nm (pTP light detected directly)
    for fn in files:
        t = uproot.open(fn)["output"]
        a = t.arrays(["mcpecount", "mcPEWavelength"], library="ak")
        pe = np.asarray(a["mcpecount"])
        wl = np.concatenate([np.asarray(x) for x in a["mcPEWavelength"]]) \
            if len(a["mcPEWavelength"]) else np.array([])
        tot_pe += int(pe.sum())
        tot_nuv += int(np.sum(wl * 1.0e6 < 400.0))   # mcPEWavelength is in mm
        tot_gen += len(pe) * n_per_event
        print(f"  {fn}: {len(pe)} events, {int(pe.sum())} PE")

    pce = 100.0 * tot_pe / tot_gen
    err = 100.0 * np.sqrt(tot_pe) / tot_gen
    print(f"\nN_generated = {tot_gen}")
    print(f"N_detected  = {tot_pe}   (of which {tot_nuv} below 400 nm "
          f"= {100.0 * tot_nuv / tot_gen:.3f} % of generated)")
    print(f"PCE = {pce:.3f} +/- {err:.3f} %   (reference: 4.33% DELTA-sim, 4.38% Valencia-MC)")


if __name__ == "__main__":
    main(sys.argv[1:])
