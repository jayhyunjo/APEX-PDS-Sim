#!/usr/bin/env python3
"""Sankey photon-flow diagram for the Reference-DELTA simulation.

Reproduces the style of the Valencia-MC flow diagrams (Ureña et al.,
APEX workshop 2025-03-12, slides 7-9) from a tracking-enabled PTPSim /
APEX-PDS-Sim output file.

Each node is a photon population; each ribbon is a transition, labelled
with the absolute count, R (= % of the parent node) and A (= % of all
generated photons) -- the same R/A convention the Valencia diagrams use.

The wavelength chain is monochromatic by construction (128 -> 350 ->
430 nm), so a track's starting wavelength uniquely identifies its
generation and no parent/daughter linkage is needed.  If the optics are
ever switched to realistic spectra the bands overlap and this assumption
breaks -- see DELTA_README.md ("Sankey diagrams").

Usage:
    python3 utilities/delta_sankey.py <tracked.root> [-n PHOTONS_PER_EVENT]
                                      [-o out.png] [--title TEXT]
"""
import argparse
import sys
from collections import Counter

import numpy as np
import uproot

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch

HC = 1239.841984  # eV nm

# stack bounding box used to classify escapes (mm), see delta.geo;
# --stack XL XH replaces the x-range for another geometry (ref2.geo:
# -3.11 5.51)
XL, XH, YH, ZH = -5.76, 2.76, 225.05, 247.55


def is_sipm(v):
    return v.startswith("sipm")          # sipm_array* (delta.geo), sipms_* (ref2.geo)


def is_foil(v):
    return v.startswith("vik_") or v.startswith("foil")


def is_outside(v):
    return v in ("world", "inner_surface")   # ref2.geo: photons end at the LAr box wall


def classify_escape(xs, ys, zs):
    """Which face of the detector-stack box did this track leave through?"""
    inside = (xs >= XL) & (xs <= XH) & (np.abs(ys) <= YH) & (np.abs(zs) <= ZH)
    idx = np.flatnonzero(inside)
    if not len(idx):
        return "lateral"
    i = idx[-1]
    if i + 1 >= len(xs):
        return "lateral"
    d = (xs[i + 1] - xs[i], ys[i + 1] - ys[i], zs[i + 1] - zs[i])
    p = (xs[i], ys[i], zs[i])
    bounds = ((XL, XH, "backward", "behind"), (-YH, YH, "lateral", "lateral"),
              (-ZH, ZH, "lateral", "lateral"))
    best, face = np.inf, "lateral"
    for dd, pp, (lo, hi, neg, pos) in zip(d, p, bounds):
        if dd < -1e-12:
            t = (lo - pp) / dd
            if t < best:
                best, face = t, neg
        elif dd > 1e-12:
            t = (hi - pp) / dd
            if t < best:
                best, face = t, pos
    return face


def extract_one(fname, n_per_event):
    f = uproot.open(fname)
    meta = f["meta"].arrays(library="ak")[0]
    pmap = dict(zip(np.asarray(meta["processCodeMap.second"]).tolist(),
                    list(meta["processCodeMap.first"])))
    vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                    list(meta["volumeCodeMap.first"])))
    t = f["output"]
    a = t.arrays(["trackKE", "trackProcess", "trackVolume",
                  "trackPosX", "trackPosY", "trackPosZ",
                  "mcpecount", "mcPEWavelength"], library="ak")

    n_events = len(a["mcpecount"])
    n_gen = n_events * n_per_event

    # photoelectrons, split by band (mcPEWavelength is in mm)
    pe_wl = np.concatenate([np.asarray(x) for x in a["mcPEWavelength"] if len(x)]) \
        if n_events else np.array([])
    pe_wl_nm = pe_wl * 1.0e6
    det_430 = int(np.sum(pe_wl_nm >= 400.0))
    det_350 = int(np.sum(pe_wl_nm < 400.0))

    c = Counter()
    for iev in range(n_events):
        kes = a["trackKE"][iev]
        procs = a["trackProcess"][iev]
        vols = a["trackVolume"][iev]
        for itr in range(len(kes)):
            ke = np.asarray(kes[itr])
            if not len(ke) or ke[0] <= 0:
                continue
            wl = HC / (ke[0] * 1e6)
            band = 128 if wl < 200 else (350 if wl < 400 else 430)
            c[f"n{band}"] += 1
            lastp = pmap[int(procs[itr][-1])]
            lastv = vmap[int(vols[itr][-1])]
            if is_sipm(lastv):
                fate = "sipm"
            elif is_foil(lastv):
                fate = "vikuiti"
            elif is_outside(lastv):
                fate = classify_escape(np.asarray(a["trackPosX"][iev][itr]),
                                       np.asarray(a["trackPosY"][iev][itr]),
                                       np.asarray(a["trackPosZ"][iev][itr]))
            elif lastv == "WLS" and lastp == "Attenuation":
                fate = "abs_wls"
            elif lastv == "PTPCoating" and lastp == "Attenuation":
                fate = "abs_ptp"
            else:
                fate = "other"
            c[f"{band}_{fate}"] += 1
    return c, n_gen, det_430, det_350


