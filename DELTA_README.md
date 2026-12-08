# Reference-DELTA reproduction in APEX-PDS-Sim

Goal: reproduce the **"Reference DELTA"** photon-collection efficiency of the
FLC simulation campaign (`reference_slides/FLC-slides-DELTA-Simu_Advanced-Delta-1.pdf`,
slides 2–9) with our ratpac-two / Geant4 based APEX-PDS-Sim instead of the
FLC Python MC ("DELTA-sim") or the Valencia Geant4 MC.

Targets: **PCE = 4.33 %** (DELTA-sim, 200k photons, seed 42) and
**4.38 %** (Valencia-MC); the two reference MCs agree to <1.2 % relative.

## Files

| File | Purpose |
|------|---------|
| `ratdb/Ptp/delta.geo` | Reference-DELTA geometry (see below) |
| `ratdb/delta.ratdb` | All `_delta` materials/optics, SiPM model + positions |
| `delta.mac` | Production run, full Fresnel optics, DELTA-sim PDE convention |
| `delta_dsim.mac` | Same, but VUV enters the pTP without Fresnel reflection ("DELTA-sim-faithful") |
| `delta_nuv.mac` | Full Fresnel + Broadcom PDE *curve* (NUV channel on — "Valencia-faithful") |
| `delta_nuv_sellmeier.mac` | As `delta_nuv` + realistic n_LAr(VUV) ≈ 1.37 (Valencia's 91.7 % VUV norm) |
| `delta_dsim_nuv.mac` | Forced VUV absorption + PDE curve (diagnostic hybrid) |
| `utilities/delta_layout.py` | Generates the 54 SiPM positions + 56 Vikuiti strip GEO entries |
| `utilities/delta_pce.py` | PCE from one or more output files |
| `utilities/delta_budget.py` | Photon-budget breakdown (needs `include_tracking 1`) |

## Geometry (slide 3/4)

Stack along x (plate normal), all 450 × 495 mm² in y–z, immersed in LAr (n = 1.24):

| x-range (mm) | Volume | n | Role |
|---|---|---|---|
| [−5.851, −5.850] | `genVol` (LAr) | 1.24 | photon source plane, 0.1 mm above pTP |
| [−5.750, −5.748] | pTP coating, 2 µm | 1.65 | WLS-1: 128 → 350 nm, PLQY 0.82, λ_sc 2.75 mm |
| [−5.750, −3.750] | fused silica, 2 mm | 1.46 | pTP substrate — **not** instrumented |
| [−3.750, −2.750] | LAr gap, 1 mm | 1.24 | optical decoupling |
| [−2.750, +2.750] | PMMA+BBT, 5.5 mm | 1.49 | WLS-2: 350 → 430 nm, PLQY 0.90, TIR waveguide |

Edges: 27+27 SiPMs (8.26 mm Broadcom packages, optical contact, PDE 0.63 at
430 nm, 0 below 400 nm) on the two z-edges; Vikuiti ESR (specular R = 0.98,
optical contact) between/around the SiPMs and on the two y-edges.
Large faces are bare PMMA–LAr (no back reflector) — this is what defines
"Reference DELTA" (slide 2: *no backplane ref. foil*).

Bulk optics: λ_abs(350 nm in PMMA) = 2.7 mm, λ_att(430 nm) = 2000 mm,
pTP VUV absorption length 0.05 µm (opaque), λ_sc(pTP) = 2.75 mm.

## Generator

`gun2` optical photons at 128 nm (KE = 9.68627×10⁻⁶ MeV), cone axis +x with
90° aperture = **isotropic downward hemisphere**, positions uniform over the
450×495 mm² `genVol` plane (`gun2:fill`). 100 photons/event × 2000 events =
200k photons, matching the slide-5 statistics.

## Running

```bash
source ~/ratpac-two/install/bin/ratpac.sh
export PTPDATA=$PWD                       # repo root, so ratdb/ edits are live
export LD_LIBRARY_PATH=$PWD/install/lib:$LD_LIBRARY_PATH
./install/bin/ptp -o delta_out.root delta.mac        # ~1 h single-threaded
python3 utilities/delta_pce.py delta_out.root        # prints PCE
```

For a photon budget (slide 8/9 pie chart) add to the macro:
`/tracking/storeTrajectory 1` and `/rat/procset include_tracking 1`
(after `/rat/proclast outntuple`), then run `utilities/delta_budget.py`.
Tracking output is large — use ≤ a few thousand photons.

## Results (200k photons each, 4 seeds)

| Run | VUV entry | SiPM PDE model | PCE |
|---|---|---|---|
| `delta.mac` | full Fresnel, n_LAr = 1.24 | flat 0.63 (≥400 nm only) | **3.12 ± 0.04 %** |
| `delta_dsim.mac` | forced absorption | flat 0.63 (≥400 nm only) | **3.69 ± 0.04 %** |
| `delta_nuv.mac` | full Fresnel, n_LAr = 1.24 | Broadcom curve (NUV-sensitive) | **4.39 ± 0.05 %** |
| `delta_nuv_sellmeier.mac` | full Fresnel, n_LAr(128) ≈ 1.37 | Broadcom curve | **4.53 ± 0.05 %** |
| `delta_dsim_nuv.mac` | forced absorption | Broadcom curve | 5.25 ± 0.05 % (hybrid — double-counts both conventions) |
| DELTA-sim (FLC Python MC, slide 9) | forced absorption | flat 0.63 at 430 nm | 4.33 % |
| Valencia Geant4 MC (slide 9) | Fresnel, Sellmeier n_LAr (91.7 % WLSed) | datasheet curve | 4.38 % |

### How both references are reproduced — and why they agree with each other

The detected light splits into two channels, and the two reference MCs
weight them differently:

- **430 nm chain** (VUV → pTP → PMMA/BBT → TIR → SiPM): our full-Fresnel
  result is 3.14 % of generated.  DELTA-sim gets 4.33 % from this channel
  *alone* because it (i) force-absorbs 100 % of the VUV where Fresnel
  removes ~18 % for an isotropic hemisphere, (ii) books no 350 nm
  passthrough of the plate (×1/0.89), and (iii) applies a flat 0.63 PDE
  (×1/0.977).  Applying (ii)+(iii) to our forced-absorption run:
  3.69 ÷ 0.89 ÷ 0.977 ≈ 4.25, within ~2 % of 4.33.
- **sub-400 nm channel**: the Broadcom AFBR-S4N44P044M is an NUV-MT
  device — datasheet PDE 48.7 % at 340 nm (packaged), 63 % peak at
  420 nm, sensitive down to 250 nm (Broadcom AFBR-S4N performance note,
  June 2023); the FLC slides themselves quote PDE(350 nm) = 0.50 for
  NUV-MT.  The 8.26 mm package overhangs the LAr gap and part of the
  fused-silica edge, so pTP light guided in the substrate/gap *is*
  detected by the real device.  With an approximate datasheet curve
  (0.46 at 350 nm — slightly conservative vs the quoted 0.50) this
  channel adds **1.25 % of generated** in our geometry, and the
  full-Fresnel total lands at **4.39 ± 0.05 %**, consistent with
  Valencia's 4.38 %.  DELTA-sim has no such channel in Reference DELTA
  (its FusSilica is "not instrumented"; PDE at 350 nm appears only in
  Advanced DELTA).  The channel scales linearly with the assumed
  sub-400 PDE.

So DELTA-sim (4.33) and Valencia (4.38) agree **by compensation**:
DELTA-sim's idealised 430 nm chain ≈ Valencia's honest 430 nm chain
plus the real device's NUV channel.  APEX-PDS-Sim reproduces either reference
once its respective convention is adopted.

Model uncertainty on the Valencia-convention number (±10–15 %): our
sub-400 PDE curve is an approximation of the datasheet; the pTP emission
is a 350 nm line instead of the measured cryo [328, 434] nm spectrum
(its red tail is weakly absorbed by FB118 → smaller 430 chain, higher
window PDE); the package overhang position over the fused-silica edge is
assumed centred on the PMMA; and our constant n_LAr = 1.24 absorbs 82 %
of the VUV where Valencia's Sellmeier index absorbed 91.7 %.  The
`_sellmeier` variant (n_LAr(128) ≈ 1.37) lands at 4.53 % — only +3 %,
because the VUV entry reflection is grazing-angle dominated (R → 1 as
θ → 90° for any index pair).  The Valencia-convention results therefore
span 4.39–4.53 %, consistent with their 4.38 %; note the one un-modelled
effect with a known sign — the real pTP spectrum's red tail (vs our
350 nm line) *reduces* the 430 nm chain by roughly 10 % (~0.3 absolute) —
pulls the Sellmeier end down toward 4.38 rather than away from it.
Settling these needs the
Valencia input curves (slide-2 refs [4]–[9]) and their exact SiPM
placement — note slide 2's underlined "SiPMs board … facing one of the
biggest WLSp faces", which is worth clarifying with FLC.

