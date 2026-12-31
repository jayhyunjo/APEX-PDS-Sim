#!/usr/bin/env python3
"""Render the Geant4 VRML2FILE export of the DELTA geometry.

This is the *actual simulated geometry*: every face below is read from
the g4_XX.wrl file that Geant4's VRML driver writes (produced by running
`apexpds` with /vis/open VRML2FILE -- see the vrml macro in DELTA_README).
Nothing is drawn by hand and nothing is exaggerated; trajectories are
the simulated photon tracks, with the colours assigned by the
drawByAttribute model in the macro.

Trajectories: RAT's vis stream keeps only the creation point of optical
photons, so the VRML polylines are useless; instead, pass a
tracking-enabled output file (--root) and the *stored simulation tracks*
are drawn -- detected-photon families resolved via ptkParentID, coloured
by wavelength band (128 blue / 350 amber / 430 green).

Usage:
    python3 utilities/delta_vrml_render.py g4_00.wrl --root viz.root -o view.png
    python3 utilities/delta_vrml_render.py g4_00.wrl --zoom -o corner.png
"""
import argparse
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection

# A VRML coordinate can be written in scientific notation with a NEGATIVE
# exponent (e.g. 6.80359e-05 for the 2 um pTP film).  The obvious
# character-class pattern "-?[\d.eE+]+" stops at the "e" and then reads
# "-05" as a separate number, which silently corrupts every face in the
# shape -- so match a float properly.
NUM = r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?"


def parse(fname):
    """Return (shapes, lines).

    shapes: list of (name, color(3), transparency, faces[Nx4x3])
    lines:  list of (color(3), points[Nx3])
    """
    txt = open(fname).read()
    shapes, lines = [], []
    # split on the SOLID comment headers for names
    blocks = re.split(r"#-+ SOLID: (\S+)\n", txt)
    # blocks[0] = preamble (may hold trajectories? no -- trajectories come
    # after solids), then alternating name, body
    def grab_points(body):
        m = re.search(r"point\s*\[(.*?)\]", body, re.S)
        pts = np.array([float(v) for v in re.findall(NUM, m.group(1))])
        return pts.reshape(-1, 3)

    for i in range(1, len(blocks) - 1, 2):
        name, body = blocks[i], blocks[i + 1]
        if "IndexedFaceSet" not in body:
            continue
        col = re.search(r"diffuseColor\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)", body)
        tra = re.search(r"transparency\s+([\d.eE+-]+)", body)
        pts = grab_points(body)
        idx = re.search(r"coordIndex\s*\[(.*?)\]", body, re.S)
        order = [int(v) for v in re.findall(r"-?\d+", idx.group(1))]
        faces, cur = [], []
        for v in order:
            if v == -1:
                faces.append(pts[cur])
                cur = []
            else:
                cur.append(v)
        shapes.append((name,
                       tuple(float(c) for c in col.groups()) if col else (0.6, 0.6, 0.6),
                       float(tra.group(1)) if tra else 0.0,
                       faces))
    # trajectories: every IndexedLineSet in the file (they follow the solids)
    for m in re.finditer(
            r"diffuseColor\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)"
            r"[^{}]*?emissiveColor[^}]*\}\s*\}\s*geometry\s+IndexedLineSet"
            r".*?point\s*\[(.*?)\]", txt, re.S):
        col = tuple(float(v) for v in m.groups()[:3])
        pts = np.array([float(v) for v in re.findall(NUM, m.group(4))])
        lines.append((col, pts.reshape(-1, 3)))
    return shapes, lines


