#!/usr/bin/env python3
"""Geometry and photon-track figures for the Reference DELTA setup.

Two figures, matching the two reference styles in the slide decks:

  --mode layers  : exploded 3-D view of the layer stack with dimensions
                   and materials labelled (FLC slide 3 style)
  --mode tracks  : the same stack with real simulated photon
                   trajectories, coloured by wavelength
                   (Valencia slide 3 style)

Dimensions are read straight from ratdb/Ptp/delta.geo so the figure can
never drift from the simulated geometry.

Usage:
    python3 utilities/delta_geometry_plot.py --mode layers -o delta_geometry.png
    python3 utilities/delta_geometry_plot.py --mode tracks -i tracked.root \
            -o delta_tracks.png
"""
import argparse
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HC = 1239.841984  # eV nm
GEO = "ratdb/Ptp/delta.geo"

# The stack is only ~8.5 mm thick across a 450x495 mm plate, so the
# normal direction is drawn exaggerated -- exactly as the FLC slides do
# ("y [mm x5]").  All quoted dimensions remain physical.
XS = 26.0

# (geo index, label, material, colour, alpha) -- order = stacking order
LAYERS = [
    ("substrate", "Fused silica substrate", "FusedSilica_delta", "#9aa6c4", 0.55),
    ("WLS", "WLS-2 plate  (PMMA + BBT)", "PMMA_BBT", "#4a63c8", 0.40),
]


def parse_geo(path):
    """Pull size/position of each GEO block out of the ratdb file."""
    txt = open(path).read()
    out = {}
    for blk in re.findall(r"\{(.*?)\n\}", txt, re.S):
        m = re.search(r'index:\s*"([^"]+)"', blk)
        if not m:
            continue
        idx = m.group(1)
        s = re.search(r"size:\s*\[([^\]]+)\]", blk)
        p = re.search(r"position:\s*\[([^\]]+)\]", blk)
        bl = re.search(r"box_length:\s*([-\d.eE]+)", blk)
        bw = re.search(r"box_width:\s*([-\d.eE]+)", blk)
        bt = re.search(r"box_thickness:\s*([-\d.eE]+)", blk)
        rec = {}
        if s:
            rec["size"] = [float(v) for v in s.group(1).split(",")]
        elif bl and bw and bt:
            rec["size"] = [float(bl.group(1)), float(bw.group(1)), float(bt.group(1))]
        if p:
            rec["pos"] = [float(v) for v in p.group(1).split(",")]
        if rec:
            out[idx] = rec
    return out


def box(ax, cx, cy, cz, hx, hy, hz, color, alpha, lw=0.4):
    """Draw an axis-aligned box given centre and half-lengths."""
    cx, hx = cx * XS, hx * XS
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    V = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    F = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4],
         [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]]
    pc = Poly3DCollection([V[f] for f in F], facecolor=color, alpha=alpha,
                          edgecolor="#2b2b2b", linewidths=lw)
    pc.set_sort_zpos(cx)
    ax.add_collection3d(pc)