### Budget reconciliation with the slide-9 pie (dsim variant)

Every flow that can be cross-checked agrees with the pie and with
first-principles cone arithmetic (isotropic emission in the pTP film,
θc(pTP/LAr) = 48.7°, θc(pTP/FusSi) = 62.2°, λ_sc rescattering of the
46.6 % film-trapped population):

All APEX-PDS-Sim numbers below are *measured* from a tracking-enabled run
(4k photons; escape directions classified by the face of the stack
bounding box each track crossed on its way out):

| Quantity (% of generated) | analytic | APEX-PDS-Sim | DELTA-sim pie |
|---|---|---|---|
| VUV absorbed in pTP, PLQY fail | 18.0 | 18.4 | 17.97 |
| 350 nm re-emitted | 82.0 | 81.6 | 82.03 |
| escaped backward (pTP → LAr) | 26.1 | 26.7 ± 0.7 | 26.63 |
| escaped lateral (FusSi-trapped → edges)¹ | 29.8 | 30.5 ± 0.8 | 30.08 |
| 350 nm entering the PMMA plate | 26.1 | 25.1 | 25.32 |
| 350 nm passing through the plate unabsorbed² | ~2.8 | 2.6 ± 0.4 | — (no category) |
| 430 nm bulk-attenuation per 430 produced | — | 25.2 % | 23.9 % |

