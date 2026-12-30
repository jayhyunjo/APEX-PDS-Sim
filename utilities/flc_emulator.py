#!/usr/bin/env python3
"""Stand-alone emulation of FLC's DELTA-sim transport, written from the
algorithm on their slides (pp. 4-6, 11-14), NOT from their code, which we do
not have.  Purpose: find out which reading of that algorithm gives their
published numbers.  This is not our detector simulation (that is the Geant4
one); nothing here is a physics claim.

What the slides fix (p.6): 128 nm photon reaches the pTP; PLQY 0.82; 350 nm
emitted isotropically; Snell's law and TIR at every interface, no partial
(Fresnel) reflection; BBT absorption 2.7 mm, PLQY 0.90; 430 nm isotropic,
TIR-guided, attenuation 2000 mm; SiPM PDE 0.63 (0.50 at 350 nm); Vikuiti 0.98
specular; PTFE 0.98.

What the slides leave open, exposed here as options:
  --lsc   pTP scattering length in mm (parameter table: 2.75; backup slide's
          17 % per 0.5 um pass: 0.00275).  Scattering is isotropic (p.5).
  --lsc-read  the same for the steps where the silica is read out, if different
  --no-ptfe350  PTFE acts on 430 nm only (default: it also returns unabsorbed 350 nm)
  --ptfe  how a photon comes back from the PTFE:
            snell  : Lambertian in the LAr gap, refracted into the plate
                     (cannot be trapped: asin(1.24/1.49) is the critical angle)
            iso    : new direction isotropic inside the plate, no refraction
            lambert: cosine-law direction inside the plate, no refraction
Usage: flc_emulator.py [--n 200000] [--lsc 2.75] [--ptfe iso] [--seed 42]
"""
import argparse
import numpy as np

N_LAR, N_PTP, N_FS, N_PMMA = 1.24, 1.65, 1.46, 1.49
T_PTP, T_PMMA = 0.5e-3, 5.5
HY, HZ = 225.0, 247.5              # SiPMs on the two z-edges (450 mm long)
W_SIPM = 8.26
L_ABS, L_ATT = 2.7, 2000.0
PLQY_PTP, PLQY_BBT = 0.82, 0.90
PDE430, PDE350, R_VIK, R_PTFE = 0.63, 0.50, 0.98, 0.98
STEPS = {0: dict(nsipm=27, t_fs=2.0, fs_read=False, ptfe=False, flc=4.33),
         1: dict(nsipm=54, t_fs=2.0, fs_read=False, ptfe=False, flc=5.88),
         2: dict(nsipm=54, t_fs=1.75, fs_read=True, ptfe=False, flc=8.72),
         3: dict(nsipm=54, t_fs=1.75, fs_read=True, ptfe=True, flc=11.04),
         4: dict(nsipm=54, t_fs=2.0, fs_read=False, ptfe=True, flc=7.58)}     # FLC's footnote: 54+54 + PTFE, no silica read-out


def on_sipm(y, nsipm):
    pitch = 2 * HY / nsipm
    return np.abs(np.mod(y + HY, pitch) - pitch / 2) < W_SIPM / 2


def wall(y, z, cy, cz):
    """lateral distance to the nearest edge along (cy, cz); True where it is a y-edge"""
    with np.errstate(divide="ignore", invalid="ignore"):
        dy = np.where(cy != 0, (np.sign(cy) * HY - y) / cy, np.inf)
        dz = np.where(cz != 0, (np.sign(cz) * HZ - z) / cz, np.inf)
    return np.minimum(dy, dz), dy < dz


def ptfe_cos(k, model, rng):
    """cos of the angle to the plate normal, inside the plate, after a PTFE reflection"""
    if model == "iso":
        return rng.random(k)
    if model == "lambert":
        return np.sqrt(rng.random(k))
    sg = np.sqrt(rng.random(k))                                   # Lambertian in the gap (sin of a cosine-law angle)
    return np.sqrt(1 - (N_LAR / N_PMMA * sg) ** 2)                # then Snell into the plate


