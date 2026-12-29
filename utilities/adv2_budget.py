#!/usr/bin/env python3
"""Photon budget of an Advanced DELTA run (adv2_*.mac) in the categories of
FLC's Advanced budget slide (DELTA-sim slides p.17).  Every generated photon
ends in exactly one category: the fate of the last photon of its chain.
Usage: adv2_budget.py run1.root [run2.root ...]
(needs the ptk* branches: /tracking/storeTrajectory 1)
"""
import sys
import numpy as np
import uproot
import awkward as ak

X_PTFE = 6.5      # PTFE front face: plate 5.5 + back gap 1.0
FLC = {"Detected": 11.04, "Missed at the SiPM": 6.7, "Absorbed pTP (PLQY fail)": 17.9,
       "Escaped 350, front side": 38.3, "Escaped 430": 10.9, "Absorbed in PMMA (350 + 430)": 9.3,
       "Absorbed PTFE": 0.66, "Escaped 350 elsewhere + other": 4.7}
ROWS = ["Detected", "Detected err", "Missed at the SiPM", "350 on SiPM", "430 on SiPM", "VUV not absorbed (reflected)",
        "Absorbed pTP (PLQY fail)", "Escaped 350, front side", "Escaped 350 elsewhere + other", "Escaped 430",
        "Absorbed in PMMA (350 + 430)", "Absorbed Vikuiti", "Absorbed PTFE"]


def budget(files):
    c, ngen, npe = {}, 0, 0
    for fn in files:
        f = uproot.open(fn)
        m = f["meta"].arrays(library="ak")[0]
        P = dict(zip(np.asarray(m["processCodeMap.second"]).tolist(), list(m["processCodeMap.first"])))
        V = dict(zip(np.asarray(m["volumeCodeMap.second"]).tolist(), list(m["volumeCodeMap.first"])))
        a = f["output"].arrays(["ptkID", "ptkParentID", "ptkWavelength0", "ptkLastProcess", "ptkLastVolume",
                                "ptkLastX", "mcpecount", "mcparticlecount"], library="ak")
        ngen += int(ak.sum(a["mcparticlecount"]))
        npe += int(ak.sum(a["mcpecount"]))
        ev = np.asarray(ak.flatten(ak.broadcast_arrays(np.arange(len(a)), a["ptkID"])[0]))
        tid, par, w, p, v, x = [np.asarray(ak.flatten(a[b])) for b in
                                ("ptkID", "ptkParentID", "ptkWavelength0", "ptkLastProcess", "ptkLastVolume", "ptkLastX")]
        big = int(tid.max()) + 1
        leaf = ~np.isin(ev * big + tid, (ev * big + par)[par > 0])
        vn = np.array([V[int(i)] for i in v])
        absd = np.array([P[int(i)] for i in p]) == "Attenuation"
        vuv, uv, blue = w < 200, (w >= 200) & (w < 390), w >= 390
        sip = np.char.startswith(vn, "sipm") | np.char.startswith(vn, "pmt")
        lar = np.char.startswith(vn, "world") | (vn == "inner_surface")
        # a photon absorbed on the PTFE ends in the LAr, on the PTFE face
        ptfe = lar & (np.abs(x - X_PTFE) < 1e-3)
        out = lar & ~ptfe
        solid = (vn == "WLS") | (vn == "substrate") | (vn == "PTPCoating")

        def add(k, s):
            c[k] = c.get(k, 0) + int((leaf & s).sum())
        add("VUV not absorbed (reflected)", vuv & ~(absd & (vn == "PTPCoating")))
        add("Absorbed pTP (PLQY fail)", vuv & absd & (vn == "PTPCoating"))
        add("Escaped 350, front side", uv & out & (x < 0))
        add("Escaped 350 elsewhere + other", uv & ((out & (x >= 0)) | (solid & ~absd)))
        add("abs350", uv & absd & (vn == "WLS"))
        add("350 on SiPM", uv & sip)
        add("Escaped 430", blue & out)
        add("abs430", blue & absd & (vn == "WLS"))
        # a photon absorbed by a mirror surface ends in the volume it came from
        add("Absorbed Vikuiti", blue & solid & ~absd)
        add("430 on SiPM", blue & sip)
        add("Absorbed PTFE", ptfe)
        c["leaves"] = c.get("leaves", 0) + int(leaf.sum())
    r = {k: 100.0 * n / ngen for k, n in c.items()}
    r["Detected"] = 100.0 * npe / ngen
    r["Detected err"] = 100.0 * np.sqrt(npe) / ngen
    r["Missed at the SiPM"] = r["430 on SiPM"] + r["350 on SiPM"] - r["Detected"]
    r["Absorbed in PMMA (350 + 430)"] = r["abs350"] + r["abs430"]
    r["generated"] = ngen
    r["sum"] = sum(r[k] for k in ROWS if k not in ("Detected err", "350 on SiPM", "430 on SiPM"))
    return r


if __name__ == "__main__":
    r = budget(sys.argv[1:])
    print(f"generated photons: {r['generated']}")
    print(f"{'% of generated':34s} {'FLC Adv':>8s} {'this':>7s}")
    for k in ROWS:
        print(f"{k:34s} {('%8.2f' % FLC[k]) if k in FLC else '        '} {r[k]:7.2f}")
    print(f"{'sum of categories':34s} {'':8s} {r['sum']:7.2f}")