def extract(fnames, n_per_event):
    tot = Counter(); n_gen = 0; d430 = 0; d350 = 0
    for fn in fnames:
        c, n, a, b = extract_one(fn, n_per_event)
        tot.update(c); n_gen += n; d430 += a; d350 += b
        print(f"  read {fn}: {n:,} photons")
    return tot, n_gen, d430, d350



# ----------------------------------------------------------------------
# Fast path: read the compact per-track summary (ptk* branches) instead of
# full trajectories.  A 200k-photon run costs ~6 MB this way against
# ~1.4 GB with include_tracking, and the lineage is exact rather than
# inferred from wavelength.  Requires /tracking/storeTrajectory 1 but NOT
# /rat/procset include_tracking 1.
# ----------------------------------------------------------------------
XL, XH, YH, ZH = -5.76, 2.76, 225.05, 247.55
PLATE_HALF_X = 2.75


def has_summary(fname):
    return "ptkParentID" in uproot.open(fname)["output"].keys()


def extract_summary(fnames, n_per_event):
    """Same Counter contract as extract(), built from the ptk* summary."""
    tot = Counter()
    n_gen = 0
    d430 = d350 = 0
    for fn in fnames:
        f = uproot.open(fn)
        meta = f["meta"].arrays(library="ak")[0]
        pmap = dict(zip(np.asarray(meta["processCodeMap.second"]).tolist(),
                        list(meta["processCodeMap.first"])))
        vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                        list(meta["volumeCodeMap.first"])))
        a = f["output"].arrays(
            ["ptkWavelength0", "ptkLastProcess", "ptkLastVolume",
             "ptkLastX", "ptkLastY", "ptkLastZ",
             "mcpecount", "mcPEWavelength"], library="ak")
        n_gen += len(a["mcpecount"]) * n_per_event
        if len(a["mcPEWavelength"]):
            w = np.concatenate([np.asarray(x) for x in a["mcPEWavelength"]]) * 1e6
            d430 += int(np.sum(w >= 400.0))
            d350 += int(np.sum(w < 400.0))
        for iev in range(len(a["ptkWavelength0"])):
            wl = np.asarray(a["ptkWavelength0"][iev])
            if not len(wl):
                continue
            lp = np.asarray(a["ptkLastProcess"][iev])
            lv = np.asarray(a["ptkLastVolume"][iev])
            xs = np.asarray(a["ptkLastX"][iev])
            ys = np.asarray(a["ptkLastY"][iev])
            zs = np.asarray(a["ptkLastZ"][iev])
            for i in range(len(wl)):
                band = 128 if wl[i] < 200 else (350 if wl[i] < 400 else 430)
                tot[f"n{band}"] += 1
                proc, vol = pmap[int(lp[i])], vmap[int(lv[i])]
                if is_sipm(vol):
                    fate = "sipm"
                elif is_foil(vol):
                    fate = "vikuiti"
                elif vol == "world":
                    # which face of the stack box did it leave through?
                    dx = min(abs(xs[i] - XL), abs(xs[i] - XH))
                    dy = abs(abs(ys[i]) - YH)
                    dz = abs(abs(zs[i]) - ZH)
                    if dx <= dy and dx <= dz:
                        fate = "backward" if xs[i] < 0 else "behind"
                    else:
                        fate = "lateral"
                elif vol == "WLS" and proc == "Attenuation":
                    fate = "abs_wls"
                elif vol == "PTPCoating" and proc == "Attenuation":
                    fate = "abs_ptp"
                else:
                    fate = "other"
                tot[f"{band}_{fate}"] += 1
    return tot, n_gen, d430, d350