def run(step, n, lsc, ptfe_model, rng, ptfe350=True, n_entry=N_PMMA, rayleigh=False):
    cfg = STEPS[step]
    b = dict.fromkeys(["abs_ptp", "back", "other", "sipm350", "det350", "det430", "missed", "esc430",
                       "abs_pmma", "abs_vik", "abs_ptfe"], 0)
    emit = rng.random(n) < PLQY_PTP
    b["abs_ptp"] = n - emit.sum()
    m = int(emit.sum())
    # ---------------- 350 nm: pTP film + fused silica ----------------
    y, z = rng.uniform(-HY, HY, m), rng.uniform(-HZ, HZ, m)
    c, phi, u = rng.uniform(-1, 1, m), rng.uniform(0, 2 * np.pi, m), np.zeros(m)   # c > 0: towards the plate
    n_ptfe350 = 0
    fate = np.zeros(m, int)                    # 0 alive, 1 back, 2 plate, 3 other, 4 SiPM
    for _ in range(100000):
        a = np.flatnonzero(fate == 0)
        if not len(a):
            break
        ca, s = c[a], N_PTP * np.sqrt(1 - c[a] ** 2)
        sf = np.sqrt(1 - ca ** 2)
        cy, cz = np.cos(phi[a]), np.sin(phi[a])
        d_sc = rng.exponential(lsc, len(a))                     # film path to the next scatter
        scat = np.zeros(len(a), bool)
        # (A) inside the LAr cone: leaves the film on this pass unless it scatters first
        cone = s < N_LAR
        path = np.where(ca > 0, 1 - u[a], u[a]) * T_PTP / np.maximum(np.abs(ca), 1e-12)
        scat |= cone & (d_sc < path)
        out = cone & ~scat
        i = a[out & (ca < 0)]
        fate[i] = 1
        i = a[out & (ca > 0)]
        cp = np.sqrt(1 - (N_PTP * np.sqrt(1 - c[i] ** 2) / n_entry) ** 2)  # n_entry = n_LAr: no refraction into the plate
        ab = rng.random(len(i)) < 1 - np.exp(-T_PMMA / (L_ABS * cp))
        fate[i[ab]], fate[i[~ab]] = 2, 3                        # not absorbed by BBT: "other (350nm PMMA)"
        if cfg["ptfe"] and ptfe350:                             # the PTFE sends it back for another pass
            j = i[~ab]
            cn = ptfe_cos(len(j), ptfe_model, rng)
            cc = np.sqrt(1 - (N_LAR / N_PMMA) ** 2)
            ok = rng.random(len(j)) < R_PTFE
            ab2 = ok & ((cn < cc) | (rng.random(len(j)) < 1 - np.exp(-T_PMMA / (L_ABS * cn))))
            fate[j[ab2]] = 2
            n_ptfe350 += (~ok).sum()
        # (B) guided in film + silica; (C) trapped in the film
        gd, tr = (s >= N_LAR) & (s < N_FS), s >= N_FS
        ss = np.where(gd, s / N_FS, 0.0)
        per_trip = 2 * T_PTP * sf / np.maximum(np.abs(ca), 1e-12) + 2 * cfg["t_fs"] * ss / np.sqrt(1 - ss ** 2)
        trips = np.floor(d_sc / (2 * T_PTP / np.maximum(np.abs(ca), 1e-12)))
        l_sc = np.where(gd, trips * per_trip, d_sc * sf)
        l_edge, is_y = wall(y[a], z[a], cy, cz)
        lat = gd | tr
        go = np.where(lat, np.minimum(l_sc, l_edge), 0.0)
        y[a] += go * cy
        z[a] += go * cz
        scat |= lat & (l_sc < l_edge)
        edge = lat & ~scat
        # film-trapped light at the film edge, or guided light at a bare edge: lost
        refl = np.zeros(len(a), bool)
        sip = np.zeros(len(a), bool)
        if cfg["fs_read"]:
            refl = edge & gd & is_y & (rng.random(len(a)) < R_VIK)          # Vikuiti on the two other silica edges
            sip = edge & gd & ~is_y & on_sipm(y[a], cfg["nsipm"])
        fate[a[sip]] = 4
        fate[a[edge & ~refl & ~sip]] = 3
        phi[a[refl]] = np.pi - phi[a[refl]]                                  # mirror cy
        k = a[scat]
        if rayleigh:                                            # 1 + cos^2 about the old direction (Geant4's OpRayleigh)
            mu = np.empty(len(k))
            todo = np.arange(len(k))
            while len(todo):
                t = rng.uniform(-1, 1, len(todo))
                acc = rng.random(len(todo)) < (1 + t * t) / 2
                mu[todo[acc]] = t[acc]
                todo = todo[~acc]
            psi, sm = rng.uniform(0, 2 * np.pi, len(k)), np.sqrt(1 - mu * mu)
            c0, s0, p0 = c[k], np.sqrt(1 - c[k] ** 2), phi[k]
            # old direction d = (s0 cos p0, s0 sin p0, c0); e1, e2 complete the basis
            e1 = np.stack([c0 * np.cos(p0), c0 * np.sin(p0), -s0])
            e2 = np.stack([-np.sin(p0), np.cos(p0), np.zeros(len(k))])
            d = np.stack([s0 * np.cos(p0), s0 * np.sin(p0), c0])
            nd = mu * d + sm * (np.cos(psi) * e1 + np.sin(psi) * e2)
            c[k], phi[k], u[k] = np.clip(nd[2], -1, 1), np.arctan2(nd[1], nd[0]), rng.random(len(k))
        else:
            c[k], phi[k], u[k] = rng.uniform(-1, 1, len(k)), rng.uniform(0, 2 * np.pi, len(k)), rng.random(len(k))
    b["back"], b["other"], b["sipm350"] = (fate == 1).sum(), (fate == 3).sum() - n_ptfe350, (fate == 4).sum()
    b["abs_ptfe"] += n_ptfe350
    b["det350"] = (rng.random(b["sipm350"]) < PDE350).sum()
    b["missed"] += b["sipm350"] - b["det350"]
    # ---------------- 430 nm in the plate ----------------
    p = np.flatnonzero(fate == 2)
    b["plate"] = len(p)
    ok = rng.random(len(p)) < PLQY_BBT
    b["abs_pmma"] += (~ok).sum()
    y, z = y[p[ok]], z[p[ok]]
    k = len(y)
    c, phi = rng.uniform(-1, 1, k), rng.uniform(0, 2 * np.pi, k)
    cc = np.sqrt(1 - (N_LAR / N_PMMA) ** 2)                       # cos of the critical angle
    esc = np.abs(c) > cc
    if cfg["ptfe"]:
        bot = np.flatnonzero(esc & (c > 0))
        hit = rng.random(len(bot)) < R_PTFE
        b["abs_ptfe"] += (~hit).sum()
        bot = bot[hit]
        cn = ptfe_cos(len(bot), ptfe_model, rng)
        c[bot], phi[bot] = -cn, rng.uniform(0, 2 * np.pi, len(bot))
        esc[bot] = cn >= cc                                       # still below the critical angle: out through the top
    b["esc430"] = esc.sum()
    y, z, c, phi = y[~esc], z[~esc], c[~esc], phi[~esc]
    alive = np.ones(len(y), bool)
    tir = np.zeros(len(y))
    nvik = np.zeros(len(y))
    det = np.zeros(len(y), bool)
    for _ in range(100000):
        a = np.flatnonzero(alive)
        if not len(a):
            break
        st = np.sqrt(1 - c[a] ** 2)
        cy, cz = np.cos(phi[a]), np.sin(phi[a])
        d, is_y = wall(y[a], z[a], cy, cz)
        l_abs = rng.exponential(L_ATT, len(a)) * st               # lateral reach before bulk absorption
        ab = l_abs < d
        d = np.minimum(d, l_abs)
        y[a] += d * cy
        z[a] += d * cz
        tir[a] += d / st * np.abs(c[a]) / T_PMMA
        b["abs_pmma"] += ab.sum()
        alive[a[ab]] = False
        s_hit = ~ab & ~is_y & on_sipm(y[a], cfg["nsipm"])
        d_hit = s_hit & (rng.random(len(a)) < PDE430)
        det[a[d_hit]] = True
        b["det430"] += d_hit.sum()
        b["missed"] += (s_hit & ~d_hit).sum()
        alive[a[s_hit]] = False
        v = ~ab & ~s_hit
        nvik[a[v]] += 1
        dead = v & (rng.random(len(a)) >= R_VIK)
        b["abs_vik"] += dead.sum()
        alive[a[dead]] = False
        r = a[v & ~dead]
        phi[r] = np.where(is_y[v & ~dead], np.pi - phi[r], -phi[r])       # y-edge flips cy, z-edge flips cz
    r = {k_: 100.0 * v_ / n for k_, v_ in b.items()}
    r["pce"] = r["det430"] + r["det350"]
    r["tir_per_det"] = tir[det].mean() if det.any() else 0.0
    r["vik_per_ph"] = nvik.sum() / n
    r["c"] = 100.0 * (b["det430"] + b["missed"] - (b["sipm350"] - b["det350"])) / max(b["plate"], 1)
    return r