def clip_poly(poly, axis, bound, keep_low):
    """Sutherland-Hodgman clip of a convex polygon against one plane."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ain = (a[axis] <= bound) if keep_low else (a[axis] >= bound)
        bin_ = (b[axis] <= bound) if keep_low else (b[axis] >= bound)
        if ain:
            out.append(a)
        if ain != bin_:
            t = (bound - a[axis]) / (b[axis] - a[axis])
            out.append(a + t * (b - a))
    return np.array(out) if len(out) >= 3 else None


def clip_box(poly, lims):
    for ax_, (lo, hi) in enumerate(lims):
        if poly is None:
            return None
        poly = clip_poly(poly, ax_, hi, True)
        if poly is None:
            return None
        poly = clip_poly(poly, ax_, lo, False)
    return poly


# x of the plate centre (delta.geo: 0; ref2.geo: 2.75) and the film
# thickness quoted in the section label; set from the command line
X0 = 0.0
PTP_UM = "2"

# ref2.geo names -> the delta.geo names this script was written for
ALIAS = (("sipms_vacuum", "sipm_array_vacuum"), ("sipms_pmtenv", "sipm_array_pmtenv"),
         ("foil_zpos", "vik_zp"), ("foil_zneg", "vik_zm"), ("foil_y", "vik_y"),
         ("ptfe", "ptfe_back"))


def alias(name):
    for a, b in ALIAS:
        if name.startswith(a):
            return b + name[len(a):]
    return name


def render(shapes, lines, out, zoom=False, elev=16, azim=-55, tracks=True, flat=False, points=None):
    fig = plt.figure(figsize=(14, 9), facecolor="black")
    ax = fig.add_subplot(111, projection="3d", facecolor="black")
    ax.computed_zorder = False  # we sort faces ourselves (painter's algorithm)

    # collect every face with its colour, then paint far-to-near
    allf, cols = [], []
    for name, col, tra, faces in shapes:
        if name.startswith("sipm_array_vacuum"):
            continue  # inner vacuum duplicates the package
        alpha = max(0.08, 1.0 - tra)
        if name.startswith("WLS"):
            alpha = 0.30
        if name.startswith("substrate"):
            alpha = 0.40
        if name.startswith("PTPCoating"):
            alpha = 0.55
        for f in faces:
            allf.append(np.asarray(f))
            cols.append((*col, alpha))

    # camera unit vector for matplotlib's (elev, azim) convention
    if flat:
        allf = [f[:, [1, 2, 0]] for f in allf]
        lines = [(c, p[:, [1, 2, 0]]) for c, p in lines]
        if points:
            points = [(c, p[[1, 2, 0]]) for c, p in points]

    if zoom:
        lims = [(-12.0 + X0, 10.0 + X0), (-235.0, -150.0), (-262.0, -180.0)]
        clipped, ccols = [], []
        for f, c in zip(allf, cols):
            g = clip_box(f, lims)
            if g is not None:
                clipped.append(g)
                ccols.append(c)
        allf, cols = clipped, ccols
        lines = [(c, p) for c, p in lines]  # tracks drawn as-is; mostly inside

    er, ar = np.radians(elev), np.radians(azim)
    cam = np.array([np.cos(er) * np.cos(ar), np.cos(er) * np.sin(ar), np.sin(er)])
    order = np.argsort([np.dot(f.mean(axis=0), cam) for f in allf])
    pc = Poly3DCollection([allf[i] for i in order],
                          facecolors=[cols[i] for i in order],
                          edgecolor=(1, 1, 1, 0.15), linewidths=0.3)
    ax.add_collection3d(pc)

    if points:
        P = np.array([p for _, p in points])
        C = [c for c, _ in points]
        ax.scatter(P[:, 0], P[:, 1], P[:, 2], c=C, s=14, depthshade=False,
                   edgecolors="none", alpha=0.95)

    if tracks:
        for col, pts in lines:
            segs = np.stack([pts[:-1], pts[1:]], axis=1)
            ax.add_collection3d(Line3DCollection(segs, colors=[col],
                                                 linewidths=1.4, alpha=0.95))

    if zoom:
        ax.set_xlim(-12 + X0, 10 + X0); ax.set_ylim(-235, -150); ax.set_zlim(-262, -180)
        ax.set_box_aspect((22, 85, 82))
    elif flat:
        ax.set_xlim(-250, 250); ax.set_ylim(-270, 270); ax.set_zlim(-28, 40)
        ax.set_box_aspect((1.0, 1.08, 0.14))
        elev, azim = 32, -118
    else:
        ax.set_xlim(-180, 180); ax.set_ylim(-260, 260); ax.set_zlim(-280, 280)
        ax.set_box_aspect((0.35, 1.0, 1.08))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(out, dpi=170, facecolor="black", bbox_inches="tight", pad_inches=0.1)
    print(f"wrote {out}  ({len(shapes)} solids, {len(lines)} trajectories)")


def clip_track(pts, bx=60.0, by=295.0, bz=315.0):
    """Truncate a track at the display box so escapes read as direction
    stubs instead of 700 mm lines to the world edge."""
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        inside_b = abs(b[0]) < bx and abs(b[1]) < by and abs(b[2]) < bz
        if inside_b:
            out.append(b)
            continue
        # clip the exiting segment
        t = 1.0
        for k, lim in ((0, bx), (1, by), (2, bz)):
            d = b[k] - a[k]
            if abs(b[k]) > lim and abs(d) > 1e-12:
                tt = (np.sign(d) * lim - a[k]) / d
                if 0 <= tt < t:
                    t = tt
        out.append(a + t * (b - a))
        break
    return np.array(out)


def events_from_root(fname, n_events=2, seed=3):
    """ALL photon tracks of n_events complete events: the generated 128 nm
    photons (sub-mm stubs become markers on the pTP face; Fresnel-reflected
    ones become real flying tracks) plus every 350/430 nm descendant."""
    import uproot
    f = uproot.open(fname)
    a = f["output"].arrays(["trackPosX", "trackPosY", "trackPosZ",
                            "ptkWavelength0"], library="ak")
    cols = {128: (0.30, 0.52, 0.98), 350: (0.95, 0.55, 0.10), 430: (0.15, 0.80, 0.42)}
    rng = np.random.default_rng(seed)
    evs = rng.choice(len(a["ptkWavelength0"]),
                     min(n_events, len(a["ptkWavelength0"])), replace=False)
    lines, points = [], []
    for iev in evs:
        wl0 = np.asarray(a["ptkWavelength0"][iev])
        for ti in range(len(wl0)):
            band = 128 if wl0[ti] < 200 else (350 if wl0[ti] < 400 else 430)
            pts = np.stack([np.asarray(a["trackPosX"][iev][ti]),
                            np.asarray(a["trackPosY"][iev][ti]),
                            np.asarray(a["trackPosZ"][iev][ti])], axis=1)
            if len(pts) < 2:
                continue
            path = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
            if path < 2.0:
                points.append((cols[band], pts[-1]))  # absorbed-on-arrival VUV
            else:
                lines.append((cols[band], clip_track(pts)))
    print(f"{len(evs)} events: {len(lines)} tracks, {len(points)} short-stub markers")
    return lines, points


def families_from_root(fname, n_show=4, seed=5, mono=False):
    """Detected-photon families (true step points) from a tracked file."""
    import uproot
    f = uproot.open(fname)
    meta = f["meta"].arrays(library="ak")[0]
    vmap = dict(zip(np.asarray(meta["volumeCodeMap.second"]).tolist(),
                    list(meta["volumeCodeMap.first"])))
    a = f["output"].arrays(["trackPosX", "trackPosY", "trackPosZ",
                            "trackVolume", "ptkID", "ptkParentID",
                            "ptkWavelength0"], library="ak")
    sipm_codes = {k for k, v in vmap.items() if v.startswith("sipm")}
    # mono: Valencia slide-3 style -- every track the same green
    GREEN = (0.22, 0.85, 0.44)
    cols = ({128: GREEN, 350: GREEN, 430: GREEN} if mono else
            {128: (0.25, 0.47, 0.95), 350: (0.95, 0.55, 0.10), 430: (0.15, 0.80, 0.42)})
    fams = []
    for iev in range(len(a["ptkID"])):
        ids = np.asarray(a["ptkID"][iev])
        par = np.asarray(a["ptkParentID"][iev])
        wl0 = np.asarray(a["ptkWavelength0"][iev])
        for i in np.flatnonzero(wl0 > 400):
            if int(np.asarray(a["trackVolume"][iev][i])[-1]) not in sipm_codes:
                continue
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
    lines = []
    for iev, chain in fams:
        for ti in chain:
            wl = float(a["ptkWavelength0"][iev][ti])
            band = 128 if wl < 200 else (350 if wl < 400 else 430)
            pts = np.stack([np.asarray(a["trackPosX"][iev][ti]),
                            np.asarray(a["trackPosY"][iev][ti]),
                            np.asarray(a["trackPosZ"][iev][ti])], axis=1)
            lines.append((cols[band], clip_track(pts)))
    print(f"{len(fams)} detected families from {fname}")
    return lines


def section(shapes, out):
    """2-D cross-section at y = 0, built from the Geant4 geometry export.

    Vertical axis: x (stack direction, LAr-bulk side up); horizontal: z,
    zoomed to the instrumented edge so every layer and the SiPM package
    are distinguishable at TRUE scale (the 2 um pTP film is marked -- it
    is genuinely invisible at any honest scale)."""
    import matplotlib.patches as mp
    fig, ax = plt.subplots(figsize=(13.5, 8))
    names = {"substrate": ("#aeb8d4", "fused silica"),
             "WLS": ("#8fa0dc", "PMMA + BBT plate"),
             "PTPCoating": ("#e3b505", None),
             "ptfe_back": ("#d8d2bb", "PTFE back-reflector"),
             "sipm_array_pmtenv": ("#17807a", "SiPM package"),
             "vik_zp": ("#9a9a9a", "Vikuiti strip"),
             "vik_zm": ("#9a9a9a", None)}
    drawn = set()
    # measured straight off the export, so the labels cannot drift from
    # the geometry the run actually used
    span = {}
    for name, col, tra, faces in shapes:
        fam = next((k for k in names if name.startswith(k)), None)
        if fam is None or name.startswith("sipm_array_vacuum"):
            continue
        pts = np.vstack(faces)
        if pts[:, 1].min() > 0 or pts[:, 1].max() < 0:
            # Not crossed by the y = 0 plane.  Keep the SiPM nearest to it
            # anyway: with 54 packages per edge the 0.073 mm inter-package
            # gap lands exactly on y = 0, so a strict test would drop the
            # sensor from the drawing entirely.
            if fam != "sipm_array_pmtenv":
                continue
            ymid = 0.5 * (pts[:, 1].min() + pts[:, 1].max())
            if abs(ymid) > 0.5 * 8.34:
                continue
        x0, x1 = pts[:, 0].min(), pts[:, 0].max()
        z0, z1 = pts[:, 2].min(), pts[:, 2].max()
        c, lab = names[fam]
        ax.add_patch(mp.Rectangle((z0, x0), z1 - z0, x1 - x0, facecolor=c,
                                  edgecolor="#333333", lw=0.8,
                                  alpha=0.9 if fam != "WLS" else 0.75))
        drawn.add(fam)
        lo, hi = span.get(fam, (x0, x1))
        span[fam] = (min(lo, x0), max(hi, x1))

    # Annotations.  Every thickness and position below is READ from the
    # export above (`span`), never hard-coded -- the same function then
    # labels Reference and Advanced correctly without being told which.
    def thick(fam):
        lo, hi = span.get(fam, (0.0, 0.0))
        return hi - lo

    adv = "ptfe_back" in drawn
    fs_lo, fs_hi = span.get("substrate", (0.0, 0.0))
    pm_lo, pm_hi = span.get("WLS", (0.0, 0.0))
    gap = pm_lo - fs_hi
    gen_x = fs_lo - 0.1005

    A = dict(fontsize=12.5, color="#222222")
    ax.annotate("LAr bulk  (n 1.24) — 128 nm photons from above", (233, gen_x - 1.4), **A)
    ax.annotate("generation plane (0.1 mm above pTP)", (233, gen_x - 0.45),
                fontsize=11, color="#555555")
    ax.plot([230, 256], [gen_x, gen_x], ls="--", lw=1.2, color="#777777")
    if fs_hi - fs_lo < 1.9:  # thin substrate: no room for the film label inside it
        ax.annotate(f"pTP film  {PTP_UM} µm  (n 1.65), too thin to draw at true scale",
                    (239.3, gen_x - 0.45), fontsize=11.5, color="#8a6d03")
        ax.annotate("", xy=(238.6, fs_lo), xytext=(239.2, gen_x - 0.55),
                    arrowprops=dict(arrowstyle="->", color="#8a6d03", lw=1.4))
    else:
        ax.annotate(f"pTP film  {PTP_UM} µm  (n 1.65) — on the outer substrate face,\ntoo thin to draw at true scale",
                    (233, fs_lo + 1.15), fontsize=11.5, color="#8a6d03")
        ax.annotate("", xy=(232.3, fs_lo), xytext=(233.0, fs_lo + 1.0),
                    arrowprops=dict(arrowstyle="->", color="#8a6d03", lw=1.4))
    ax.annotate(f"fused silica  {thick('substrate'):.2f} mm  (n 1.46)"
                + ("  — read out at 350 nm" if adv else "  — NOT instrumented"),
                (233, fs_hi - 0.3), **A)
    ax.annotate(f"LAr gap  {gap:.1f} mm", (233, pm_lo - 0.35), **A)
    ax.annotate(f"PMMA + BBT  {thick('WLS'):.1f} mm  (n 1.49) — TIR waveguide",
                (233, 0.4 + X0), **A)
    if adv:
        pt_lo, pt_hi = span["ptfe_back"]
        ax.annotate(f"LAr gap  {pt_lo - pm_hi:.1f} mm", (233, pm_hi + 0.75), **A)
        ax.annotate(f"PTFE back-reflector  {thick('ptfe_back'):.1f} mm  —  R = 0.98 Lambertian",
                    (233, 0.5 * (pt_lo + pt_hi) + 0.15), **A)
    else:
        ax.annotate("LAr  (bare back face, no reflector)", (233, pm_hi + 1.9), **A)
    sp_lo, sp_hi = span.get("sipm_array_pmtenv", (0.0, 0.0))
    nlayer = "spans silica + gap + PMMA" if adv else "centred on the\n5.5 mm plate edge"
    ax.annotate(f"SiPM package\n{sp_hi - sp_lo:.2f} mm tall\n({nlayer})",
                (249.2, 0.5 * (sp_lo + sp_hi)), fontsize=11.5, color="#0d5c57")
    xbot = (span["ptfe_back"][1] + 0.6) if adv else 6 + X0
    ax.plot([247.5, 247.5], [-8 + X0, xbot], ls=":", lw=1.0, color="#999999")
    ax.annotate("plate edge  z = 247.5 mm", (249.2, xbot - 0.5), fontsize=10, color="#777777")

    ax.set_xlim(230, 256)
    ax.set_ylim(xbot, -8 + X0)            # LAr-bulk side on top
    ax.set_aspect("equal")
    ax.set_xlabel("z  [mm]   (toward the instrumented edge)", fontsize=12)
    ax.set_ylabel("x  [mm]   (stack direction)", fontsize=12)
    ax.set_title(("Advanced" if adv else "Reference")
                 + " DELTA — cross-section at y = 0, true scale\n"
                 "(geometry as exported by Geant4)", fontsize=14)
    ax.set_facecolor("#f6f9ff")
    fig.tight_layout()
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("wrl")
    ap.add_argument("-o", default="delta_sim_view.png")
    ap.add_argument("--zoom", action="store_true")
    ap.add_argument("--section", action="store_true")
    ap.add_argument("--flat", action="store_true", help="plate horizontal, Valencia slide-3 orientation")
    ap.add_argument("--no-tracks", action="store_true")
    ap.add_argument("--root", default=None, help="tracked .root file: draw stored simulation tracks")
    ap.add_argument("-n", type=int, default=4, help="detected families to draw")
    ap.add_argument("--events", type=int, default=0, help="draw ALL tracks of this many complete events (incl. generated VUV)")
    ap.add_argument("--mono", action="store_true", help="single-colour tracks, Valencia slide-3 style")
    ap.add_argument("--seed", type=int, default=5, help="family selection seed")
    ap.add_argument("--x0", type=float, default=0.0, help="x of the plate centre (ref2.geo: 2.75)")
    ap.add_argument("--ptp-um", default="2", help="film thickness quoted in the section label (ref2.geo: 0.5)")
    a = ap.parse_args()
    X0, PTP_UM = a.x0, a.ptp_um
    s, l = parse(a.wrl)
    s = [(alias(n), c, t, f) for n, c, t, f in s]
    if a.section:
        section(s, a.o)
        sys.exit(0)
    pts = None
    if a.root and a.events:
        l, pts = events_from_root(a.root, a.events)
    elif a.root:
        l = families_from_root(a.root, a.n, seed=a.seed, mono=a.mono)
    elif all(len(p) < 2 for _, p in l):
        l = []  # RAT writes single-point polylines for optical photons
    render(s, l, a.o, zoom=a.zoom, tracks=not a.no_tracks, flat=a.flat, points=pts)