def build_flows(c, n_gen, det_430, det_350):
    """Return (nodes, flows). Flow = (src, dst, value, label)."""
    n350, n430 = c["n350"], c["n430"]
    abs_ptp = c["128_abs_ptp"]
    plqy_fail_ptp = abs_ptp - n350           # absorbed but not re-emitted
    no_interact = c["n128"] - abs_ptp        # reflected / missed the film

    abs_wls = c["350_abs_wls"]
    plqy_fail_bbt = abs_wls - n430

    sipm350 = c["350_sipm"]
    sipm430 = c["430_sipm"]
    miss_430 = sipm430 - det_430
    miss_350 = sipm350 - det_350

    flows = [
        ("gen", "ptp", abs_ptp, "Absorbed by pTP"),
        ("gen", "lost1", no_interact, "Escaped / not absorbed"),
        ("ptp", "w350", n350, "WLSed by pTP → 350 nm"),
        ("ptp", "lost2", plqy_fail_ptp, "pTP PLQY fail"),
        ("w350", "wls", abs_wls, "Absorbed by WLSp"),
        ("w350", "esc350b", c["350_backward"], "Escaped backward"),
        ("w350", "esc350l", c["350_lateral"] + c["350_behind"], "Escaped lateral / behind"),
        ("w350", "det350", sipm350, "Reached SiPM (350 nm)"),
        ("w350", "lost3", c["350_vikuiti"] + c["350_other"], "Absorbed: Vikuiti / other"),
        ("wls", "w430", n430, "WLSed by BBT → 430 nm"),
        ("wls", "lost4", plqy_fail_bbt, "BBT PLQY fail"),
        ("w430", "det430", sipm430, "Reached SiPM (430 nm)"),
        ("w430", "absb", c["430_abs_wls"], "Absorbed in bulk PMMA"),
        ("w430", "esc430", c["430_lateral"] + c["430_backward"] + c["430_behind"],
         "Escaped PMMA faces (non-TIR)"),
        ("w430", "lost5", c["430_vikuiti"] + c["430_other"], "Absorbed: Vikuiti / other"),
    ]
    detail = {"det430": (det_430, miss_430), "det350": (det_350, miss_350)}
    return [f for f in flows if f[2] > 0], detail


def ribbon(ax, x0, y0, x1, y1, h0, h1, color, alpha=0.45):
    """Smooth flow ribbon between two node slots."""
    dx = (x1 - x0) * 0.5
    verts = [(x0, y0), (x0 + dx, y0), (x1 - dx, y1), (x1, y1),
             (x1, y1 - h1), (x1 - dx, y1 - h1), (x0 + dx, y0 - h0), (x0, y0 - h0), (x0, y0)]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
             Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor=color,
                           edgecolor="none", alpha=alpha, zorder=1))