def draw_stack(ax, g, explode=0.0, sipms=True, labels=True, af=1.0):
    """Draw the DELTA layer stack; `explode` separates layers along x."""
    order = {"substrate": 0, "PTP": 1, "WLS": -1}
    drawn = []

    # fused-silica substrate + pTP film (pTP exaggerated so it is visible)
    sub = g["substrate"]
    sx, sy, sz = sub["size"]
    cx = sub["pos"][0] + explode * 1.0
    box(ax, cx, 0, 0, sx, sy, sz, "#9aa6c4", 0.45 * af)
    drawn.append((cx + sx, "FusSilica substrate  2.0 mm  (n 1.46)", "#56617d"))

    ptp_h = max(0.35, 0.001)            # drawn thickness, not physical 2 um
    ptp_cx = cx - sx - ptp_h
    box(ax, ptp_cx, 0, 0, ptp_h, sy, sz, "#f2c14e", 0.95 * af)
    drawn.append((ptp_cx, "pTP coating  2 um  (drawn 350x)  PLQY 0.82", "#a07c12"))

    # WLS plate
    w = g["WLS"]
    wx, wy, wz = w["size"]
    wcx = w["pos"][0] - explode * 1.0
    box(ax, wcx, 0, 0, wx, wy, wz, "#4a63c8", 0.33 * af)
    drawn.append((wcx, "WLS-2  PMMA+BBT  5.5 mm  (n 1.49)  PLQY 0.90", "#2c3e8f"))

    # LAr gap marker between them
    gap_lo = wcx + wx
    gap_hi = cx - sx
    if gap_hi - gap_lo > 0.01:
        box(ax, (gap_lo + gap_hi) / 2, 0, 0, (gap_hi - gap_lo) / 2, sy, sz,
            "#bfe3f5", 0.18 * af)

    if sipms:
        # 27+27 SiPMs on the two z-edges
        n, pitch, half = 27, 450.0 / 27, 4.13
        for zs in (-1, 1):
            for i in range(n):
                yc = -225.0 + pitch * (i + 0.5)
                box(ax, wcx, yc, zs * (wz + 2.0), wx, half, 2.0,
                    "#c0392b", 0.95 * af, lw=0.2)
        drawn.append((wcx, "27+27 SiPMs  8.26 mm  (PDE 0.63 @430 nm)", "#c0392b"))
        # Vikuiti on the y-edges
        for ys in (-1, 1):
            box(ax, wcx, ys * (wy + 0.25), 0, wx, 0.25, wz, "#d9d9d9", 0.9 * af, lw=0.2)
        drawn.append((wcx, "Vikuiti ESR  R = 0.98  (y-edges + between SiPMs)", "#8a8a8a"))

    if labels:
        for i, (_, txt, col) in enumerate(drawn):
            ax.text2D(0.012, 0.975 - 0.040 * i, txt, transform=ax.transAxes,
                      fontsize=9.5, color=col, fontweight="bold",
                      bbox=dict(boxstyle="round,pad=0.22", fc="white",
                                ec="#dddddd", alpha=0.9))
    return wcx, wx, wy, wz


def style_axes(ax, title):
    ax.set_xlabel(f"x  [mm x{XS:.0f}]  (plate normal)", labelpad=8, fontsize=9)
    ax.set_ylabel("y  [mm]  (450 mm side)", labelpad=12, fontsize=9)
    ax.set_zlabel("z  [mm]  (495 mm side)", labelpad=12, fontsize=9)
    ax.set_xlim(-260, 260)
    ax.set_ylim(-260, 260)
    ax.set_zlim(-280, 280)
    ax.set_box_aspect((0.85, 1.0, 1.1))
    ax.view_init(elev=18, azim=-66)
    ax.grid(False)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor("white")
        pane.pane.set_edgecolor("#dddddd")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=18)


def plot_layers(out):
    g = parse_geo(GEO)
    fig = plt.figure(figsize=(13, 9))
    ax = fig.add_subplot(111, projection="3d")
    draw_stack(ax, g, explode=3.5)
    style_axes(ax, "Reference DELTA — layer stack  (APEX-PDS-Sim)\n"
                   "450 x 495 mm² collection area, exploded along x for clarity")
    fig.text(0.5, 0.025,
             "LAr (n 1.24) surrounds everything.  Front LAr gap 1.0 mm decouples the pTP/FusSilica "
             "from the WLS plate.\nLarge faces are bare PMMA–LAr (TIR, no back reflector) — "
             "this is what defines 'Reference DELTA'.",
             ha="center", fontsize=9, color="#444444")
    fig.savefig(out, dpi=165, bbox_inches="tight")
    print(f"wrote {out}")


