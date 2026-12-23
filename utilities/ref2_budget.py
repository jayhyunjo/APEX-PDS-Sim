#!/usr/bin/env python3
"""Photon budget of a Reference DELTA run in the categories of FLC's pie
chart (DELTA-sim slides p.8).  Every generated photon ends in exactly one
category: the fate of the last photon of its 128 -> 350 -> 430 nm chain.
Usage: ref2_budget.py run1.root [run2.root ...]            FLC pie categories
       ref2_budget.py detached|attached run1.root [...]   Valencia Sankey nodes
(needs the ptk* branches: /tracking/storeTrajectory 1)
"""
import sys
import numpy as np
import uproot
import awkward as ak

FLC = {"Detected": 4.33, "Missed SiPM (1-PDE)": 2.49, "Absorbed pTP (PLQY fail)": 17.97,
       "Escaped 350 (front + other)": 26.63 + 30.08, "Escaped 430": 10.06,
       "Absorbed in PMMA (350 + 430)": 7.97, "Absorbed Vikuiti": 0.47}


def budget(files, front_x=None):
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
        pn = np.array([P[int(i)] for i in p])
        vuv, uv, blue = w < 200, (w >= 200) & (w < 390), w >= 390
        sip = np.char.startswith(vn, "sipm") | np.char.startswith(vn, "pmt")
        out = np.char.startswith(vn, "world") | (vn == "inner_surface")
        absd = pn == "Attenuation"

        def add(k, s):
            c[k] = c.get(k, 0) + int((leaf & s).sum())
        add("VUV not absorbed (reflected)", vuv & ~(absd & (vn == "PTPCoating")))
        add("Absorbed pTP (PLQY fail)", vuv & absd & (vn == "PTPCoating"))
        add("Escaped 350, front side", uv & out & (x < 0))
        add("Escaped 350, elsewhere", uv & out & (x >= 0))
        add("Absorbed in PMMA at 350 (BBT PLQY fail)", uv & absd & (vn == "WLS"))
        # a photon absorbed by a mirror surface ends in the volume it came from
        add("350 on foil", uv & ~out & ~(absd & (vn == "WLS")) & ~sip)
        add("350 on SiPM", uv & sip)
        add("Escaped 430", blue & out)
        add("Absorbed in PMMA at 430", blue & absd & (vn == "WLS"))
        add("Absorbed Vikuiti", blue & ~out & ~(absd & (vn == "WLS")) & ~sip)
        add("430 on SiPM", blue & sip)
        c["leaves"] = c.get("leaves", 0) + int(leaf.sum())
    r = {k: 100.0 * n / ngen for k, n in c.items()}
    r["Detected"] = 100.0 * npe / ngen
    r["Detected err"] = 100.0 * np.sqrt(npe) / ngen
    r["Missed SiPM (1-PDE)"] = r["430 on SiPM"] + r["350 on SiPM"] - r["Detected"]
    r["Escaped 350 (front + other)"] = r["Escaped 350, front side"] + r["Escaped 350, elsewhere"]
    r["Absorbed in PMMA (350 + 430)"] = r["Absorbed in PMMA at 350 (BBT PLQY fail)"] + r["Absorbed in PMMA at 430"]
    r["generated"] = ngen
    return r


VAL = {"detached": {"PCE": 2.236, "VUV absorbed in pTP": 91.67, "VUV escaped": 7.92, "350 escaped": 47.41,
                    "350 absorbed in plate": 24.44, "350 lost on foil": 1.64, "430 escaped": 10.70,
                    "430 lost on foil": 5.07, "430 reaching SiPM": 3.21, "430 absorbed in plate": 2.41},
       "attached": {"PCE": 0.995, "VUV absorbed in pTP": 91.65, "VUV escaped": 7.89, "350 escaped": 19.55,
                    "350 absorbed in plate": 52.77, "350 lost on foil": 1.71, "430 escaped": 42.44,
                    "430 lost on foil": 1.70, "430 reaching SiPM": 1.54, "430 absorbed in plate": 1.33}}