NODE_STYLE = {
    "gen":  ("Generated\n128 nm", "#4C6FBF"),
    "ptp":  ("Absorbed\nby pTP", "#D9534F"),
    "w350": ("WLSed by pTP\n350 nm", "#6FA8DC"),
    "wls":  ("Absorbed\nby WLSp", "#8E7CC3"),
    "w430": ("WLSed by BBT\n430 nm", "#3D85C6"),
    "det430": ("SiPM\n430 nm", "#38A169"),
    "det350": ("SiPM\n350 nm", "#38A169"),
    "absb": ("Absorbed\nbulk PMMA", "#8E7CC3"),
    "esc430": ("Escaped\nPMMA faces", "#E8A33D"),
    "esc350b": ("Escaped\nbackward", "#E06C5A"),
    "esc350l": ("Escaped\nlateral", "#E8A33D"),
    "lost1": ("Not absorbed", "#B0B0B0"),
    "lost2": ("pTP PLQY fail", "#8A8A8A"),
    "lost3": ("Vikuiti / other", "#B0B0B0"),
    "lost4": ("BBT PLQY fail", "#8A8A8A"),
    "lost5": ("Vikuiti / other", "#B0B0B0"),
}
COLUMN = {"gen": 0, "lost1": 1, "ptp": 1, "lost2": 2, "w350": 2,
          "esc350b": 3, "esc350l": 3, "det350": 3, "lost3": 3, "wls": 3,
          "lost4": 4, "w430": 4,
          "det430": 5, "absb": 5, "esc430": 5, "lost5": 5}


def render(flows, detail, n_gen, out, title):
    totals = Counter()
    for s_, d, v, _ in flows:
        totals[d] += v
    totals["gen"] = n_gen
    sources = {s_ for s_, _, _, _ in flows}

    cols = {}
    for n, ci in COLUMN.items():
        if totals.get(n, 0) > 0:
            cols.setdefault(ci, []).append(n)

    scale = 1.0 / n_gen
    gap = 0.055
    pos = {}
    for ci, names in cols.items():
        total_h = sum(totals[n] * scale for n in names)
        y = 0.5 + (total_h + gap * (len(names) - 1)) / 2.0
        for n in names:
            h = totals[n] * scale
            pos[n] = [ci, y, h, y]
            y -= h + gap

    fig, ax = plt.subplots(figsize=(19, 9.5))
    xw = 0.11
    incoming = {n: pos[n][1] for n in pos}
    ribbon_labels = []

    for s_, d, v, lab in flows:
        if s_ not in pos or d not in pos:
            continue
        h = v * scale
        x0 = pos[s_][0] + xw
        x1 = pos[d][0]
        y0, y1 = pos[s_][3], incoming[d]
        ribbon(ax, x0, y0, x1, y1, h, h, NODE_STYLE[d][1])
        pos[s_][3] -= h
        incoming[d] -= h
        if v / n_gen < 0.004:          # skip labels on negligible ribbons
            continue
        r = 100.0 * v / totals[s_] if totals[s_] else 0.0
        ribbon_labels.append([x0 + (x1 - x0) * 0.52, (y0 + y1) / 2.0 - h / 2.0,
                              f"{lab}\n{v:,}  (R {r:.1f}%, A {100.0*v/n_gen:.2f}%)"])

    # de-collide ribbon labels that share an x-band
    ribbon_labels.sort(key=lambda t: (round(t[0], 2), -t[1]))
    LSEP = 0.052
    for i in range(1, len(ribbon_labels)):
        xp, yp, _ = ribbon_labels[i - 1]
        xc, yc, _ = ribbon_labels[i]
        if abs(xc - xp) < 0.30 and yp - yc < LSEP:
            ribbon_labels[i][1] = yp - LSEP
    for xc, yc, txt in ribbon_labels:
        ax.text(xc, yc, txt, ha="center", va="center", fontsize=6.8, zorder=4,
                color="#1a1a1a",
                bbox=dict(boxstyle="round,pad=0.2", fc="white",
                          ec="#cccccc", lw=0.4, alpha=0.88))

    # place leaf labels top-to-bottom per column, nudging apart collisions
    leaf_y = {}
    MINSEP = 0.030
    for ci in sorted(cols):
        last = None
        for n in sorted(cols[ci], key=lambda k: -pos[k][1]):
            if n in sources and n != "gen":
                continue
            yc = pos[n][1] - pos[n][2] / 2.0
            if last is not None and last - yc < MINSEP:
                yc = last - MINSEP
            leaf_y[n] = yc
            last = yc

    for n, (ci, top, h, _) in pos.items():
        lbl, col = NODE_STYLE[n]
        ax.add_patch(plt.Rectangle((ci, top - h), xw, h, facecolor=col,
                                   edgecolor="none", zorder=3))
        extra = ""
        if n in detail:
            det, miss = detail[n]
            extra = f"  →  detected {det:,} / missed {miss:,}"
        txt = f"{lbl}\n{totals[n]:,}  ({100.0*totals[n]/n_gen:.2f}%){extra}"
        if n in sources and n != "gen":
            ax.text(ci + xw / 2.0, top - h / 2.0, txt, ha="center",
                    va="center", fontsize=7.6, fontweight="bold",
                    color="white", zorder=5)
        else:
            # leaf (or the source node): label outside the bar
            ha, xoff = ("left", ci + xw + 0.04) if n != "gen" else ("right", ci - 0.04)
            ax.text(xoff, leaf_y.get(n, top - h / 2.0), txt.replace("\n", " — "), ha=ha,
                    va="center", fontsize=7.6, fontweight="bold",
                    color=col if n != "gen" else "#333333", zorder=5)

    maxcol = max(COLUMN.values())
    ax.set_xlim(-1.05, maxcol + xw + 1.25)
    ax.set_ylim(-0.08, 1.10)
    ax.axis("off")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=14)
    fig.text(0.5, 0.012,
             "R = % of parent population   |   A = % of all generated photons"
             "   (Valencia-MC convention)",
             ha="center", fontsize=8.5, color="#555555")
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print(f"wrote {out}")