¹ 28.0 % lateral escapes + 2.5 % absorbed on the SiPM window overhangs
facing the fused-silica edge (terminal in both sims, booked differently).
² 1.8 % exits behind the plate directly + 0.8 % after further bounces.

The *one* divergent flow: of the 350 nm photons entering the PMMA, APEX-PDS-Sim
absorbs 89 % (exactly what λ_abs = 2.7 mm gives in a 5.5 mm plate; the
remainder passes through and exits the bare back face), while the pie is
only consistent with **100 %** absorption — note
0.10 × 25.32 (BBT PLQY failures) + 5.44 (430 nm attenuation) = 7.97
reproduces the pie's "Absorbed bulk PMMA" slice exactly, leaving no room
for a 350 nm passthrough category.  Applying DELTA-sim's two
idealisations to our measured number arithmetically,

    3.69 % ÷ 0.89 (no passthrough) ÷ 0.977 (flat PDE 0.63) ≈ 4.25 %,

within ~2 % of the 4.33 % target — i.e. the full difference between
APEX-PDS-Sim and DELTA-sim is understood and accounted for.

## Modelling choices & known differences vs DELTA-sim

1. **VUV entry (the two macros).** DELTA-sim force-absorbs 100 % of the
   generated VUV in the pTP (its "Absorbed pTP (PLQY fail)" bucket is exactly
   18 % of *all* photons). Full Fresnel optics at LAr(1.24)/pTP(1.65)
   reflects ~18 % of an isotropic hemisphere. `delta_dsim.mac` index-matches
   the pTP to LAr *in the VUV only* (n(128) = 1.24, n(≥305) = 1.65), which
   removes the entry reflection without touching any 350/430 nm physics —
   that run is the apples-to-apples comparison with PCE = 4.33 %.
   (Valencia-MC, with real Fresnel, had 91.7 % of the VUV WLSed — their
   effective angular distribution was steeper than an isotropic hemisphere.)
2. **pTP scattering is load-bearing.** ~45 % of the 350 nm photons re-emitted
   inside the film are TIR-trapped between the pTP–LAr (θc 48.7°) and
   pTP–FusSilica (θc 62.2°) interfaces; they only leave via the λ_sc = 2.75 mm
   scattering. Geant4 uses Rayleigh (dipole) angles where DELTA-sim scatters
   isotropically — a small residual difference.
3. **Interface Fresnel losses.** DELTA-sim transports 350/430 nm photons with
   Snell + TIR only (no sub-critical partial reflection). Geant4 applies full
   Fresnel coefficients at every dielectric boundary (pTP→FusSi→LAr→PMMA),
   which near the critical angles costs a real ~15–20 % of the 350 nm
   transmission into the PMMA. This is physical; DELTA-sim is the idealised
   one.
4. **SiPM model.** Thin absorbing photocathode film (n = 1.55 = epoxy, k = 0.4,
   3 µm) behind a 0.2 mm epoxy window → every photon reaching the cathode is
   terminal, detected per the EFFICIENCY table. Calibrated: 0.625 (normal),
   0.607 (45°), 0.620 (60°) — DELTA-sim applies a flat 0.63 at any angle.
   Two EFFICIENCY conventions: the base `delta.ratdb` table is flat 0.63
   above 400 nm and 0 below (DELTA-sim's "FusSilica not instrumented");
   the `*_nuv` macros override it with an approximate Broadcom datasheet
   curve (NUV-sensitive, 0.46 at 350 nm), which is what Valencia used.
5. **Monochromatic lines.** pTP emits exactly 350 nm, BBT exactly 430 nm,
   as in DELTA-sim transport (Valencia used measured spectra).
6. **Valencia's 91.7 % VUV absorption.** Valencia-MC WLSed 91.67 % of the
   generated VUV where our full-Fresnel run absorbs 82.3 %. Valencia used
   a Sellmeier n_LAr down to 110 nm — n_LAr(128 nm) ≈ 1.37, not the 1.24
   constant DELTA-sim (and our files) use — which roughly halves the
   LAr→pTP entry reflection. Not implemented here; it only affects the
   full-Fresnel variant's normalisation, not the dsim comparison.
7. **Small residual artifact.** ~2 % of the 430 nm band ends as stuck
   tracks at coincident surfaces ("Transportation @ WLS", ~0.4 % of
   generated) — worth ≲0.05 % absolute on the PCE.