VROWS = ["PCE", "PCE err", "VUV absorbed in pTP", "VUV escaped", "350 escaped", "350 absorbed in plate",
         "350 lost on foil", "350 reaching SiPM", "430 escaped", "430 lost on foil", "430 reaching SiPM",
         "430 absorbed in plate"]


def valencia_budget(files):
    """Valencia's Sankey nodes (March 2025 slides 8, 9): where each photon of
    each wavelength ends, as % of the generated 128 nm photons."""
    c, ngen, npe = {}, 0, 0
    for fn in files:
        f = uproot.open(fn)
        m = f["meta"].arrays(library="ak")[0]
        P = dict(zip(np.asarray(m["processCodeMap.second"]).tolist(), list(m["processCodeMap.first"])))
        V = dict(zip(np.asarray(m["volumeCodeMap.second"]).tolist(), list(m["volumeCodeMap.first"])))
        a = f["output"].arrays(["ptkWavelength0", "ptkLastProcess", "ptkLastVolume", "mcpecount", "mcparticlecount"],
                               library="ak")
        ngen += int(ak.sum(a["mcparticlecount"]))
        npe += int(ak.sum(a["mcpecount"]))
        w, p, v = [np.asarray(ak.flatten(a[b])) for b in ("ptkWavelength0", "ptkLastProcess", "ptkLastVolume")]
        vn = np.array([V[int(i)] for i in v])
        absd = np.array([P[int(i)] for i in p]) == "Attenuation"
        sip = np.char.startswith(vn, "sipm") | np.char.startswith(vn, "pmt")
        out = np.char.startswith(vn, "world") | (vn == "inner_surface")

        def add(k, s):
            c[k] = c.get(k, 0) + int(s.sum())
        add("VUV absorbed in pTP", (w < 200) & absd & (vn == "PTPCoating"))
        add("VUV escaped", (w < 200) & out)
        for b, s in (("350", (w >= 200) & (w < 390)), ("430", w >= 390)):
            add(b + " escaped", s & out)
            add(b + " reaching SiPM", s & sip)
            add(b + " absorbed in plate", s & absd & (vn == "WLS"))
            add(b + " lost on foil", s & ~out & ~sip & ~absd)
    r = {k: 100.0 * n / ngen for k, n in c.items()}
    r["PCE"] = 100.0 * npe / ngen
    r["PCE err"] = 100.0 * np.sqrt(npe) / ngen
    return r


ROWS = ["Detected", "Detected err", "Missed SiPM (1-PDE)", "VUV not absorbed (reflected)", "Absorbed pTP (PLQY fail)",
        "Escaped 350 (front + other)", "Escaped 350, front side", "Escaped 350, elsewhere", "350 on foil", "350 on SiPM",
        "Escaped 430", "Absorbed in PMMA (350 + 430)", "Absorbed in PMMA at 350 (BBT PLQY fail)",
        "Absorbed in PMMA at 430", "Absorbed Vikuiti"]

if __name__ == "__main__" and sys.argv[1] in VAL:
    r = valencia_budget(sys.argv[2:])
    print(f"{'% of generated':26s} {'Valencia':>8s} {'this':>7s}")
    for k in VROWS:
        ref = VAL[sys.argv[1]].get(k)
        print(f"{k:26s} {('%8.2f' % ref) if ref is not None else '        '} {r[k]:7.2f}")
elif __name__ == "__main__":
    r = budget(sys.argv[1:])
    print(f"generated photons: {r['generated']}")
    print(f"{'% of generated':42s} {'FLC':>7s} {'this':>7s}")
    for k in ROWS:
        print(f"{k:42s} {('%7.2f' % FLC[k]) if k in FLC else '       '} {r[k]:7.2f}")
    d, mi = r["Detected"], r["Missed SiPM (1-PDE)"]
    print(f"Det/(Det+Missed) = {100 * d / (d + mi):.1f} %   (FLC pie: {100 * 4.33 / 6.82:.1f} %)")