# ----------------------------------------------------------------------
# Valencia-MC visual style (Ureña et al., slides 7-9): monospace labels,
# uniformly grey ribbons, coloured node bars, terminal labels written to
# the right of their node as "Name (N #, R xx%, A xx%)".
# ----------------------------------------------------------------------
VAL_NODE_COLOR = {
    "gen": "#7b86c6", "ptp": "#e8766a", "w350": "#6fc6d8", "wls": "#8fb3e0",
    "w430": "#6fa8dc", "det430": "#f2a0c0", "det350": "#f2a0c0",
    "absb": "#c4a0e0", "esc430": "#f0a860", "esc350b": "#f0a860",
    "esc350l": "#f0d060", "lost1": "#b8b8b8", "lost2": "#9fd49f",
    "lost3": "#b8b8b8", "lost4": "#9fd49f", "lost5": "#b8b8b8",
}
VAL_NAME = {
    "gen": "Generated by LAr", "ptp": "Absorbed by PTPc",
    "w350": "WLSed by PTPc", "wls": "Absorbed by WLSp",
    "w430": "WLSed by WLSp", "det430": "Abs./det. by SiPM (430nm)",
    "det350": "Abs./det. by SiPM (350nm)", "absb": "Absorbed by WLSp bulk",
    "esc430": "Escaped the APEX (430nm)", "esc350b": "Escaped the APEX (backward)",
    "esc350l": "Escaped the APEX (lateral)", "lost1": "Not absorbed by PTPc",
    "lost2": "PLQY fail (PTPc)", "lost3": "Abs. by Ref. foil / other",
    "lost4": "PLQY fail (WLSp)", "lost5": "Abs. by Ref. foil / other",
}




# Valencia topology: three process columns, every terminal in the far-right
# column -- the layout of the Ureña et al. flow diagrams.
VCOL = {"gen": 0, "w350": 1, "w430": 2,
        "sipm430": 3, "absb": 3, "esc430": 3, "foil430": 3,
        "esc_b": 3, "esc_l": 3, "sipm350": 3, "abs_wlsp": 3, "foil350": 3,
        "esc_vuv": 3, "abs_ptpc": 3}
VORDER = ["sipm430", "absb", "esc430", "foil430",
          "esc_b", "esc_l", "sipm350", "abs_wlsp", "foil350",
          "esc_vuv", "abs_ptpc"]