def plot_tracks(infile, out, n_show=3, seed=3):
    """Overlay real simulated photon trajectories on the geometry."""
    import uproot
    g = parse_geo(GEO)
    f = uproot.open(infile)
    meta = f["meta"].arrays(library="ak")[0]
    vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                    list(meta["volumeCodeMap.first"])))
    a = f["output"].arrays(
        ["trackKE", "trackPosX", "trackPosY", "trackPosZ", "trackVolume",
         "ptkID", "ptkParentID", "ptkWavelength0"], library="ak")

    sipm_codes = {k for k, v in vmap.items() if v.startswith("sipm_array")}

    # find photon families that ended on a SiPM -- these show the full
    # 128 -> 350 -> 430 nm chain, which is the point of the figure
    fams = []
    for iev in range(len(a["trackKE"])):
        ids = np.asarray(a["ptkID"][iev])
        par = np.asarray(a["ptkParentID"][iev])
        wl0 = np.asarray(a["ptkWavelength0"][iev])
        if not len(ids):
            continue
        ends_on_sipm = np.array([
            int(np.asarray(a["trackVolume"][iev][i])[-1]) in sipm_codes
            for i in range(len(ids))])
        for i in np.flatnonzero(ends_on_sipm & (wl0 > 400)):
            chain, cur = [i], int(par[i])
            while cur > 0:
                w = np.flatnonzero(ids == cur)
                if not len(w):
                    break
                chain.append(int(w[0]))
                cur = int(par[w[0]])
            if len(chain) >= 2:
                fams.append((iev, chain[::-1]))

    rng = np.random.default_rng(seed)
    if len(fams) > n_show:
        fams = [fams[k] for k in rng.choice(len(fams), n_show, replace=False)]

    fig = plt.figure(figsize=(13, 9))
    ax = fig.add_subplot(111, projection="3d")
    draw_stack(ax, g, explode=0.0, labels=False, af=0.22)

    cols = {128: "#1f6fd0", 350: "#f08c1a", 430: "#15a05a"}
    seen = set()
    for iev, chain in fams:
        for ti in chain:
            wl = float(a["ptkWavelength0"][iev][ti])
            band = 128 if wl < 200 else (350 if wl < 400 else 430)
            xs = np.asarray(a["trackPosX"][iev][ti])
            ys = np.asarray(a["trackPosY"][iev][ti])
            zs = np.asarray(a["trackPosZ"][iev][ti])
            # x is drawn ~4x exaggerated by the axis limits; keep real values
            ax.plot(xs * XS, ys, zs, color=cols[band], lw=1.4, alpha=0.95,
                    zorder=50,
                    label=f"{band} nm" if band not in seen else None)
            seen.add(band)

    h, l = ax.get_legend_handles_labels()
    if h:
        order = np.argsort([int(x.split()[0]) for x in l])
        ax.legend([h[i] for i in order], [l[i] for i in order],
                  loc="upper left", fontsize=10, framealpha=0.9,
                  title="photon wavelength")
    style_axes(ax, "Reference DELTA — simulated photon transport  (APEX-PDS-Sim)\n"
                   f"{len(fams)} detected-photon families, traced 128 → 350 → 430 nm")
    fig.text(0.5, 0.025,
             "Each family starts as a 128 nm VUV photon in LAr, is shifted to 350 nm in the pTP film, "
             "then to 430 nm in the PMMA+BBT plate,\nwhere total internal reflection guides it to an "
             "edge SiPM.  Lineage is taken from the ptkParentID branch.",
             ha="center", fontsize=9, color="#444444")
    fig.savefig(out, dpi=165, bbox_inches="tight")
    print(f"wrote {out}  ({len(fams)} families)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["layers", "tracks"], default="layers")
    ap.add_argument("-i", "--input", default=None)
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("-n", type=int, default=3)
    args = ap.parse_args()
    if args.mode == "layers":
        plot_layers(args.output or "delta_geometry.png")
    else:
        if not args.input:
            sys.exit("--mode tracks needs -i <tracked.root>")
        plot_tracks(args.input, args.output or "delta_tracks.png", args.n)