FLC_REF = dict(pce=4.33, missed=2.49, abs_ptp=17.97, back=26.63, other=30.08, esc430=10.06, abs_pmma=7.97,
               abs_vik=0.47, tir_per_det=39, vik_per_ph=0.23)
FLC_ADV = dict(pce=11.04, missed=6.73, abs_ptp=17.92, back=38.31, other=4.73, esc430=10.88, abs_pmma=9.34,
               abs_vik=0.39, abs_ptfe=0.66, tir_per_det=22, vik_per_ph=0.20)
ROWS = ["pce", "missed", "abs_ptp", "back", "other", "plate", "sipm350", "esc430", "abs_pmma", "abs_vik", "abs_ptfe",
        "c", "tir_per_det", "vik_per_ph"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200000)
    ap.add_argument("--lsc", type=float, default=2.75)
    ap.add_argument("--lsc-read", type=float, default=None,
                    help="scattering length for the steps that read out the silica (default: same as --lsc)")
    ap.add_argument("--no-entry-refraction", action="store_true",
                    help="350 nm light keeps its LAr-gap direction inside the plate (longer BBT path)")
    ap.add_argument("--rayleigh", action="store_true",
                    help="scatter with the Rayleigh 1+cos^2 law as Geant4 does (FLC: isotropic)")
    ap.add_argument("--no-ptfe350", action="store_true", help="the PTFE does not return unabsorbed 350 nm light")
    ap.add_argument("--ptfe", choices=["snell", "iso", "lambert"], default="snell")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    lr = a.lsc if a.lsc_read is None else a.lsc_read
    res = {s: run(s, a.n, lr if STEPS[s]["fs_read"] else a.lsc, a.ptfe, rng, not a.no_ptfe350,
                  N_LAR + 1e-9 if a.no_entry_refraction else N_PMMA, a.rayleigh) for s in STEPS}
    print(f"pTP scattering length {a.lsc} mm (silica read out: {lr} mm), PTFE model '{a.ptfe}', "
          f"350 nm PTFE return {'off' if a.no_ptfe350 else 'on'}, "
          f"entry refraction {'off' if a.no_entry_refraction else 'on'}, "
          f"{'Rayleigh' if a.rayleigh else 'isotropic'} scattering, {a.n} photons per step")
    print(f"{'':14s}" + "".join(f"{'step ' + str(s) if s < 4 else '54+PTFE':>9s}" for s in STEPS) + f"{'FLC Ref':>10s}{'FLC Adv':>9s}")
    for k in ROWS:
        ref = "".join(f"{d[k]:9.2f}" if k in d else f"{'':9s}" for d in (FLC_REF, FLC_ADV))
        print(f"{k:14s}" + "".join(f"{res[s][k]:9.2f}" for s in STEPS) + " " + ref)
    print(f"{'FLC PCE':14s}" + "".join(f"{STEPS[s]['flc']:9.2f}" for s in STEPS))