VNAME = {
    "gen": "Scintillated by LAr", "w350": "WLSed by PTPc", "w430": "WLSed by WLSp",
    "sipm430": "Abs./det. by SiPM (430nm)", "absb": "Absorbed by WLSp bulk",
    "esc430": "Escaped the APEX (430nm)", "foil430": "Abs. by Ref. foil / other",
    "esc_b": "Escaped the APEX (backward)", "esc_l": "Escaped the APEX (lateral)",
    "sipm350": "Abs./det. by SiPM (350nm)", "abs_wlsp": "Absorbed by WLSp (PLQY fail)",
    "foil350": "Abs. by Ref. foil / other (350nm)",
    "esc_vuv": "Escaped the APEX (VUV)", "abs_ptpc": "Absorbed by PTPc (PLQY fail)",
}
VNODECOL = {"gen": "#7b86c6", "w350": "#e8766a", "w430": "#5fc0d4",
            "sipm430": "#e87ea8", "absb": "#b094d8", "esc430": "#f0a860",
            "foil430": "#b8b8b8", "esc_b": "#f0845c", "esc_l": "#f0d060",
            "sipm350": "#e87ea8", "abs_wlsp": "#f0c060", "foil350": "#b8b8b8",
            "esc_vuv": "#8fd48f", "abs_ptpc": "#8a8a8a"}


def build_flows_valencia(c, n_gen, det_430, det_350):
    n350, n430 = c["n350"], c["n430"]
    abs_ptp = c["128_abs_ptp"]
    abs_wls = c["350_abs_wls"]
    flows = [
        ("gen", "w350", n350),
        ("gen", "esc_vuv", c["n128"] - abs_ptp),
        ("gen", "abs_ptpc", abs_ptp - n350),
        ("w350", "w430", n430),
        ("w350", "esc_b", c["350_backward"]),
        ("w350", "esc_l", c["350_lateral"] + c["350_behind"]),
        ("w350", "sipm350", c["350_sipm"]),
        ("w350", "abs_wlsp", abs_wls - n430),
        ("w350", "foil350", c["350_vikuiti"] + c["350_other"]),
        ("w430", "sipm430", c["430_sipm"]),
        ("w430", "absb", c["430_abs_wls"]),
        ("w430", "esc430", c["430_lateral"] + c["430_backward"] + c["430_behind"]),
        ("w430", "foil430", c["430_vikuiti"] + c["430_other"]),
    ]
    detail = {"sipm430": (det_430, c["430_sipm"] - det_430),
              "sipm350": (det_350, c["350_sipm"] - det_350)}
    return [f for f in flows if f[2] > 0], detail


def render_valencia(c, n_gen, det430, det350, out, pce, config):
    """Valencia-MC style: grey ribbons, coloured bars, every terminal on
    the far right with its label beside the bar.  Node heights are
    proportional with a minimum size (plotly behaviour) so small
    populations stay visible."""
    flows, detail = build_flows_valencia(c, n_gen, det430, det350)
    totals = Counter()
    for s_, d, v in flows:
        totals[d] += v
    totals["gen"] = n_gen
    parent = {d: s_ for s_, d, v in flows}

    K = 0.66          # global vertical scale
    MINH = 0.026      # minimum drawn node height
    GAP = 0.018
    scale = K / n_gen

    def nh(n):        # drawn height
        return max(totals[n] * scale, MINH)

    pos = {}
    # process columns (proportional; they are large)
    for n, ytop in (("gen", 0.86), ("w350", 0.78), ("w430", 0.93)):
        pos[n] = [VCOL[n], ytop, totals[n] * scale]
    # far-right terminals: fixed order, packed
    term = [n for n in VORDER if totals.get(n, 0) > 0]
    tot_h = sum(nh(n) for n in term) + GAP * (len(term) - 1)
    y = 0.5 + tot_h / 2.0
    for n in term:
        pos[n] = [VCOL[n], y, nh(n)]
        y -= nh(n) + GAP

    fig, ax = plt.subplots(figsize=(19, 9.6))
    xw = 0.05
    # ribbon cursors: outgoing from top of source; incoming centred in node
    out_cur = {n: pos[n][1] for n in pos}
    in_cur = {}
    for n in term:
        in_cur[n] = pos[n][1] - (pos[n][2] - totals[n] * scale) / 2.0
    for n in ("w350", "w430"):
        in_cur[n] = pos[n][1]

    for s_, d, v in flows:
        h = v * scale
        ribbon(ax, pos[s_][0] + xw, out_cur[s_], pos[d][0], in_cur[d],
               h, h, "#a6a6a6", alpha=0.42)
        out_cur[s_] -= h
        in_cur[d] -= h

    mono = {"family": "DejaVu Sans Mono"}
    for n, (ci, top, h) in pos.items():
        ax.add_patch(plt.Rectangle((ci, top - h), xw, h,
                                   facecolor=VNODECOL.get(n, "#b0b0b0"),
                                   edgecolor="none", zorder=3))

    def label(n):
        v = totals[n]
        r = f"R {100.0 * v / totals[parent[n]]:.2f}%, " if n in parent else ""
        t = f"{VNAME.get(n, n)} ({v} #, {r}A {100.0 * v / n_gen:.2f}%)"
        if n in detail:
            t += f" [det {detail[n][0]}]"
        return t

    for n in ("gen", "w350", "w430"):
        ax.text(pos[n][0] + xw / 2.0, pos[n][1] - pos[n][2] / 2.0, label(n),
                ha="center", va="center", fontsize=8.2, zorder=6, fontdict=mono,
                color="#111111",
                bbox=dict(boxstyle="square,pad=0.3", fc="white",
                          ec="#888888", lw=0.6, alpha=0.95))
    for n in term:
        ax.text(pos[n][0] - 0.02, pos[n][1] - pos[n][2] / 2.0, label(n),
                ha="right", va="center", fontsize=8.2, zorder=6, fontdict=mono,
                color="#111111",
                bbox=dict(boxstyle="square,pad=0.18", fc="white",
                          ec="none", alpha=0.85))

    ax.set_xlim(-0.03, 3 + xw + 0.06)
    ax.set_ylim(-0.02, 1.06)
    ax.axis("off")
    ax.set_title(f"{config}, PCE={pce:.3f}%", fontsize=13,
                 fontdict=mono, loc="center", pad=18)
    fig.tight_layout()
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print(f"wrote {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rootfile", nargs="+")
    ap.add_argument("-n", type=int, default=100, help="photons per event")
    ap.add_argument("-o", default="delta_sankey.png")
    ap.add_argument("--title", default=None)
    ap.add_argument("--style", choices=["apex", "valencia"], default="apex",
                    help="apex = colour-coded; valencia = Ureña et al. slide style")
    ap.add_argument("--stack", type=float, nargs=2, metavar=("XL", "XH"), default=None,
                    help="x-range of the stack box (mm); default is delta.geo's")
    ap.add_argument("--full", action="store_true",
                    help="classify from the stored steps even if the ptk* summary exists")
    ap.add_argument("--config", default="APEX side sipms (27+27) with detached substrate with pTP, no backplane foil",
                    help="configuration text in the valencia-style title")
    args = ap.parse_args()
    if args.stack:
        global XL, XH
        XL, XH = args.stack

    if has_summary(args.rootfile[0]) and not args.full:
        print('  using the ptk* summary (no full trajectories needed)')
        c, n_gen, det430, det350 = extract_summary(args.rootfile, args.n)
    else:
        c, n_gen, det430, det350 = extract(args.rootfile, args.n)
    flows, detail = build_flows(c, n_gen, det430, det350)
    pce = 100.0 * (det430 + det350) / n_gen
    title = args.title or (
        f"Reference DELTA — photon flow   (APEX-PDS-Sim, {n_gen:,} photons)\n"
        f"PCE = {pce:.2f} %   "
        f"[430 nm: {100.0*det430/n_gen:.2f} %  +  350 nm: {100.0*det350/n_gen:.2f} %]")

    print(f"N_generated = {n_gen}")
    for s, d, v, lab in flows:
        print(f"  {s:>6s} -> {d:<8s} {v:8,d}  A={100.0*v/n_gen:6.2f}%   {lab}")
    print(f"PCE = {pce:.3f} %")
    if args.style == "valencia":
        render_valencia(c, n_gen, det430, det350, args.o, pce, args.config)
    else:
        render(flows, detail, n_gen, args.o, title)


if __name__ == "__main__":
    main()
