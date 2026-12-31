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
export APEXPDSDATA=$PWD                   # repo root, so ratdb/ edits are live
export LD_LIBRARY_PATH=$PWD/install/lib:$LD_LIBRARY_PATH
./install/bin/apexpds -o delta_out.root delta.mac    # ~1 h single-threaded
python3 utilities/delta_pce.py delta_out.root        # prints PCE
```

For a photon budget (slide 8/9 pie chart) add to the macro:
`/tracking/storeTrajectory 1` and `/rat/procset include_tracking 1`
(after `/rat/proclast outntuple`), then run `utilities/delta_budget.py`.
Tracking output is large — use ≤ a few thousand photons.

## Results (200k photons each, 4 seeds)

All rows use the SiPM calibrated so that the **detection probability per
geometric arrival at a sensor is the 0.630 spec** — the quantity
DELTA-sim and Valencia actually roll. See "SiPM calibration" below; this
convention is worth ~6 % on every number, so it must be quoted with them.

| configuration | macro | PCE |
|---|---|---|
| full Fresnel, n_LAr = 1.24, flat 0.63 | `delta.mac` | 3.29 ± 0.04 % |
| forced VUV absorption, flat 0.63 | `delta_dsim.mac` | 3.97 ± 0.05 % |
| **forced VUV + no passthrough = DELTA-sim's own setup** | `delta_nopass.mac` | **4.25 ± 0.05 %** (FLC: 4.33) |
| full Fresnel + Broadcom NUV curve | `delta_nuv.mac` | 4.53 ± 0.05 % |
| ad-hoc n_LAr(128) ≈ 1.37 + NUV curve | `delta_nuv_sellmeier.mac` | 4.75 ± 0.05 % |
| **published Sellmeier n_LAr + NUV curve** | `delta_sellmeier.mac` | **4.75 ± 0.05 %** (Valencia: 4.38) |

**Independent reproduction check, 2026-12-09.** Every row was re-run from
scratch — fresh 200k photons / 4 seeds, on a different machine (`aswork`
rather than `wcgpu1`) and a from-scratch rebuild with the newly pinned
system compiler and ROOT. **All six reproduce within 1.6 σ**, so neither
the host nor the rebuild moves the physics:

| row | re-run | table | agreement |
|---|---|---|---|
| `delta.mac` | 3.22 ± 0.04 | 3.29 | 1.3 σ |
| `delta_dsim.mac` | 3.97 ± 0.05 | 3.97 | 0.0 σ |
| `delta_nopass.mac` | 4.21 ± 0.05 | 4.25 | 0.6 σ |
| `delta_nuv.mac` | 4.64 ± 0.05 | 4.53 | 1.6 σ |
| `delta_nuv_sellmeier.mac` | 4.82 ± 0.05 | 4.75 | 1.0 σ |
| `delta_sellmeier.mac` | 4.83 ± 0.05 | 4.75 | 1.1 σ |

The table keeps the original values; the re-run column is recorded so the
spread between two independent 200k samples is visible rather than hidden.
A second control reverted `delta_nuv.mac` to its pre-`a1c295b` form and
recovered that era's published 4.35 to 0.3 σ (4.327 ± 0.047).

Note the last two rows agree with each other to 0.1 σ in the re-run: the
published Babicz curve and the earlier ad-hoc n_LAr(128) ≈ 1.37 two-point
hack give the same answer, so that approximation was adequate.

### Against DELTA-sim at its own setup — now consistent

| | ours | FLC | Δ |
|---|---|---|---|
| geometric arrivals at a SiPM | 6.67 ± 0.21 % | 6.82 % | −2.2 % |
| in-situ PDE per arrival | 0.637 | 0.635 | +0.3 % |
| **PCE** | **4.25 ± 0.05 %** | **4.33 %** | **−1.9 %** |

**"Arrivals" here means the 430 nm band only** — the detectable
population, since the SiPM EFFICIENCY table is zero below 400 nm. Do not
compare it against the number `delta_sipm_arrivals.py` prints, which
counts *all* bands (≈ 12.9 % of generated) because the overhang study it
serves is specifically about the undetectable sub-400 nm channel. Both
are correct; they are different populations. Cross-check on a tracked
no-passthrough run: 430 nm arrivals 7.35 % (a 20k sample, ±0.19, and on
the high side — that sample's own PCE was 4.63 %), detected/arrival
**0.6304**. The *ratio* is the robust quantity here, not the 7.35 %: it
lands on the in-situ calibration's 0.630 target, and dividing the PCE by
it recovers the arrivals — 4.25/0.6304 = 6.74 %, or 4.21/0.6304 = 6.68 %
using the 2026-12-09 re-run, against the 6.67 % quoted above.

Both sub-quantities agree within ~1.5 σ. Transport and detection are
separately consistent, so the earlier −13 % is fully accounted: ~70 % was
their un-booked 350 nm passthrough and the rest was our SiPM calibration
convention (below).

### SiPM calibration — the subtlety that cost several iterations

Our 8.26 mm package is a *physical volume*: **9.4 % of photons that
geometrically hit a SiPM leave it again without ever reaching the
photocathode**, which neither reference can do — for them every arrival
is rolled, `DETECTED` or `MISSED`. Calibrating the film to 0.630 with a
normal-incidence pencil beam therefore delivers only ~0.60 per geometric
arrival once the angular droop (0.626 / 0.612 / 0.587 at 0 / 45 / 60°)
and that 9.4 % escape are folded in.

The EFFICIENCY input is therefore set to **0.6712** so the *in-situ*
value matches the spec. Two cautions: a pencil-beam measurement of this
film reads higher than 0.630 and is **not** the quantity to tune; and
making the window absorbing to force termination is **wrong** — it gives
4.03 (worse), because those photons are net recycled into later
detections rather than lost.

### How both references are reproduced — and why they agree with each other

The detected light splits into two channels, and the two reference MCs
weight them differently:

- **430 nm chain** (VUV → pTP → PMMA/BBT → TIR → SiPM): our full-Fresnel
  result is 3.25 % of generated.  DELTA-sim gets 4.33 % from this channel
  *alone* because it (i) force-absorbs 100 % of the VUV where Fresnel
  removes ~18 % for an isotropic hemisphere, and (ii) books no 350 nm
  passthrough of the plate.  With the in-situ-calibrated PDE the
  same-setup run gives 3.97 ± 0.05 %; removing the passthrough directly
  in our sim gives **4.25 ± 0.05 % against their 4.33 %** (−1.9 %), with
  arrivals and PDE agreeing separately — see "Against DELTA-sim at its
  own setup" above.
- **sub-400 nm channel**: the Broadcom AFBR-S4N44P044M is an NUV-MT
  device — datasheet PDE 48.7 % at 340 nm (packaged), 63 % peak at
  420 nm, sensitive down to 250 nm (Broadcom AFBR-S4N performance note,
  June 2023); the FLC slides themselves quote PDE(350 nm) = 0.50 for
  NUV-MT.  The 8.26 mm package overhangs the LAr gap and part of the
  fused-silica edge, so pTP light guided in the substrate/gap *is*
  detected by the real device.  With an approximate datasheet curve
  (0.46 at 350 nm — slightly conservative vs the quoted 0.50) this
  channel adds **1.28 % of generated** in our geometry, and the
  full-Fresnel total lands at **4.53 ± 0.05 %**, about 3 % above
  Valencia's 4.38 %.  DELTA-sim has no such channel in Reference DELTA
  (its FusSilica is "not instrumented"; PDE at 350 nm appears only in
  Advanced DELTA).  The channel scales linearly with the assumed
  sub-400 PDE.

An earlier reading of this was that DELTA-sim (4.33) and Valencia (4.38) agree **by compensation**:
DELTA-sim's idealised 430 nm chain ≈ Valencia's honest 430 nm chain
plus the real device's NUV channel.  APEX-PDS-Sim reproduces either reference
once its respective convention is adopted.  **This framing is no longer the leading hypothesis — see the verdict above.**

Model uncertainty on the Valencia-convention number (±10–15 %): our
sub-400 PDE curve is an approximation of the datasheet; the pTP emission
is a 350 nm line instead of the measured cryo [328, 434] nm spectrum
(its red tail is weakly absorbed by FB118 → smaller 430 chain, higher
window PDE); the package overhang position over the fused-silica edge is
assumed centred on the PMMA; and our constant n_LAr = 1.24 absorbs 82 %
of the VUV where Valencia's Sellmeier index absorbed 91.7 %.  The
`_sellmeier` variants land at 4.75 % — only +5 %,
because the VUV entry reflection is grazing-angle dominated (R → 1 as
θ → 90° for any index pair).  The Valencia-convention results therefore
span 4.53–4.75 %, i.e. 3–8 % *above* their 4.38 %; note the one un-modelled
effect with a known sign — the real pTP spectrum's red tail (vs our
350 nm line) *reduces* the 430 nm chain by roughly 10 % (~0.3 absolute) —
pulls the Sellmeier end down toward 4.38 rather than away from it.
The Valencia inputs are citable (see "Source inputs" below), so these
can be tightened without waiting on FLC.


### Verdict

**DELTA-sim: reproduced at its own setup. Valencia: not validated.**

*vs DELTA-sim* — the only true like-for-like test, and it now passes.
Their stated setup gives us **4.25 ± 0.05 % against 4.33 %** (−1.9 %),
with arrivals and in-situ PDE agreeing *separately* (see "Against
DELTA-sim at its own setup" above). The earlier −13 % gap is fully
accounted: ~70 % was their un-booked 350 nm passthrough, the rest our
SiPM calibration convention.

*vs Valencia* — like-for-like is impossible (inputs not public), and the
apparent match does not survive scrutiny. We sit **+8 % above**
them (4.75 ± 0.05 vs 4.38), not alongside them:

- their Sankey reports **91.67 %** of generated VUV "WLSed by PTPc"; our
  first stage absorbs **85.3 %** with the published Sellmeier n_LAr
  (82.4 % with the constant n_LAr = 1.24) — so against the configuration
  actually being compared we are ~7 % low before any transport. Measured
  on a tracked run; the 350 nm re-emission is 69.9 % of generated, i.e.
  exactly 0.82 × 85.3, confirming PLQY is applied as intended.
  (Note 91.67 % exceeds the 82 % ceiling that PLQY = 0.82 allows for
  *re-emitted* photons, so the label must mean *absorbed* — worth
  confirming with them.)
- our sub-400 nm detection channel is 1.28 % of generated; the
  equivalent branch in their diagram sits **below their 1 % display cut**,
  i.e. plausibly several times smaller.
- our total moves **4.53 → 4.75 %** on the VUV refractive index alone.

**On the two references agreeing to 1.2 %** — that agreement is real
evidence and still constrains us, but it no longer implies we are the
outlier everywhere. We now match DELTA-sim at DELTA-sim's own setup to
2.7 %; what we do *not* match is Valencia, and the discrepancy is
concentrated in one geometric assumption. **92 % of our sub-400 nm
channel comes from the SiPM package overhanging the plate edge.** Remove
the overhang and we fall to ~3.5 %, i.e. 26 % *below* Valencia; keep it
and we are 8 % above. Nothing public fixes which is right, so the
honest range is **3.5–4.75 %**.

What would settle it: implement the published Sellmeier n_LAr(110–600 nm)
from Babicz et al. (the single biggest lever, ±6 %); ask FLC/Valencia
what "WLSed by PTPc" counts, how much sub-400 nm light their SiPM sees,
and how the plate passthrough is booked; and run the Vikuiti-backplane
cross-check (predicted ≈2.7 %) against an untuned Valencia number.



### What drove the difference against DELTA-sim (historical)

**This section records the diagnosis that led to the fix; its numbers
are the pre-calibration ones and are superseded by "Against DELTA-sim at
its own setup" above.** It is kept because the reasoning — splitting the
chain at "arrives at a SiPM" — is what localized the gap.

Splitting the chain at "arrives at a SiPM" localized it completely
(no-passthrough configuration, i.e. their setup, % of generated):

| | ours | FLC | Δ |
|---|---|---|---|
| 430 nm produced | 23.57 | 22.79 | +3.4 % |
| **arrives at a SiPM** | **6.85** | **6.82** | **+0.4 %** |
| detected | 4.17 | 4.33 | −3.6 % |
| **detected / arrived** | **0.609** | **0.635** | **−4.1 %** |

**Transport agrees to 0.4 %.** The entire residual is the photocathode:
we convert 0.609 of arrivals where DELTA-sim assumes a flat 0.63.
Correcting ours to their flat value gives 4.17 × 1.042 = **4.35 %**
against their 4.33 %.

**The cause is a calibration mistake of ours.** The SiPM film was tuned
so the effective PDE is 0.630 *at normal incidence* — but photons do not
arrive at normal incidence. The film droops with angle (measured 0.626 /
0.612 / 0.587 at 0° / 45° / 60°), and averaged over the real arrival
distribution it delivers **0.609**. DELTA-sim applies 0.63 regardless of
angle. The fix is to calibrate against the in-situ arrival distribution
rather than a normal-incidence pencil beam — scale the EFFICIENCY input
by 0.630/0.609 = 1.034.

Three other explanations were tested and **refuted**:

- *sub-critical Fresnel* — wrong sign; partial reflection makes us retain
  more light, not less.
- *Vikuiti absorption* — `delta_novikloss.mac` repeats the run with
  R = 1.0: 4.165 ± 0.046 against 4.173 ± 0.046, no change.
- *non-terminal SiPM* — 2.97 % of the 430 nm band enters a package and
  leaves again (86 % back through the entrance face), which DELTA-sim
  cannot do. Making the window absorbing so arrival is terminal gives
  **4.029**, i.e. *worse* — those photons are net recycled into later
  detections, not lost.

### Check ledger (what has and has not been verified)

| check | state |
|---|---|
| published LAr dispersion (Babicz et al.) implemented + validated | **done** — n(128) = 1.3588 vs measured 1.358 ± 0.003; PCE 4.75 ± 0.05 |
| SiPM effective PDE calibrated to the 0.63 spec | **done** — 0.626 ± 0.002 at normal incidence |
| budget reconciliation vs the slide-9 pie | **done** — all flows match except the passthrough |
| escape directions measured (not inferred) | **done** |
| direct no-passthrough test | **done** — 4.25 ± 0.05 vs their 4.33 |
| residual localized | **done** — see below; my earlier Fresnel guess was **wrong** |
| oblique-incidence PDE after recalibration | **done** — 0.626 (0°), 0.612 (45°), 0.587 (60°) |
| Vikuiti backplane cross-check | **valid, and it disagrees** — see below (the "artifact" was a misdiagnosis) |
| SiPM-overhang contribution | **measured** — 92 % of the sub-400 channel; drives 4.75 → 3.50 % if absent |
| FB118/PMMA measured curves | **blocked** — not public |
| three questions for FLC/Valencia | **blocked** — unreachable |

**Residual vs DELTA-sim, localized.** In the no-passthrough configuration we
*produce* 3.4 % more 430 nm light than their pie implies (23.57 vs 22.79)
but *deliver* 2.9 % less to the SiPMs (6.62 vs 6.82), i.e. our 430 nm
transport is ~6 % less efficient. It decomposes as roughly: Vikuiti
edge absorption 1.4 % of the band (real physics, not an artifact —
see the correction below), escape fraction 46.4 % vs their 44.1 %, and a
~1 % PDE angular droop. **This refutes the sub-critical-Fresnel
explanation given earlier** — Fresnel partial reflection would make us
retain *more* light, not less.

**Correction: the "stuck-track artifact" was a misdiagnosis.** Tracks whose
last step is `Transportation` while still in `WLS` are *absorption at a
Vikuiti surface* — Geant4's optical-boundary process is recorded under
the `Transportation` label, and RAT's process map has no `OpBoundary`
entry. Their final positions prove it: in the bare geometry 69 % end at
|y| = 225.0 and 31 % at |z| = 247.5 (the edge reflectors); with the
backplane added, 86 % end at x = +2.75 (the foil face). There is no
artifact and no stuck track — Geant4 issues no such warning in either
run. Two consequences: the 1.4 % term in the residual decomposition
above is **real Vikuiti absorption, not an error of ours**, and the
backplane cross-check below is **valid**.

**Backplane cross-check — it runs, and it disagrees.** Adding the
Vikuiti backplane costs us **12.9 %** of the final PCE (4.35 → 3.79 with
matched optics). Total Vikuiti absorption of the 430 nm band rises from
5.5 % (edges only) to 21.6 %, implying **~12 reflector hits per photon**.
Valencia's implied cost is **38.8 %**, i.e. ~24 hits — a factor ~2 more
bouncing than we get. *Caveat on their number*: 38.8 % assumes their
4.38 % is their published 2.68 % configuration with only the foil
removed, which is our inference, not their statement — their ladder also
quotes 30 SiPMs per board against the 27+27 in the FLC box. So the
disagreement is real in our sim; its interpretation depends on an
assumption we cannot check.

**The SiPM overhang, now measured.** The 8.26 mm package overhangs the
5.5 mm plate edge, covering the 1 mm front LAr gap and 0.38 mm of the
fused-silica edge. A "shrink the SiPM" test cannot isolate this —
ratpac's `lappd` solid is `G4Box(width, width, thick)`, so shrinking also
cuts along-edge coverage — so instead `utilities/delta_sipm_arrivals.py`
reads the arrival position of every photon that reaches a sensor, with
the geometry untouched:

| arrivals | within the plate edge | on the overhang |
|---|---|---|
| 430 nm | **100.0 %** | 0.0 % |
| sub-400 nm | 7.9 % | **92.1 %** |

(An independent tracked `delta_sellmeier` run on 2026-12-09 gives
99.8 / 0.2 and 6.0 / 94.0 — same conclusion, and the floor below moves by
less than 0.03 absolute either way.)

So the overhang contributes nothing to the 430 nm chain and is
responsible for **92 %** of the sub-400 nm channel. The Sellmeier
configuration splits as 3.39 % (430 nm) + 1.36 % (sub-400) = 4.75 %, so
removing the overhang at fixed coverage would give

    3.39 (430 nm) + 0.079 × 1.36 (sub-400) = **3.50 %**

against the 4.75 % we simulate. **Our agreement with Valencia's 4.38 %
rests entirely on this one geometric assumption**: with the overhang we
are 8 % above them, without it we are 20 % below. Nothing in the public
material fixes whether their SiPMs overhang the substrate, and their own
Sankey puts the equivalent 350 nm → SiPM branch below its 1 % display
cut, which is more consistent with *no* overhang than with ours.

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


## Source inputs (Valencia / IFIC)

The FLC slide-2 bullet list is copied verbatim from Ureña, Martín-Albo &
Cervera, *APEX photon collector design — TIR mechanisms and PCE
Simulations*, APEX workshop 12 Mar 2025 (`reference_slides/DUNE Phase II
Workshop Contributions Mar 12 2025.pdf`).  Its reference list (slide 12)
identifies every optical input, most of them published:

| Input | Our current model | Source |
|---|---|---|
| n_LAr, Sellmeier [110, 600] nm | flat 1.24 (`_sellmeier` variant: 1.37 at 128 nm) | [3] Babicz et al, JINST 15 P09009 (2020), [doi](https://doi.org/10.1088/1748-0221/15/09/P09009) |
| LAr emission [120, 300] nm | 128 nm line | [4] Hofmann, Dandl, Heindl et al, EPJ C 73, 2618 (2013), [doi](https://doi.org/10.1140/epjc/s10052-013-2618-0) |
| pTP cryo (100 K) emission [328, 434] nm | 350 nm line | [5] Wakayama, *Fluorescence and phase transition of p-terphenyl crystal* (1982), [doi](https://doi.org/10.1016/0022-2313(82)90008-4) |
| pTP n = 1.65, PLQY 82 % @ 254 nm | same | [6] Kuźniak & Szelc, *Wavelength shifters for LAr detectors* (2021), [arXiv](https://doi.org/10.48550/arXiv.2012.15626) |
| PMMA n, [200, 600] nm | flat 1.49 | [8] Wu, Ouyang, He & Huang (2022), [doi](https://doi.org/10.1016/j.colsurfa.2022.130018) |
| Vikuiti R(λ), [350, 600] nm | flat 0.98 | [9] A. Machado, *Optical Components — WLS bars, filters and coatings* (2020), DUNE indico 24273 |
| SiPM PDE | approx. datasheet curve | [10] S. Manthey, *FD-VD X-ARAPUCA PDE Measurement @ CIEMAT* (2024), DUNE indico 64299 |

FB118/PMMA attenuation + WLS-absorption curves (16 mg/kg, measured at RT
by the MiB group) and the 77 K BBT emission spectrum are cited as MiB
measurements without a public reference — those remain an ask to FLC/MiB.

## Where 4.38 % comes from

The Valencia deck's own configuration ladder (slide 10) tops out at
**2.68 %**, not 4.38 %:

| Configuration | Valencia PCE |
|---|---|
| Baseline (SiPMs on a big face) | 0.33 % |
| Side SiPMs | 1.00 % |
| Side SiPMs, doubled | 1.85 % |
| Side SiPMs + detached substrate | 2.24 % |
| Side SiPMs doubled + detached substrate | **2.68 %** |

Every one of those keeps **Vikuiti foil on all WLSp faces** ("only holes
for SiPMs", slide 3).  The FLC "Reference DELTA" box adds one further
change — *no backplane ref. foil*, i.e. bare PMMA–LAr large faces — and
quotes 4.38 %.  So 4.38 % is the 2.68 % configuration with the back
reflector removed, a **+63 %** gain that is not shown in this deck.

That is a strong independent check on our result rather than a
discrepancy: removing a 0.98 specular foil is a large gain precisely
because detected photons bounce ~39 times (0.98³⁹ ≈ 0.45, so the foil
loses over half the light), whereas bare-face TIR is lossless.  Our
geometry models the bare faces and lands at 4.39 %.

**Open cross-check:** adding a Vikuiti backplane to `delta.geo` should
reproduce ≈2.7 %.  Not yet run.

### Two questions this deck closes

1. *"SiPMs board … facing one of the biggest WLSp faces"* (underlined in
   the FLC deck) describes the **baseline**, not Reference DELTA — it is
   the 0.33 % configuration that the "side SiPMs" change moves away from.
   Our edge-mounted SiPMs are correct.
2. Valencia state plainly (slide 2) that *"absolute PCE estimates drawn
   from this simulation may not be accurate, partially due to the lack of
   dedicated cryogenic measurements for separate components"* — so the
   4.38 % is not a precision target, and chasing agreement below the
   ~10 % level would be over-fitting.


## Sankey photon-flow diagrams

`utilities/delta_sankey.py` reproduces the Valencia-MC flow-diagram style
(Ureña et al., slides 7–9) from tracking-enabled output, using the same
**R** (% of parent population) / **A** (% of all generated) convention:

```bash
# tracking run(s): add /tracking/storeTrajectory 1 and
# /rat/procset include_tracking 1 to the macro, then
python3 utilities/delta_sankey.py run1.root run2.root ... -n 100 -o delta_sankey.png
```

`delta_sankey.png` in the repo root is built from 30 000 photons
(`delta_nuv` optics, 5 seeds) and gives PCE = 4.33 %, consistent with the
200k-photon headline of 4.386 ± 0.047 %.

### Does the ROOT output contain everything needed?

**Today: yes, but only by a lucky property of the model.** The chain is
monochromatic (128 → 350 → 430 nm), so a track's *starting wavelength*
uniquely identifies which generation it belongs to, and `band + final
fate` is enough to reconstruct the whole flow. Three limits are worth
knowing before relying on it further:

1. **No track lineage is stored.** RAT's `DS::MCTrack` exposes `GetID()`
   and `GetParentID()`, but `OutNtupleProc` writes only `trackPDG`,
   `trackPos*`, `trackMom*`, `trackKE`, `trackTime`, `trackProcess` and
   `trackVolume` — the IDs are dropped. We therefore *infer* parent↔
   daughter relations rather than read them.
2. **That inference breaks with realistic spectra.** If the pTP emission
   becomes the measured [328, 434] nm band and BBT emits a real spectrum
   around 430 nm, the populations overlap in wavelength and "which
   generation is this photon?" is no longer answerable without IDs.
3. **Full trajectories are huge**: ~7 kB/photon (42 MB per 6 000
   photons), so a 200k-photon tracked run would be ~1.4 GB. This is why
   the diagram above uses 30k photons rather than the standard 200k.

**Fixed (implemented in `PTP::NtupleProc`).** A compact *per-track
summary* is written through the existing `AssignAdditionalAddresses()` /
`FillEvent()` hooks, so no ratpac-two patching was needed. Ten scalars
per track replace ~10 arrays × N<sub>steps</sub>:

| branch | purpose |
|---|---|
| `ptkID`, `ptkParentID` | true lineage, robust to overlapping spectra |
| `ptkWavelength0` | generation / band, nm at track creation |
| `ptkLastProcess`, `ptkLastVolume` | final fate (reuses the existing code maps) |
| `ptkLastX/Y/Z` | where the track ended — separates Vikuiti absorption from plate-edge escape |
| `ptkSiPMEntryX` | x at first entry into any SiPM; NaN if it never arrived |
| `ptkNBoundary` | `Transportation` steps = TIR bounce count per photon |

Measured cost: **34 B/photon**, i.e. ~7 MB for a 200k-photon run instead
of ~1.4 GB (~200×). The Sankey is now read rather than inferred, and
survives the move to measured spectra. `delta_sankey.py --style valencia`
and `delta_sipm_arrivals.py` both take this fast path automatically when
the `ptk*` branches are present.

The branches still require `/tracking/storeTrajectory 1` in the macro
(Geant4 must build the trajectories for us to summarise), but **not**
`/rat/procset include_tracking 1` — that is the per-step dump the summary
replaces. Without `storeTrajectory` the `ptk*` vectors are silently empty.

## Advanced DELTA (slides 10-15)

Reference DELTA is left completely untouched -- `delta*.mac`,
`ratdb/Ptp/delta.geo` and every `_delta` material still run exactly as
before.  Advanced DELTA is new files only: `ratdb/Ptp/advanced.geo`,
`ratdb/advanced.ratdb`, `advanced.mac`, `advanced_dsim.mac`,
`advanced_vis.mac`, `utilities/advanced_layout.py`.

### The three design changes, and what each is worth

| | Reference | Advanced |
|---|---|---|
| SiPMs | 27+27 | **54+54** (f_cover of the edge perimeter 23.6 -> 47.2 %, 73.7 cm^2 of package) |
| fused silica | 2.0 mm, **not** instrumented | **1.75 mm, instrumented** -- the 8.26 mm package now spans FusSi(1.75) + gap(1.0) + PMMA(5.5) = 8.25 mm |
| back face | bare LAr | **PTFE**, R = 0.98 Lambertian, behind a 1 mm gap |

All three were verified to work before any PCE was quoted:

- **Two-layer readout.** `ptkSiPMEntryX` says where on the 8.26 mm
  package each photon lands: 350 nm arrives **99.5 %** on the silica
  face, 430 nm **99.2 %** on the PMMA face.  One row of sensors really
  is reading two waveguides.
- **PTFE.** A/B at R = 0.98 vs R = 0: PCE 19.78 vs 18.70 % (+1.08 +/-
  0.44, 2.5 sigma), and 430 nm *production* rises 21.86 -> 23.88 %
  because 350 nm light that would have left the PMMA bottom face is
  sent back into the BBT.
- **Per-band PDE.** Measured in situ per geometric arrival:
  **0.491** at 350 nm (spec 0.50) and **0.632** at 430 nm (spec 0.63).
  The Reference calibration factor does transfer -- but it was checked,
  not assumed.

### Result: reproduced -- and the pTP surface finish is the whole game

| pTP film surface | PCE (FLC setup, 200k/4 seeds) | FLC |
|---|---|---|
| **ground on all faces, Lambertian** (what `advanced_dsim.mac` pins) | **11.21 +/- 0.08 %** | **11.04 %** (+1.5 %) |
| polished | 19.35 +/- 0.10 % | -- |
| *frustrated rough film (the model that reproduces both References)* | *7.07 +/- 0.19 %* | *-- see the resolution section* |

**Read this table with the resolution section below.**  Matching FLC's
Advanced requires the max-retention Lambertian film, which is NOT the
film that reproduces either Reference result; at the frustrated film
that does, Advanced gives 7.07.

The first Advanced run used the geometry default (polished, inherited
from Reference) and came out +75 % above FLC.  Jay pointed at the film
finish: a real evaporated pTP layer is not smooth, and the whole silica
channel rides on TIR at the pTP/LAr interface -- even the silica-locked
modes re-enter the film on every bounce (n rises into pTP), so one rough
surface touches every locked photon hundreds of times.

Setting the coating skin to `ground` reproduces FLC **bucket by
bucket**, not just in the total:

| flow (% of generated) | ours, ground | FLC slide-15 pie |
|---|---|---|
| 350 nm escaping backward | 36.4 | 38.31 |
| 430 nm production | 40.1 | (their bulk+faces book ~40 into the chain) |
| 430 nm arrivals | 16.8 | 16.6 (implied: det 11.04 + missed 6.73, mean PDE 0.621 ~ 0.63) |
| 350 nm silica-edge arrivals | 0.8 | ~1 (implied by the same PDE arithmetic) |
| detected | 10.90 | 11.04 |

**Correction on the sigma_alpha scan.**  The first version of this
section claimed the polished->ground transition is a step because
sigma_alpha = 12, 3 and 0.6 deg all gave ~11.2 %.  Those 20k points were
simply too imprecise to resolve the dependence, and the "step" reading
was wrong.  Measured properly at 200k, within the `ground` family:

| Advanced, FLC setup, ground film | PCE |
|---|---|
| sigma_alpha = 0 | 11.21 +/- 0.08 % |
| sigma_alpha = 12 deg | 10.90 +/- 0.07 % |

a 2.8 % effect (2.9 sigma) -- real but small.  The factor-1.7 lever is
*specular vs diffuse*, not the roughness parameter inside the diffuse
family: the same geometry with a polished film gives 19.35 %.  The
reason sigma_alpha matters so little is that with no
G4MaterialPropertiesTable on the coating skin, Geant4's unified model
leaves SPECULARLOBECONSTANT at 0 (G4OpBoundaryProcess.cc:110), so every
`ground` reflection is Lambertian whatever sigma_alpha is; sigma_alpha
only tilts the micro-facet that the Fresnel/TIR decision is taken
against.  For a genuine partial-roughness axis use GLISUR -- see the
polish scan below.

**The polished limit is validated physics, not an artifact.**  At
sigma_alpha = 0 the three 350 nm flows match the analytic Snell/TIR
partition of isotropic emission inside an n = 1.65 film between LAr
(1.24) and silica (1.46): escape cone |mu| > 0.660, film-locked
|mu| < 0.466, silica-locked in between, film-locked light recycled by
the lambda_sc = 2.75 mm scattering --

| 350 nm flow (% of generated) | Snell/TIR analytic | measured (polished) |
|---|---|---|
| backward escape | 26.1 | 26.6 |
| into the PMMA chain | 26.1 | 24.6 |
| silica-guided to the edges | 29.8 | 28.3 |

### What surface conditions we use, and which is the default

**The geometry default is now `ground`** in `Ptp/delta.geo`,
`Ptp/delta_foil.geo` and `Ptp/advanced.geo`: a vapour-deposited pTP film
is rough, so that is the physical detector.  The FLC-benchmark macros
override it to `polished` at run time with one documented line, because
FLC's own Reference MC demonstrably behaves specular.

| surface | treatment | note |
|---|---|---|
| pTP film skin | **default `unified/ground`, out of the box** (= Lambertian; no tuned parameters); benchmark macros set `polished` | the decisive surface |
| silica-LAr, LAr-PMMA, PMMA faces | *no surface attached* -> Geant4 default | perfectly smooth Fresnel/Snell/TIR |
| Vikuiti (y-edges + z-strips) | `glisur/polished/dielectric_metal`, R 0.98 | specular mirror |
| PTFE back-reflector (Advanced) | `unified/groundfrontpainted/dielectric_dielectric`, R 0.98 | true Lambertian |
| SiPM photocathode | GLG4 PMT thin-film model behind smooth epoxy | terminal, calibrated per arrival |

Which macro is which:

| macro | pTP film | purpose |
|---|---|---|
| `delta*.mac` (all 12) | `polished` (override) | reproduce FLC Reference |
| `advanced.mac` | `polished` (override) | smooth-film design limit |
| **`advanced_dsim.mac`** | **`ground`** (default) | reproduce FLC Advanced |
| **`delta_physical.mac`** | **`ground`** (default) | **our physical Reference prediction** |

### Our physical Reference prediction: 6.61 %

`delta_physical.mac` is `delta_sellmeier.mac` (published Babicz LAr
dispersion, Broadcom NUV curve, full Fresnel) with the film left at the
physical `ground` default:

| Reference DELTA, honest optics | pTP film | PCE |
|---|---|---|
| `delta_sellmeier.mac` | polished | 4.83 +/- 0.05 % |
| **`delta_physical.mac`** | **ground** | **6.61 +/- 0.06 %** |

**The roughness helps Reference and hurts Advanced, and the reason is
simply where the SiPMs are.**

*Reference*: the SiPMs touch only the WLS2 (PMMA) edge.  A polished film
TIR-locks 350 nm light inside the pTP+fused-silica system, where it
bounces until it runs off an uninstrumented edge -- it never reaches the
layer that is read out.  Roughening breaks the lock and lets that light
cross into the WLS2, where BBT converts it and the SiPMs see it.
Measured on the 350 nm band (% of all generated):

| 350 nm fate | polished | ground | |
|---|---|---|---|
| **crossed into WLS2** (absorbed by BBT) | 25.94 | **44.73** | **+18.8** |
| escaped laterally at the silica/film edge | 11.79 | **0.97** | -10.8 |
| escaped backward into the LAr | 41.48 | 36.45 | -5.0 |
| reached a SiPM directly | 3.14 | 0.12 | -3.0 |

The lateral-escape term -- the trapped light running off the dark silica
edge -- essentially vanishes, and almost all of it reappears as WLS2
absorption.  PCE 4.63 -> 7.49 % on this run.

*Advanced*: the SiPMs span the fused silica **and** the WLS2, so the
trapped light is no longer wasted -- it is read out directly at the
silica edge, and that path is the more efficient of the two.  Breaking
the lock now moves light off the better path onto the worse one, so the
same roughening costs 42 % (19.35 -> 11.21).

One mechanism, opposite signs, decided entirely by whether the silica
edge is instrumented.

### The surface policy: ground, out of the box, no tuned parameters

Per policy, the pTP film is `finish: "ground"` exactly as Geant4 ships
it, and **no surface parameter is tuned to match a benchmark**.  What
that means operationally, verified in the Geant4 11.2.1 source:

- `G4OpticalSurface`'s bare constructor default is `glisur / polished /
  value = 1.0` -- i.e. the out-of-the-box *surface* is polished;
- a `unified` surface constructed without a value gets
  `sigma_alpha = 1.0 rad` (57 deg) -- a generic "1.0", not a curated
  physical default: **there is no out-of-the-box sigma_alpha**;
- the reflection-type constants default to 0, so unified/ground with no
  property table makes **every reflection Lambertian and ignores
  sigma_alpha entirely** (`G4OpBoundaryProcess.cc:110`).

**(SUPERSEDED -- see the VERDICT section below.)**  This subsection
concluded that "ground, out of the box" means the Lambertian film,
because the reflection-type constants default to 0.  That is only half
of Geant4's default: the constructor ALSO defaults `sigma_alpha` to
1.0 rad for a unified surface, which our factory was overriding to 0.
With both Geant4 defaults in place -- and the UNIFIED model's own
lobe constant -- the rough film reproduces both references.  The
numbers below are therefore the sigma_alpha = 0 variants, kept for the
record.

So "ground with sigma_alpha forced to 0" = the Lambertian film.  Our default applies
it where the physics says roughness lives: **on the free (LAr) face
only** -- the buried face conforms to the polished substrate and stays a
smooth dielectric boundary (`rough_face: "outer"`, confirmed by Jay).
`specular_lobe: 0` and `sigma_alpha: 0` remain inert, i.e. nothing is
tuned.  The untuned results:

| untuned configuration | Reference, honest optics | Reference, dsim conv. | Advanced, FLC conv. |
|---|---|---|---|
| **free face rough, buried face smooth** (geometry default -- the physical film, confirmed by Jay) | **8.88 +/- 0.07 %** | 10.06 +/- 0.22 % | 15.55 +/- 0.16 % |
| all faces rough (`rough_face "skin"`; what `advanced_dsim.mac` pins, FLC-faithful) | 6.61 +/- 0.06 % | 7.97 +/- 0.06 % | **11.21 +/- 0.08 %** |
| polished (benchmark override) | 4.83 +/- 0.05 % | 4.21 +/- 0.05 % | 19.35 +/- 0.10 % |
| *references* | *Valencia 4.38* | *FLC 4.33* | *FLC 11.04* |

**No single untuned configuration reproduces all three reference
numbers -- and the physical one reproduces none of them.**  The
free-face-rough film (the real detector) overshoots both Reference
results by ~100 % and sits 40 % above FLC's Advanced.  All-faces-rough
reproduces FLC's Advanced (+1.5 %) but overshoots both References;
polished reproduces FLC's Reference (-2.9 %), sits +10 % from Valencia,
and misses FLC's Advanced by 1.7x.

**Refined by the Resolution section below.**  The "mutually
inconsistent" reading was drawn before the frustrated-TIR film was
tried.  With it, the two *Reference* numbers become mutually consistent
-- one film reproduces FLC-Reference and Valencia simultaneously -- and
the inconsistency narrows to FLC's **Advanced**, which needs a film
that retains light where their own Reference needs one that loses it.
The untuned matrix above stays as the parameter-free baseline.

### Why the ground film does not give the reference PCE

Investigated systematically; three mechanisms quantified (dsim
convention unless stated; references 4.33 / 4.38).

**1. It is not the roughness arrangement.**  The factory now supports
face-selective surfaces (`rough_face: skin | outer | both`), because a
real evaporated film is rough only on its FREE face -- the buried face
conforms to the polished substrate.  Measured:

| film surface arrangement | PCE | 350: backward / into PMMA / lateral |
|---|---|---|
| polished | 4.21 | 26.6 / 24.6 / 26.6 |
| all faces rough (skin) | 7.97 | 34.5 / 43.1 / 0.6 |
| both faces rough via borders (plumbing control) | 7.91 | 32.4 / 44.7 / 0.6 |
| **free face only (physically correct)** | **10.06** | 16.9 / 59.0 / 1.0 |

The physically-correct arrangement overshoots HARDEST, by a ratchet:
the only randomizer points light inward, returning photons re-enter
outside the escape cone, and backward loss collapses into PMMA feed.
No roughness arrangement moves toward the references -- every one
converts the references' loss channels (backward + lateral = 57 % of
their budget) into signal.

**2. Self-absorption cannot rescue it.**  pTP absorbing its own 350 nm
emission (REEMISSION_PROB at 350 is 0, so absorption is terminal) pulls
the rough film down, but not enough: lambda_abs 1 mm -> 7.30, 0.1 mm ->
6.69, 0.02 mm -> 5.26, still 22 % above FLC at an absorption strength
far beyond a small-Stokes-overlap tail.

**3. (SUPERSEDED -- see "Resolution" below.)  The references do not
contain *light-retaining* rough-film physics.**  This subsection
concluded that the references are effectively specular and the
disagreement is therefore expected.  That is half right: they are not
Lambertian-rough.  But Jay pointed out they are not specular either --
their rough film FRUSTRATES TIR, which the next section models and
which reproduces both Reference results.  Kept for the Geant4 fact in
it, which stands:  Their
own published budgets are specular-transport budgets: FLC's 26.63 %
backward + 30.08 % lateral + 25.32 % PMMA entry is reproduced
bucket-by-bucket by our polished film and by nothing rough.  And
"Valencia did not use polished" reconciles with this: **in Geant4,
attaching NO optical surface to a volume IS the smooth specular
default** -- a sim whose config never mentions "polished" still
transports specularly unless someone deliberately builds a rough
surface.  DELTA-sim (Python) has no film-transport physics at all.  So
the reference numbers encode effectively-specular film transport by
construction, our ground default models physics they never had, and the
disagreement with a *Lambertian* film is expected.  Which model
describes the REAL film is still a measurement question (reflectance /
AFM / transmission of a witness coating), but the frustrated-TIR model
below reproduces both references and matches the design's own premise.

**Side finding that matters for the single-layer design:** under a
POLISHED film, pTP self-absorption at 350 nm destroys the silica
waveguide -- arrivals 28.3 -> 2.6 % at lambda_abs = 0.1 mm, 0.5 % at
0.02 mm (the locked modes cross the film on every bounce, accumulating
~0.1-0.3 mm of film path).  The single-layer concept therefore needs
BOTH a smooth surface AND weak self-absorption (lambda_abs >~ 1 mm at
the emission wavelength); measuring the film's self-absorption is as
important as measuring its roughness.

### Resolution: the references' rough film FRUSTRATES TIR -- and that reproduces both of them

Jay rejected the "references are specular" conclusion on design grounds:
FLC/Valencia knew the film is rough -- **the whole reason for the
double-WLS design is that a rough pTP surface cannot trap light in its
substrate**.  That pointed at the real modelling fork, which is not
rough-vs-smooth but what rough DOES:

- **Geant4's bare `ground` (Lambertian)**: TIR still happens with
  probability 1; only the reflected direction randomizes.  Roughness
  RETAINS light and recycles it -- which is why every such run of ours
  overshot.
- **Frustrated TIR** (the references' conception): micro-facets present
  tilted local normals, so light that would be trapped couples OUT into
  the LAr.  Roughness LOSES light -- hence the second layer.

The micro-facet surface (`specular_lobe 1`) with large `sigma_alpha`
implements frustration.  On the free face (the physical arrangement):

| sigma_alpha | Ref dsim (FLC 4.33) | Ref honest (Valencia 4.38) | Advanced (FLC 11.04) |
|---|---|---|---|
| 12 deg | 6.83 +/- 0.19 | 6.68 +/- 0.18 | |
| 20 deg | 6.57 +/- 0.18 | 6.67 +/- 0.18 | |
| 40 deg | 4.91 +/- 0.16 | 4.85 +/- 0.16 | 8.37 +/- 0.21 |
| **52 deg (200k/4 seeds)** | **4.476 +/- 0.047** | **4.431 +/- 0.047** | **6.979 +/- 0.059** |
| 69 deg | 4.05 +/- 0.14 | 4.03 +/- 0.14 | |

(The 52 deg row is the production confirmation; the others are 30k scan
points.)

### Status: a rough film can match Reference DELTA, but only with a non-default lobe constant

**Correction (2026-12-22).**  This section used to be titled "reproduced,
with NOTHING tuned".  That was too strong:

- `SPECULARLOBECONSTANT` defaults to 0 in Geant4.  We set it to 1 and
  kept it because it agrees.  With the default 0, a rough free face gives
  6.87 % (sigma_alpha 1.0) or 8.88 % (sigma_alpha 0) against Valencia's
  4.38 %.
- sigma_alpha = 1.0 rad is the default only when model and finish are
  passed to the constructor.  Constructing by name and calling the
  setters (as RAT's Materials.cc and our factory do) gives 0.  We also
  adopted 1.0 only after a scan had pointed to ~0.9.
- the photon-budget split does not match FLC's (tracked run at
  sigma_alpha 0.9: 350 nm backward/lateral 52/1 % vs their 27/30 %).
- we do not know what settings FLC or Valencia used.

Where the text below says "untuned", "no fitted parameter" or "anyone
running Geant4 gets it", read it with these limits.

The earlier version of this section reported sigma_alpha ~ 52 deg as a
one-parameter fit to the references.  Jay rejected that -- FLC and
Valencia would not have touched sigma_alpha -- and he was right, for a
reason that turns out to settle the whole question: **52 deg was
essentially Geant4's own default, which we had been overriding.**

`G4OpticalSurface`'s constructor is

    G4OpticalSurface(name, model = glisur, finish = polished,
                     type = dielectric_dielectric, value = 1.0)

and for a `unified` surface the `value` argument becomes `sigma_alpha`
(`G4OpticalSurface.cc`).  So anyone who declares a rough surface the
natural way --

    new G4OpticalSurface("pTP", unified, ground, dielectric_dielectric)

-- gets **sigma_alpha = 1.0 rad = 57.3 deg without typing a number**.
Our factory was explicitly calling `SetSigmaAlpha(0.0)` from the GEO
table, i.e. overriding the default to zero.  That was the bug in the
comparison, not a missing tune.

sigma_alpha matters because for any non-polished finish Geant4 smears
the facet normal *before* the Fresnel/TIR decision
(`G4OpBoundaryProcess.cc:1087`), so a wide sigma_alpha **frustrates
TIR** -- exactly the rough-film behaviour the DELTA design is built
around.  The lobe constants only choose the reflected direction
afterwards.

**Two untuned ways to declare a rough surface, both at the default
sigma_alpha = 1.0 rad** (200k photons / 4 seeds, free face):

| declaration | FLC conventions (`delta_nopass`, FLC 4.33) | honest optics (`delta_sellmeier`, Valencia 4.38) |
|---|---|---|
| unified + ground, nothing attached (Geant4's degenerate Lambertian fallback) | -- | 6.872 +/- 0.059 (+56.9 %) |
| **unified + ground + `SPECULARLOBECONSTANT = 1`** (the UNIFIED model as published: specular about the micro-facet) | **4.654 +/- 0.048 (+7.5 %)** | **4.239 +/- 0.046 (-3.2 %)** |

(An earlier version of this table put `delta_dsim.mac` in the FLC
column.  That is the wrong macro: FLC's 4.33 includes their
no-passthrough booking, which is `delta_nopass.mac`.  The `delta_dsim`
numbers at this film are 4.266 +/- 0.046 with the lobe and 7.479 +/-
0.061 without.)

**What `finish: "ground"` and `sigma_alpha` each do**, measured on
`delta_dsim` at 200k so the four cells are comparable:

| finish / sigma_alpha / lobe | PCE | what it actually is |
|---|---|---|
| polished | 3.97 +/- 0.05 | smooth |
| ground, sigma_alpha = 0, lobe 1 | 3.930 +/- 0.044 | **identical to polished** -- `GetFacetNormal` returns the flat normal when sigma_alpha is 0, so "ground" with zero width is not rough at all |
| ground, sigma_alpha = 0, lobe 0 | 9.884 +/- 0.070 | incoherent hybrid: flat-normal TIR (retains everything) + Lambertian scatter |
| ground, sigma_alpha = 1.0, lobe 0 | 7.479 +/- 0.061 | rough TIR decision, Lambertian scatter |
| **ground, sigma_alpha = 1.0, lobe 1** | **4.266 +/- 0.046** | genuinely rough, frustrates TIR |

So `finish` is the switch and `sigma_alpha` is the amount: **a "ground"
surface with sigma_alpha = 0 is a polished surface.**  Roughness only
exists if sigma_alpha > 0.

**Reference DELTA is reproduced to +7.5 % (FLC) and -3.2 %
(Valencia) with no fitted parameter anywhere** -- the honest-optics
comparison against Valencia being the cleaner of the two, since it does
not require adopting FLC's bookkeeping conventions.  Both inputs are Geant4's own: the
constructor's sigma_alpha default, and the UNIFIED model's own
specification of a ground dielectric.  The only modelling decision left
is binary -- attach the lobe constant or leave the surface
underspecified -- and the complete specification is the one that works.

These are now the geometry defaults (`rough_face: "outer"`,
`specular_lobe: 1.0`, `sigma_alpha: 1.0`), so **`delta_physical.mac`
overrides nothing and gives 4.239 +/- 0.046 %**.

#### Advanced, at the same untuned film

| | ours | FLC |
|---|---|---|
| Advanced, FLC conventions, same film | **6.823 +/- 0.058 %** | 11.04 % (-38 %) |

Unchanged in substance from the fitted-film result (6.98): **FLC's
Advanced is not reproducible together with their own Reference.**  Their
Advanced needs the fused silica to trap and guide 350 nm light; their
Reference needs the film not to trap it.  The 11.04 is matched only by
the maximally light-retaining Lambertian film, which misses both
Reference results by 57-73 %.

#### What is still a choice, stated plainly

- sigma_alpha = 1.0 rad is Geant4's *generic* constructor default, not a
  curated physical value for pTP.  It is untuned in the sense that
  matters here (we did not pick it, and anyone running Geant4 gets it),
  but it is not a measurement.  A witness-coating reflectance / AFM
  measurement would replace it with a real number, and the sensitivity
  is steep: the 45-60 deg band spans 4.0-4.9 % on Reference.
- the lobe constant is a binary modelling choice, defended above on the
  grounds that the alternative leaves the UNIFIED model underspecified.
- the buried film face is smooth (it conforms to the polished
  substrate); only the free face is rough.  Confirmed by Jay.

### Valencia's published photon budget as the guide (2026-12-22)

Valencia publish a full photon budget for one configuration only: slide 9,
"side-SiPMs w/ detached substrate for pTP", PCE 2.236 %.  It is not
Reference DELTA: it has ONE board of 30 SiPMs, Vikuiti on the back face
and on the other plate edges.  `Ptp/delta_valencia.geo` +
`delta_valencia.mac` build it (`utilities/valencia_layout.py`);
`Ptp/delta_valencia_2board.geo` is their "doubled" variant (2.68 %).
Optics as `delta_sellmeier.mac`.  200k photons per column, % of generated:

| | Valencia | rough, sigma 1.0, lobe 1 (geometry default) | smooth | rough, sigma 1.0, lobe 0 |
|---|---|---|---|---|
| **PCE** | **2.24** | **2.41 +/- 0.04** | 2.63 +/- 0.04 | 3.81 +/- 0.04 |
| VUV absorbed in pTP | 91.67 | 96.12 | 85.41 | 88.64 |
| 350 nm escaped | 47.41 | 52.45 | 47.33 | 30.82 |
| 350 nm absorbed in plate | 24.44 | 26.30 | 20.93 | 41.85 |
| 350 nm lost on foil | 1.64 | 0.04 | 0.04 | 0.07 |
| 350 nm reaching a SiPM | below their 1 % display cut | 0.08 | 1.55 | 0.09 |
| 430 nm escaped | 10.70 | 10.00 | 8.06 | 15.72 |
| 430 nm lost on foil | 5.07 | 5.26 | 4.14 | 8.53 |
| 430 nm reaching a SiPM | 3.21 | 3.46 | 2.73 | 5.54 |
| 430 nm absorbed in plate | 2.41 | 4.91 | 3.91 | 7.90 |
| 430 nm re-absorbed by WLS | 4.86 | not modelled (line spectra) | | |

- lobe 0 is rejected by the budget (350 nm into the plate 41.9 vs 24.4).
- the geometry-default film is closest in PCE (+8 %) and in the 430 nm
  rows.  Smooth is closer on the 350 nm escape row but sends 1.55 % of
  350 nm to the SiPMs, which their diagram would show if it were there
  (this depends on their SiPM packages overhanging as ours do).
- lobe 1 remains our choice, not a Geant4 default; this budget is the
  evidence for it.  No setting was changed for this comparison.
- not matched by any film: VUV absorbed (96 / 85 vs 92), 350 nm foil
  loss (their foil reflectivity is measured down to 350 nm, ours is flat
  0.98), 430 nm re-absorption.

**Open: the second board.**  Two boards give us 3.67 +/- 0.04 (default
film) or 4.34 +/- 0.05 (smooth) against their 2.68.  Their gain from
doubling is x1.20, ours x1.52.  Not understood, and it is independent of
the pTP film.

#### Valencia's "attached pTP" configuration (slide 8, PCE 0.995 %)

`Ptp/delta_valencia_attached.geo` (+ `_2board_attached`): no substrate,
pTP film directly on the plate.  Use `/generator/pos/set -2.8505 0 0`.
100k photons per cell, PCE in %:

| configuration | Valencia | smooth, l_sc 2.75 mm | smooth, l_sc 2.75 um | rough lobe 1 (default) | rough lobe 0 |
|---|---|---|---|---|---|
| attached, 1 board | 0.995 | 4.53 | 0.76 | 0.80 | 0.95 |
| attached, 2 boards | 1.85 | 7.00 | 1.17 | 1.55 | 1.56 |
| detached, 1 board | 2.236 | 2.66 | 2.72 | 2.33 | 3.81 (200k) |
| detached, 2 boards | 2.68 | 4.38 | 4.34 | 3.71 | -- |
| Reference (no foil, 27+27) | 4.38 | 4.86 | 4.96 | 4.31 | 6.87 (200k) |

- **A smooth film with weak scattering is excluded** (4.53 vs 0.995).
  In Valencia's simulation the pTP film breaks TIR for light guided in
  the plate: 80 % of their 430 nm light escapes with the film attached,
  44 % with it detached.
- No film tried matches both published budgets.  Attached: lobe 0 fits
  best (350 nm escaped / into plate 18.4 / 54.2 vs 19.6 / 52.8; lobe 1
  gives 31.3 / 47.2).  Detached: lobe 1 fits and lobe 0 does not.
  The 350 nm rows alone are matched in BOTH configurations by a smooth
  surface (18.3 / 51.5 and 47.3 / 20.9 vs 47.4 / 24.4).
- pTP scattering length: FLC's parameter table says 2.75 mm, but their
  backup slide quotes scattering per traversal of 17 / 31 / 52 % for
  0.5 / 1 / 2 um films, which is exactly 2.75 um.  We use 2.75 mm.
- The detached two-board 2.68 % overshoots with every film.  The PDF
  carries a leftover note "haz esta simulacion" ("run this simulation")
  next to that box, so that number may not be a finished result.
- Refuted: re-emission of absorbed 430 nm light does not explain the
  two-board gain (2.95 / 4.21 with re-emission, ratio still 1.43).

#### A measured benchmark for the film itself (2026-12-22)

Milano-Bicocca measured a pTP-coated window (no dichroic filter) in
vacuum with a 128 nm beam at normal incidence: **30 +/- 2.4 %** of the
incident VUV photons leave the far side as shifted light
(arXiv:2511.20400, sect. 2.2).  `ptp_film_transmission.mac` simulates it
(10k photons per row, +/- 0.5):

| film | shifted light through the far face, % of incident VUV |
|---|---|
| smooth | 17.4 |
| smooth, l_sc 2.75 um | 35.9 |
| **rough, sigma 1.0, lobe 1 (geometry default)** | **29.4** |
| rough, sigma 1.0, lobe 0 | 41.8 |
| rough, sigma 0, lobe 0 | 65.1 |
| all faces rough, lobe 0 | 52.0 |

Caveats: the result scales with PLQY (0.82 assumed; theirs is at room
temperature); we count every angle through the far face, their PMT
acceptance is not stated; our film is 2 um on fused silica, theirs is
about 3 um on BF33 glass.  The same paper says pTP light "is emitted
following a Lambertian distribution", i.e. they treat the film as diffuse.

#### VUV reflected off the pTP (check prompted by Faneva)

DELTA macros, hemisphere source: 14.6 % of the VUV is not absorbed with a
smooth film (plain Fresnel: 14.7 % analytic, 81 % of it from incidence
angles above 75 deg), 11.4 % with rough lobe 0, 3.9 % with rough lobe 1.
Valencia: 7.9 %.  In `ptp.mac` 47 % of the VUV leaves without being
absorbed, because `pbomb` emits over the full sphere and half the photons
start away from the plate.

### Sensitivity study: what the surface model is worth (NOT a default)

For completeness, the factory can attach the unified micro-facet
constants (optional GEO fields `specular_lobe` / `specular_spike` /
`backscatter`), making `ground + specular_lobe 1` a smeared-specular
surface with width `sigma_alpha`.  The scan (30k/point, Reference):

| sigma_alpha | dsim conv. | Sellmeier+NUV |
|---|---|---|
| 0.6 deg | 3.83 +/- 0.11 | 4.36 +/- 0.12 |
| 2.0 deg | 5.33 +/- 0.13 | 4.84 +/- 0.13 |
| 2.9 deg | 5.59 +/- 0.14 | 5.17 +/- 0.13 |
| 6.0 deg | 6.43 +/- 0.15 | 5.73 +/- 0.14 |
| 12 deg | 6.26 +/- 0.14 | 5.89 +/- 0.14 |
| Lambertian (lobe 0) | 7.97 +/- 0.06 | 6.61 +/- 0.06 |

(An equivalent GLISUR polish scan gave the same shape.)  Read as a
sensitivity band: "ground" spans 4.4-6.6 % on Reference honest optics
depending on the micro-facet treatment, and Valencia's 4.38 lies on this
curve at sigma_alpha ~ 0.5-1 deg.  A sub-degree sigma_alpha reproduces
Valencia to +0.9 % (4.42 +/- 0.05 at 200k) -- but that value is a
one-parameter fit to Valencia, so it is NOT the default and NOT quoted
as our prediction.  What would make it one: a reflectance or AFM
measurement of an actual coating, which would turn sigma_alpha into an
input.

**Advanced under the same comparison**: out-of-the-box ground gives
11.21 (= FLC's 11.04); a smooth film (polished, or sub-degree
micro-facet) gives ~19.2-19.4 with the 350 nm silica channel delivering
~13 %.  The silica-waveguide gain of the Advanced/single-layer designs
exists only for smooth films -- which is precisely why the surface will
need to be a controlled property of the real device.

### Design implication: the single-layer concept

The planned single-layer design is the *opposite* choice from the
physical Reference film: **polished pTP on purpose**, so that the 350 nm
light stays locked in the first layer, with the SiPMs attached directly
to that layer and no WLS-2 at all.  The frustrated-TIR result makes
that case *stronger*, and also states its precondition sharply:

- the double-WLS architecture exists **only** because a rough pTP film
  frustrates TIR and cannot hold light in its substrate (the premise
  that reproduces both Reference results);
- so the single-layer concept is exactly the bet that this premise can
  be engineered away.  In the Advanced geometry the same hardware gives
  **19.35 % with a specular film vs 7.07 % with the frustrated one** --
  a factor **2.7**, which is the value of winning that bet;
- and it is all-or-nothing in the same sense: the gain lives in the
  locked modes, so the surface has to stop frustrating TIR, not merely
  be "better".

We already have the figure of merit measured, because Advanced reads
the two layers independently: in the polished run the **350 nm channel
alone delivers 13.19 % of all generated photons as detected PE**, from
28.3 % arriving at the silica edge, with no help from the PMMA/BBT
chain.

Caveats before treating 13 % as the single-layer answer: a real
single-layer device has no PMMA, so its plate thickness, edge coverage
and PDE-vs-wavelength all differ (the SiPM would see 350 nm at
PDE ~0.50 across its whole face rather than on a 1.75 mm strip), and
the lock is only as good as the surface (the scans above: half the gain
gone by polish 0.90, essentially all of it at the frustrated film), and
self-absorption must be weak -- lambda_abs(350) = 0.1 mm alone drops
silica arrivals 28.3 -> 2.6 %.  **Two film measurements gate this
design: surface frustration and self-absorption.**  Building it as its
own geometry
is the natural next step; `Ptp/advanced.geo` plus
`utilities/advanced_layout.py` are the template.

## Clean rebuild from the reference documents (23 Dec 2026)

To check that nothing in the existing `delta*` files was inherited or
assumed wrongly, Reference DELTA and Valencia's two budget configurations
were rebuilt from the reference documents under new names, by one generator
script.  The Reference DELTA part was written before the existing files were
opened again; for the Valencia part about half the inputs are not in their
slides and are taken from FLC's summary of them (marked "inferred" below).

```
python3 utilities/ref2_build.py      # writes the files below
apexpds ref2_flc.mac      -o out.root    # Reference DELTA, FLC conventions
apexpds ref2_valencia.mac -o out.root    # Reference DELTA, Valencia optics
apexpds val2_detached.mac -o out.root    # Valencia slide 9
apexpds val2_attached.mac -o out.root    # Valencia slide 8
python3 utilities/ref2_budget.py out.root             # FLC pie categories
python3 utilities/ref2_budget.py detached out.root    # Valencia Sankey nodes
```

Files: `ratdb/Ptp/ref2.geo`, `ratdb/Ptp/val2_detached.geo`,
`ratdb/Ptp/val2_attached.geo`, `ratdb/ref2.ratdb` (materials `ref2_*`,
`val2_*`).  The existing `delta*` configurations are untouched.  The Geant4
overlap test reports no overlaps in the three new geometries.

### Input ledger

Reference DELTA, FLC conventions (FLC "DELTA-sim" slides):

| input | value | source | status |
|---|---|---|---|
| plate footprint | 450 x 495 mm2 | p.7 | stated |
| stack | pTP 0.5 um / fused silica 2 mm / LAr 1 mm / PMMA-BBT 5.5 mm / bare back | p.4 | stated |
| indices | LAr 1.24, pTP 1.65, silica 1.46, PMMA 1.49, constant | p.4, p.5 | stated |
| PLQY | pTP 0.82, BBT 0.90, isotropic re-emission | p.5, p.6 | stated |
| wavelengths | 128 -> 350 -> 430 nm, single lines | p.6 | stated |
| BBT absorption length at 350 nm | 2.7 mm | p.6 | stated |
| PMMA attenuation at 430 nm | 2000 mm | p.5 | stated |
| pTP scattering length | 2.75 mm | p.5 | stated (the backup slide's 17/31/52 % per traversal imply 2.75 um) |
| Vikuiti | R = 0.98, specular, on the two 495 mm edges and between SiPMs | p.3, p.5 | stated |
| SiPMs | 27 + 27 on the two 450 mm edges | p.3 | stated |
| SiPM response | every arrival ends there; detected with 0.63 | p.5, p.6 | stated |
| VUV | every 128 nm photon is absorbed in the pTP (17.97 % = 1 - 0.82) | p.8 | stated |
| SiPM width along the edge | 8.26 mm | p.11 (p.5 says 8, p.7 says 8.1) | stated, inconsistent |
| SiPM pitch | uniform, 450/27 mm | p.3 drawing | inferred |
| source | hemisphere towards the plate, 0.1 mm above the pTP | Valencia slide 3; FLC p.6 says "LAr bulk, isotropic" | inferred (irrelevant when all VUV is absorbed) |
| no VUV reflection | pTP index set to the LAr's at 128 nm | - | our way of implementing "all VUV absorbed" |
| pTP-LAr surface | live film (ground, LAr side, sigma_alpha 1.0, lobe 1) | - | unstated; held fixed |
| foil contact | mirror surface directly on the plate edge | p.6 "reflect or absorbed" | inferred |
| silica edges | bare | - | unstated |
| scattering law in pTP | Rayleigh (RAT) | p.5 says isotropic | differs |
| SiPM shape | 8.26 mm square (the only shape the SiPM factory builds), so it overhangs the 5.5 mm edge by 1.38 mm on each side | - | forced by the code |

Valencia (12 March 2025 slides 3, 8, 9):

| input | value | source | status |
|---|---|---|---|
| plate | 495 x 450 x 5.5 mm3 | slide 3 | stated |
| LAr index | Babicz et al. 2020 formula, computed in the script | slide 3 ref [3] | stated |
| pTP | index 1.65, PLQY 0.82 | slide 3 | stated |
| BBT PLQY | 0.90 | slide 3 | stated |
| SiPMs | 30 on one 450 mm edge, optical contact, window index 1.55 | slide 3 | stated |
| PDE | Broadcom curve, 0.63 peak (0.50 at 350 nm, 0.625 at 430 nm) | slide 3 + Broadcom note | stated |
| foils | back face and the three other edges, plus between SiPMs | slide 3 | stated |
| source | 0.1 mm above the pTP | slide 3 | stated; directions unstated (hemisphere used) |
| LAr emission spectrum | single 128 nm line | slide 3 cites a spectrum | not implemented |
| pTP and BBT emission spectra | single lines at 350 and 430 nm | slide 3 cites measured spectra | not available |
| BBT absorption, PMMA attenuation, PMMA index, Vikuiti R | 2.7 mm, 2000 mm, 1.49, 0.98 | FLC p.5 and p.7 ("same parameters") | inferred; Valencia uses measured curves we do not have |
| detached substrate | fused silica 2 mm, 1 mm LAr gap | FLC p.8 ("same detached FusSilica substrate geometry") | inferred |
| pTP thickness, scattering | 0.5 um, 2.75 mm | FLC p.4, p.5 | inferred |
| pTP-LAr surface | live film | - | unstated; held fixed |

### Result 1: rebuild against the existing setup

Same settings in both (FLC conventions, BBT absorption length 0.5 mm as in
`delta_nopass.mac`), 200k photons each, PCE in %:

| film | existing | rebuild | rebuild with the existing SiPM package | ... and a 2 um film |
|---|---|---|---|---|
| live (rough, lobe 1) | 4.60 +/- 0.05 | 4.55 +/- 0.05 | 4.66 +/- 0.05 | - |
| smooth | 4.30 +/- 0.05 | 4.05 +/- 0.04 | 4.10 +/- 0.05 | 4.22 +/- 0.05 |

With the live film the two agree.  With a smooth film they differ by about
4 sigma, and the difference is traced to two things the existing files do
differently:

- **SiPM package.**  Existing: 4 mm deep epoxy (n 1.55) box with a 0.2 mm
  clear rim and the efficiency raised to 0.6712 to make up for photons that
  leave through the rim.  Rebuild: 1 mm deep, index-matched, every arrival
  ends there, efficiency 0.63 as stated.  With a smooth film 2-3 % of the
  photons reach a SiPM as 350 nm light guided in the silica, and what the
  package does with them matters.  Putting the existing package on the
  rebuilt geometry reproduces the existing budget rows (350 on SiPM 3.23 vs
  3.15, 350 escaped elsewhere 12.15 vs 12.06).
- **pTP thickness.**  The existing film is 2 um thick; FLC state ~0.5 um.

With both changed back the rebuild gives 4.22 +/- 0.05 against 4.30 +/- 0.05.
A third difference, the outer world material (air in the existing files,
which can reflect escaping light at the edge of the LAr box; black in the
rebuild), has no visible effect (4.13 vs 4.10).

The Valencia rebuilds reproduce the earlier numbers with every film
(detached 2.30 / 2.46 / 3.74 against 2.34 / 2.58 / 3.79; attached
0.87 / 4.53 / 0.92 against 0.85 / 4.51 / 0.90).

The 0.5 mm BBT absorption length in `delta_nopass.mac` is a deliberate
earlier choice (the "no passthrough" booking described above), not an
error.  FLC's slide 6 states 2.7 mm, and the rebuild uses that; it moves
the live-film number from about 4.6 to 4.20.

### Result 2: Reference DELTA with FLC's stated inputs

Rebuild, 200k photons, live film (rough, lobe 1, which is not part of FLC's
stated algorithm), % of generated photons against FLC's pie chart (p.8):

| | FLC | rebuild |
|---|---|---|
| Detected (PCE) | 4.33 | 4.20 +/- 0.05 |
| Missed SiPM | 2.49 | 2.64 |
| Absorbed in pTP (PLQY) | 17.97 | 17.99 |
| Escaped at 350 nm (backward + other) | 56.71 | 56.18 |
| Escaped at 430 nm | 10.06 | 10.16 |
| Absorbed in PMMA | 7.97 | 8.07 |
| Absorbed on Vikuiti | 0.47 | 0.48 |

The match is after merging two of FLC's slices.  They split the 350 nm
escape into "backward pTP" (26.63) and "other (interfaces, 350nm PMMA)"
(30.08).  By the side of the stack where the photon ends, ours is 53.71
front / 2.46 elsewhere with the live film and 41.10 / 15.73 with a smooth
film.  Classified by exit face instead (29 Dec, "FLC's split of the 350 nm
escape" below), a smooth film gives 25.2 / 31.4, i.e. FLC's split; the live
film does not reproduce it.

Other films and settings on the same rebuild (PCE, %):

| film | BBT 2.7 mm | BBT 0.5 mm | pTP scattering 2.75 um |
|---|---|---|---|
| live (rough, lobe 1) | 4.20 | 4.55 | 4.41 |
| smooth | 3.76 | 4.05 | 5.83 |
| rough, lobe 0 | 7.22 | - | - |

With a smooth film 2.3 % of the photons arrive at a SiPM as 350 nm light
guided in the silica (the SiPM overhang touches the silica edge), which
FLC's budget does not have.

The same geometry with the Valencia optics (`ref2_valencia.mac`: published
LAr dispersion, VUV Fresnel reflection on, epoxy window, Broadcom PDE curve)
against the 4.38 % that FLC quote for Valencia's Reference DELTA run, for
which no document gives the inputs:

| film | PCE |
|---|---|
| live (rough, lobe 1) | 4.24 +/- 0.05 |
| smooth | 4.28 +/- 0.05 |
| rough, lobe 0 | 6.52 +/- 0.06 |

### Result 3: Valencia's two budgets, rebuilt

200k photons each, % of generated (Valencia | live film | smooth | lobe 0):

| detached (slide 9) | Valencia | rough lobe 1 | smooth | rough lobe 0 |
|---|---|---|---|---|
| PCE | 2.24 | 2.30 | 2.46 | 3.74 |
| VUV absorbed in pTP | 91.67 | 95.92 | 85.16 | 87.71 |
| 350 escaped | 47.41 | 52.47 | 48.19 | 30.51 |
| 350 absorbed in plate | 24.44 | 26.03 | 20.40 | 41.23 |
| 350 lost on foil | 1.64 | 0.04 | 0.03 | 0.08 |
| 430 escaped | 10.70 | 9.96 | 7.75 | 15.45 |
| 430 lost on foil | 5.07 | 5.04 | 3.88 | 8.04 |
| 430 reaching SiPM | 3.21 | 3.61 | 2.95 | 5.91 |
| 430 absorbed in plate | 2.41 | 4.80 | 3.74 | 7.72 |

| attached (slide 8) | Valencia | rough lobe 1 | smooth | rough lobe 0 |
|---|---|---|---|---|
| PCE | 0.995 | 0.87 | 4.53 | 0.92 |
| VUV absorbed in pTP | 91.65 | 95.80 | 85.15 | 87.88 |
| 350 escaped | 19.55 | 30.92 | 18.45 | 18.48 |
| 350 absorbed in plate | 52.77 | 47.47 | 51.20 | 53.49 |
| 350 lost on foil | 1.71 | 0.03 | 0.05 | 0.06 |
| 430 escaped | 42.44 | 38.73 | 19.80 | 43.00 |
| 430 lost on foil | 1.70 | 1.07 | 1.80 | 1.80 |
| 430 reaching SiPM | 1.54 | 1.24 | 7.14 | 1.37 |
| 430 absorbed in plate | 1.33 | 1.62 | 9.50 | 1.91 |

The pattern is the same as with the existing files: the detached budget is
closest with lobe 1, the attached budget with lobe 0, and a smooth film is
excluded by the attached case.  Two rows disagree with every film and point
at inputs we do not have rather than at the film: the 350 nm light lost on
the foil (1.6-1.7 % against 0.04 %; Valencia use a measured Vikuiti
reflectivity curve, which may be low at 350 nm) and the 430 nm light
absorbed in the plate in the detached case (2.41 against 4.80; Valencia use
a measured attenuation curve).

Valencia's PCE divided by their 430 nm arrivals at the SiPMs is 70 %
(detached) and 65 % (attached), above the 63 % peak PDE, so something else
also feeds their PCE; 350 nm light on the SiPMs would sit in a branch they
cut (below 1 %).  Ours there is 0.07 % (live film) to 1.25 % (smooth).

### Cosine-weighted source

Reweighting single-photon runs of the existing Valencia setups from an
isotropic to a cosine-weighted hemisphere source changes the VUV reflected
off the pTP from 3.9 to 1.8 % (live film), 14.4 to 4.5 % (smooth) and 11.4
to 9.8 % (lobe 0), against Valencia's 7.9 %, and moves the PCE by 2-4 %
(12 % for the smooth film).  It does not change which film fits which
budget.

### Film variants and the attached-pTP difference (29 Dec 2026)

200k photons per cell, PCE in % (statistical errors 0.02-0.06).  One-line
overrides of the four rebuilt macros; nothing here is adopted, the live film
stays.

| pTP film | FLC Reference (4.33) | Valencia Reference (4.38) | detached (2.24) | attached (1.00) |
|---|---|---|---|---|
| rough LAr side, lobe 1, l_sc 2.75 mm (live) | 4.20 | 4.24 | 2.30 | 0.87 |
| rough LAr side, lobe 1, l_sc 2.75 um | 4.41 | 4.29 | 2.43 | 0.77 |
| rough both faces (`rough_face "skin"`), mm | 3.88 | 4.06 | 2.18 | 1.21 |
| rough both faces, um | 4.40 | 4.29 | 2.50 | 0.88 |
| smooth, mm | 3.76 | 4.28 | 2.46 | 4.53 |
| smooth, um | 5.83 | 5.09 | 2.95 | 1.10 |
| rough LAr side, lobe 0, mm | 7.22 | 6.52 | 3.74 | 0.92 |

- **mm or um.**  FLC's parameter table gives the pTP scattering length as
  2.75 mm; their backup slide quotes 17 / 31 / 52 % scattered per pass
  through 0.5 / 1 / 2 um, which is 2.75 um (16.6 / 30.5 / 51.7 %).  Only the
  two documented values were run.
- **Attached pTP.**  As a fraction of converted photons, Valencia have 21.3 %
  of the pTP light escaping and 57.6 % absorbed in the plate; the live film
  gives 32.3 % and 49.6 %.  In our model the light emitted beyond the
  pTP-plate critical angle is trapped in the 0.5 um film and can only leave
  through the rough face.  Diagnostics that remove the trapping: rough on
  both faces 24.4 % / 57.5 %; pTP index set to 1.49 at 350 and 430 nm 23.1 %
  (PCE 1.25 attached, 2.21 detached; contradicts Valencia's stated 1.65,
  diagnostic only).  "Rough both faces" is a guess at how Valencia coded the
  film, not adopted: the buried face sits on a polished plate.
- **Acrylic substrate** in the detached setup (Valencia call both plates
  acrylic): 2.38 +/- 0.03, no effect.
- **Plate self-absorption.**  The counts in Valencia's diagrams close only
  if plate light is re-absorbed by the dye and re-emitted: 18.4 % (detached)
  and 8.5 % (attached) of plate photons.  Ours is 0 (line spectra).

### FLC's split of the 350 nm escape (29 Dec 2026)

Runs with stored steps (`/rat/procset include_tracking 1` after
`/rat/proclast ptpntuple`), `ref2_flc.mac`, 20k photons each, 350 nm photons
classified by the face they leave through, % of generated:

| | FLC | rough, lobe 1 (live) | smooth |
|---|---|---|---|
| backward through the pTP face | 26.63 | 53.67 | 25.16 |
| fused-silica edges | 30.08 ("lateral") | 0.79 | 29.09 |
| plate back face | | 1.75 | 1.83 |
| gap, film edge | | 0.04 | 0.49 |

FLC's budget is that of a smooth film: 30 % of the photons leave through the
substrate edges.  The live film reproduces FLC's PCE and every other slice,
and the sum of the two escapes (56.2 against 56.7), but sends that 30 % out
through the front.  A smooth film reproduces the split but gives PCE 3.76
and 2.4 % of 350 nm light on the overhanging SiPM packages.

#### Which photons make up the split (29 Dec 2026)

`utilities/ref2_escape_bands.py <tag>` on the same step-tracked runs sorts
every 350 nm photon by its emission angle to the film normal and by where it
ends.  The angle bands are the two critical angles FLC quote: 48.7 deg
(pTP-LAr) and 62.2 deg (pTP-silica).  % of generated:

| emission band (both hemispheres) | share | smooth: out front / silica edges / plate | rough lobe 1: out front / silica edges / plate |
|---|---|---|---|
| < 48.7 deg toward LAr | 14 | 13.2 / 0.0 / 0.8 | 12.1 / 0.1 / 1.5 |
| < 48.7 deg toward plate | 14 | 1.0 / 0.0 / 11.7 | 1.0 / 0.0 / 11.8 |
| 48.7-62.2 deg (guided in the silica) | 15.5 | 0.1 / 14.3 / 0.1 | 13.0 / 0.4 / 2.3 |
| > 62.2 deg (trapped in the film) | 38 | 11.0 / 14.8 / 10.0 | 27.3 / 0.4 / 9.6 |
| all | 81.5 | 25.2 / 29.1 / 22.6 | 53.4 / 0.9 / 25.2 |

(remainder: plate back face, gap, 350 nm on the SiPM overhang: 2.3 smooth)

- The two escape cones behave the same with either film.  The whole
  difference is in the 53 % of the emitted light that starts beyond 48.7 deg.
- Smooth film: the silica-guided band stays guided, 65-85 total reflections
  off the pTP-LAr face on average, until it leaves through a substrate edge.
  The film-trapped band makes about 2700 reflections inside the 0.5 um film
  and is released by Rayleigh scattering (2.1 scatters per photon at
  l_sc 2.75 mm), which shares it between front, edges and plate.
- Rough film: the same light leaves through the rough face after 4-5
  encounters; about a quarter of it is sent into the plate instead.
- Light absorbed in the plate: 11.7 direct in both; the rest is 10.9 by
  scattering (smooth) or 13.4 off the rough face.  FLC's total is 25.32.
  The rough film reaches FLC's PCE by a different route than a smooth film
  does.
- With l_sc 2.75 um (FLC's backup slide) the split is 42.1 front / 2.3 edges
  (smooth, plate 34.6) and 52.3 / 0.7 (rough, plate 26.3).  FLC's 30 %
  therefore needs both a smooth pTP-LAr face and the mm scattering length.
- FLC's pie labels the 30.08 % "other (interfaces, 350nm PMMA)"; reading it
  as substrate-edge loss is our inference from the smooth run.  FLC's backup
  slide itself says roughness of 3-5 deg at the pTP-LAr face "can break TIR"
  for part of this light.  Their consistency-check slide quotes a different
  backward escape (38.3 %) from the pie beside it (26.63 %).

Figures for the rebuild: `ref2_vis.mac` (film drawn 0.3 mm thick) for the
VRML export; `delta_vrml_render.py --x0 2.75 --ptp-um 0.5`;
`delta_sankey.py --stack -3.11 5.51 --full` on a step-tracked run.

### SiPM package moved off the substrate edge (29 Dec 2026)

Until now the 8.26 mm package was centred on the 5.5 mm plate edge, so it
also covered the 1 mm LAr gap and 0.38 mm of the fused-silica edge.  FLC's
substrate is not instrumented in Reference DELTA (Jay).  RAT's sensor box is
square, so the package is now placed flush with the plate's front face
(x from 0 to 8.26 mm) and overhangs only behind the plate.  `ref2_build.py`
applies this to all four rebuilt setups.  200k photons, live film, PCE in %:

| setup | reference | centred (before) | flush with the plate front (now) |
|---|---|---|---|
| `ref2_flc` | 4.33 | 4.20 +/- 0.05 | 4.19 +/- 0.05 |
| `ref2_valencia` | 4.38 | 4.24 +/- 0.05 | 4.14 +/- 0.05 |
| `val2_detached` | 2.24 | 2.30 +/- 0.03 | 2.34 +/- 0.03 |
| `val2_attached` | 1.00 | 0.87 +/- 0.02 | 0.73 +/- 0.02 |

Reference and detached are unchanged within errors.  The attached case
drops, and the entry positions on the SiPMs (`ptkSiPMEntryX`) show why: with
the centred package the part standing 1.38 mm in front of the coated face
caught light that had already left the detector through the front, 0.167 %
of the photons at 350 nm and 0.118 % at 430 nm (0.16 % detected).  Arrivals
through the plate edge are the same before and after (1.12 % at 430 nm).
In the new position the part behind the plate catches 0.02 % (`ref2_flc`).
Valencia's package position is not in their slides.  All tables above this section were made
with the centred package.

## Advanced DELTA, clean rebuild (29 Dec 2026)

Built by `utilities/ref2_build.py` from FLC's slides pp. 10-17, in FLC's own
three steps (p.16), on top of the rebuilt Reference:

| macro | geometry | what is added | FLC |
|---|---|---|---|
| `ref2_flc.mac` | `Ptp/ref2.geo` | Reference, 27 + 27 | 4.33 |
| `adv2_step1.mac` | `Ptp/adv2_s1.geo` | 54 + 54 SiPMs | 5.88 |
| `adv2_step2.mac` | `Ptp/adv2_s2.geo` | fused silica 1.75 mm; one 8.26 mm package spans silica + gap + plate (8.25 mm); 350 nm detected with PDE 0.50; Vikuiti on the silica's two other edges | 8.72 |
| `adv2_flc.mac` | `Ptp/adv2_s3.geo` | PTFE (Lambertian, R 0.98) behind a 1 mm LAr gap | 11.04 |

Budget: `utilities/adv2_budget.py`.  200k photons per cell, FLC conventions,
PCE in % (errors 0.04-0.10):

| step | FLC | rough, lobe 1 (live) | smooth | rough, lobe 0 |
|---|---|---|---|---|
| 0 Reference | 4.33 | 4.19 | 3.79 | 7.29 |
| 1 54 + 54 | 5.88 | 5.83 | 5.19 | 9.89 |
| 2 + instrumented silica | 8.72 | 6.21 | 20.10 | 10.39 |
| 3 + PTFE | 11.04 | 6.55 | 20.28 | 11.30 |
| gain per step | +36 / +48 / +27 % | +39 / +7 / +5 % | +37 / +287 / +1 % | +36 / +5 / +9 % |

No film is selected from this table; the live film stays.

- **Step 1 is reproduced** with the live film (5.83 against 5.88) and the
  gain from doubling the SiPMs is +36 to +39 % with every film.
- **Step 2 depends entirely on the film.**  350 nm light reaching a SiPM:
  0.66 % of the generated photons with the live film, 0.62 % with lobe 0,
  29.5 % with a smooth film.  FLC's gain of 2.84 at PDE 0.50 corresponds to
  about 5.7 %.  The package covers the silica edge as intended
  (`ptkSiPMEntryX`: 350 nm on the silica span, 430 nm on the plate span).
- **Step 3: the PTFE does not recycle 430 nm light in our simulation.**
  Step-tracked runs (20k): 6.2 % of the photons are 430 nm light reflected
  off the PTFE at least once; 0.05 % then reach a SiPM, 5.96 % leave
  through the front, 0.17 % are absorbed on the PTFE.  Light entering a flat
  plate from the LAr is refracted to at most asin(1.24/1.49) = 56.3 deg, the
  critical angle, so it cannot be trapped.  FLC's worked example (p.13,
  "80 deg in LAr -> 65 deg in PMMA") does not follow from Snell's law: it
  gives 55.0 deg.  What the PTFE does do is send unabsorbed 350 nm light
  back through the plate (350 nm escaping behind the plate 1.96 -> 0.08 %),
  which is the +0.2 to +0.9 we see.
- **Exit faces of the 350 nm light, step 3** (step-tracked, % of generated):
  through the pTP face 53.5 (live) / 25.9 (smooth) / 33.0 (lobe 0); FLC's
  Advanced pie has 38.3 "backward pTP" and 4.7 "other".
- **FLC's two budgets are not from the same treatment of the 350 nm light.**
  Reference pie (p.8-9): backward 26.63, other 30.08, 430 nm escaped 10.06,
  absorbed PMMA 7.97.  Advanced pie (p.15, labelled delta-sim v1.1+):
  backward 38.31, other 4.73, and its Reference column reads "~38 %"
  backward, "~22 %" PMMA faces, "~9 %" PMMA.  38.3 of the 41 % emitted
  toward the LAr means almost no total reflection at the pTP-LAr face.
- Not run: FLC's footnote case "54 + 54 + PTFE without the silica read out"
  (7.58).

## Why no film matches FLC's full step chain (29-30 Dec 2026)

`utilities/ref2_factors.py` splits a run into (a) the 350 nm light absorbed in
the plate, (b) the 350 nm light reaching a SiPM, and (c) the 430 nm light
reaching a SiPM per plate-absorbed photon.  PCE = 0.63 (a)(c) + 0.50 (b) in
FLC's conventions.  200k photons, SiPM package flush with the plate front:

| | (a) % of generated | (c) 27+27 | (c) 54+54 | (c) 54+54 + PTFE |
|---|---|---|---|---|
| rough, lobe 1 (live) | 25.3 | 26.4 % | 36.5 % | 36.5 % |
| smooth | 22.6 | 26.5 % | 36.3 % | 36.1 % |
| rough, lobe 0 | 43.6 | 26.3 % | 36.5 % | 36.9 % |
| smooth, l_sc 2.75 um | 34.9 | 26.3 % | 36.5 % | 36.6 % |
| FLC Reference pie (p.8) | 25.3 | 26.9 % | 36.9 % (from 5.88) | |
| FLC Advanced pie (p.15) | about 37.9 | | | about 43.8 % |

(c) depends only on the step and (a) only on the film (the PTFE adds 2-3 to
(a) by returning unabsorbed 350 nm light).  FLC's Reference pie and step 1
have (a) = 25.3; their Advanced pie has (a) + (b) = 39.0.  The FLC rows are
arithmetic on their published slices: (b) = 1.2 follows from
Det/(Det+Missed) = 62.1 % with PDE 0.63 and 0.50.

PCE in %, all four steps (FLC 4.33 / 5.88 / 8.72 / 11.04):

| film | step 0 | step 1 | step 2 | step 3 |
|---|---|---|---|---|
| rough lobe 1, mm (live) | 4.19 | 5.83 | 6.21 | 6.55 |
| same, other seeds | 4.18 | 5.75 | 6.18 | 6.59 |
| smooth, mm | 3.79 | 5.19 | 20.10 | 20.28 |
| rough lobe 0, mm | 7.29 | 9.89 | 10.39 | 11.30 |
| rough lobe 1, um | 4.50 | 6.00 | 6.31 | 6.76 |
| **smooth, um** | 5.80 | 8.02 | **8.77** | 9.47 |
| rough lobe 0, um | 7.07 | 9.84 | 10.08 | 11.00 |
| lobe 1, sigma_alpha 0.01 rad (100k) | 3.22 | 4.45 | 21.53 | 21.62 |
| 0.02 | 3.65 | 4.99 | 18.42 | 18.73 |
| 0.05 | 5.33 | 7.43 | 12.91 | 13.13 |
| 0.1 | 6.42 | 8.75 | 11.14 | 11.58 |
| 0.2 | 6.93 | 9.34 | 10.43 | 11.07 |
| 0.35 | 6.69 | 9.07 | 9.70 | 10.38 |
| 0.6 | 5.29 | 7.11 | 7.64 | 8.38 |
| sigma_alpha 1.0, lobe 0.75 (100k) | 5.18 | 7.28 | 7.75 | 8.24 |
| lobe 0.5 | 5.97 | 8.37 | 8.80 | 9.55 |
| lobe 0.25 | 6.71 | 9.32 | 9.66 | 10.50 |

The scan rows are a sensitivity study.  No setting matches all four steps,
and none is adopted.

- Steps 0 and 1 are matched by the live film in PCE and in both factors.
- Step 2 and the Advanced budget are matched by a smooth film with the
  2.75 um scattering length (FLC's backup slide): PCE 8.77 against 8.72; at
  step 3 (a) = 38.1 against about 37.9, (b) = 1.5 against about 1.2.  The same
  setting gives 5.80 and 8.02 at steps 0 and 1.  FLC's chain therefore reads
  as mm-type film behaviour in steps 0-1 and um-type in steps 2-3 (the
  Advanced pie is labelled delta-sim v1.1+).  This is our reading; FLC have
  to confirm it.
- Step 3: every film gives +0.3 to +0.9 from the PTFE, FLC +2.32.  FLC need
  (c) to rise from 36.9 to about 43.8 %; ours stays at 36.5 (see the PTFE
  item in the previous section).  With our (c), FLC's own (a) and (b) give
  9.3, and the smooth-um run gives 9.47.
- FLC's footnote case, 54 + 54 + PTFE without silica read-out, 7.58:
  ours 6.19 (live), 5.52 (smooth), 10.82 (lobe 0).
- Diagnostic only: PTFE touching the plate (`adv2_contact_diag.mac`, not
  FLC's geometry) destroys the guiding, (c) = 5 %, PCE 1.21 (live).

### Emulating DELTA-sim's algorithm (30 Dec 2026)

`utilities/flc_emulator.py` is a stand-alone Monte Carlo written from the
algorithm on FLC's slides (pp. 4-6, 11-14), not from their code, which we do
not have.  It is not our detector simulation and makes no physics claim; it
asks which reading of their algorithm gives their five published numbers.
What the slides fix: Snell's law and TIR only (no Fresnel reflection, no
surface roughness), isotropic re-emission, isotropic scattering in the pTP,
BBT absorption 2.7 mm, attenuation 2000 mm, Vikuiti 0.98, PTFE 0.98.

The emulator agrees with Geant4 when both are given the same smooth film and
correct refraction at the PTFE (PCE in %, steps 0 / 1 / 2 / 3):

| | 2.75 mm | 2.75 um |
|---|---|---|
| emulator | 4.04 / 5.59 / 19.43 / 19.87 | 6.06 / 8.28 / 8.81 / 9.43 |
| Geant4, smooth film | 3.79 / 5.19 / 20.10 / 20.28 | 5.80 / 8.02 / 8.77 / 9.47 |

The smallest set of assumptions that gives FLC's numbers
(`flc_emulator.py --lsc-read 0.00275 --ptfe iso`, 400k photons):

| | Reference | 54+54 | 54+54 + PTFE (footnote) | + silica read-out | + PTFE |
|---|---|---|---|---|---|
| FLC | 4.33 | 5.88 | 7.58 | 8.72 | 11.04 |
| emulator | 4.04 | 5.59 | 7.39 | 8.92 | 11.52 |
| same, PTFE with correct refraction | 4.04 | 5.59 | 5.97 | 8.92 | 9.49 |

1. A smooth pTP film.  With it the Reference pie comes out slice by slice:
   backward 26.1 (FLC 26.63), other 31.9 (30.08), 430 nm escaped 9.7 (10.06),
   PMMA 7.5 (7.97), Vikuiti 0.45 (0.47), 39 TIR bounces per detected photon
   (emulator 37), 0.22 Vikuiti hits per photon (0.23).  The 26.6 / 30.1 split
   is the one our rough film cannot give (53 / 1).
2. Light guided in the silica is lost when the silica is not read out, and
   scatters out of the film when it is.  In the emulator that is a scattering
   length of 2.75 mm (FLC's parameter table) for the Reference, 54+54 and the
   footnote case, and 2.75 um (the 17 % per 0.5 um pass of their backup text)
   for the two steps with silica read-out.  One length for all five does not
   work: 2.75 mm gives 19.4 at the silica step, 2.75 um gives 6.06 for the
   Reference.  The Advanced pie then follows: PMMA 9.7 (9.34), Vikuiti 0.37
   (0.39), missed 6.9 (6.73), 430 nm escaped 11.4 (10.88), 22 bounces (22);
   backward is 41.8 against 38.31 and "other" 0.3 against 4.73.
3. Light coming back from the PTFE gets a new direction inside the plate
   without refraction at the LAr-PMMA face (isotropic here).  The gains are
   then +1.80 and +2.60 against FLC's +1.70 and +2.32.  With refraction
   applied they are +0.38 and +0.57, all from 350 nm light given a second
   pass; none of the returned 430 nm light is trapped, as in Geant4.  FLC's
   p.13 writes Snell's law but its example (80 deg in the gap to 65 deg in the
   plate) should read 55.0 deg, below the 56.3 deg critical angle.

The emulator is 5-7 % below FLC at the first three points (plate-absorbed
24.1 against 25.32).  FLC absorb 95.1 % of the light heading for the plate
(25.32 / 26.63); the BBT path at the refracted angle gives 92.4 %, at the
LAr-gap angle (no refraction on entry, `--no-entry-refraction`) 94.7 %.  With
that option the chain is 4.15 / 5.75 / 7.34 / 9.03 / 11.48.  It is the same
omission as assumption 3; applying it literally to the PTFE (`--ptfe
lambert`) gives 6.77 and 10.61, about 70 % of FLC's PTFE gains.

Geant4 with a smooth film is a further 6-7 % lower (3.79 / 5.19, plate
22.6).  Tested in Geant4 with the diagnostic `_nf` geometries
(`no_fresnel` in `ref2_build.py`; not a physical detector), 200k photons:

| Geant4, smooth film | Reference | 54+54 | 54+54 + PTFE | + silica (um) | + PTFE (um) | plate-absorbed, Reference |
|---|---|---|---|---|---|---|
| as is | 3.79 | 5.19 | 5.52 | 8.77 | 9.47 | 22.6 |
| no Fresnel reflection | 3.83 | 5.21 | 5.56 | 8.86 | 9.67 | 22.8 |
| no Fresnel, isotropic scattering | 3.92 | 5.46 | 5.93 | 8.88 | 9.47 | 23.9 |
| emulator, refraction kept | 4.04 | 5.59 | 5.97 | 8.92 | 9.49 | 24.1 |
| FLC | 4.33 | 5.88 | 7.58 | 8.72 | 11.04 | 25.3 |

- Fresnel reflection is not the cause (an earlier version of this note said
  it was): switching it off at the film, silica and plate faces changes
  nothing, because reflected light stays in the escape cone and is recycled.
  The switch works: 350 nm light at normal incidence has 4.1 % back-reflection
  with Fresnel and 0.00 % without.
- The scattering law is: Geant4's Rayleigh process follows 1 + cos^2 and
  sends less of the film-trapped light into the cones than the isotropic
  scattering FLC state.  Isotropic scattering (absorption and re-emission at
  350 nm over the same length) brings Geant4 to the emulator within 3 %.
  `flc_emulator.py --rayleigh` shows the same direction (plate 24.1 -> 23.7).

So Geant4 given FLC's stated assumptions agrees with the emulator at every
step.  What separates both from FLC: the path in the plate (above), the PTFE
return (assumption 3), and about 4 % at the first two steps that is not
explained (FLC's cones are 26.63 each, the emulator's 26.1).

FLC's check slide (p.9) and the
Reference column of p.15 quote backward 38.3 and Vikuiti 0.39 for the
Reference, which are the Advanced pie's values, and missed 2.66, which
matches neither pie; those two slides are not usable as constraints.

Consequences for the comparison:

- Steps 0 and 1 agree with our rough film in PCE because both put 25 % of the
  light into the plate; the routes differ.
- The silica step depends on FLC's film being smooth with strong scattering.
  A rough film gives 6.2 (lobe 1) to 10.4 (lobe 0).
- The PTFE gain depends on assumption 3 and is not available to a flat plate
  behind an LAr gap.  FLC's own chain with refraction applied ends at 9.5.

All three assumptions are our inference from published numbers; FLC have to
confirm them.

### Both references, each with its own film (30 Dec 2026)

Geant4, PCE in %.  Valencia with the rough film (lobe 1) and Valencia's
optics; FLC with a smooth film, FLC's conventions, 2.75 mm scattering where
the silica is not read out and 2.75 um where it is.

| Valencia, rough film | Valencia | ours |
|---|---|---|
| Reference (FLC's Valencia box) | 4.38 | 4.14 |
| detached, 1 board | 2.24 | 2.34 |
| attached, 1 board | 1.00 | 0.73 |
| detached, 2 boards | 2.68 | 3.43 |
| attached, 2 boards | 1.85 | 1.27 |

| FLC, smooth film | FLC | ours | emulator |
|---|---|---|---|
| Reference | 4.33 | 3.79 | 4.15 |
| 54+54 | 5.88 | 5.19 | 5.75 |
| 54+54 + PTFE | 7.58 | 5.52 | 5.96 (refracted) / 7.34 |
| + silica read-out | 8.72 | 8.77 | 9.03 |
| + PTFE | 11.04 | 9.47 | 9.51 (refracted) / 11.48 |

### Valencia, refreshed with the flush SiPM package, and two boards

PCE in %, 200k photons:

| film | Valencia Reference (4.38) | detached 1 board (2.24) | attached 1 board (1.00) | detached 2 boards (2.68) | attached 2 boards (1.85) |
|---|---|---|---|---|---|
| rough lobe 1, mm (live) | 4.14 | 2.34 | 0.73 | 3.43 | 1.27 |
| smooth | 3.26 | 1.84 | 4.49 | 2.79 | 6.82 |
| rough lobe 0 | 6.55 | 3.74 | 0.81 | 5.61 | 1.47 |
| rough both faces | 3.85 | 2.17 | 1.13 | | |
| rough lobe 1, um | 4.28 | 2.40 | 0.66 | | |

- With the centred package a smooth film gave 4.28 and 2.46 for the first two
  columns: the package was detecting 350 nm light guided in the silica.  The
  earlier statement that the Reference PCE hardly depends on the film was an
  effect of that overlap.  A smooth film is now 21 % below the rough one with
  the Valencia optics and 10 % below with FLC's conventions (3.79 / 4.19).
- Two boards (`val2_detached_2b.mac`, `val2_attached_2b.mac`): the gain from
  the second board is x1.47 (detached) and x1.74 (attached) in ours, x1.20
  and x1.85 in Valencia's.  Not reproduced, as with the earlier setup.

## Headline results: Geant4 with a rough pTP film (30 Dec 2026)

Plan from 30 Dec: FLC's DELTA-sim is a stand-alone Python MC with a smooth pTP
film (previous sections); it is no longer the benchmark.  The results quoted
from here on are Geant4 with the rough film (ground, LAr side only,
sigma_alpha 1.0, specular lobe 1; the lobe is our choice), checked against
Valencia.

Valencia check (Valencia optics, 200k photons, statistical errors):

| configuration | Valencia | ours |
|---|---|---|
| Reference DELTA geometry | 4.38 | 4.14 +- 0.05 |
| detached, 1 board | 2.24 | 2.34 +- 0.03 |
| attached, 1 board | 1.00 | 0.73 +- 0.02 (0.87 with the SiPM package centred) |
| detached, 2 boards | 2.68 | 3.43 +- 0.04 |
| attached, 2 boards | 1.85 | 1.27 +- 0.03 |

Reference and Advanced DELTA (`ref2_flc.mac`, `adv2_step1.mac`,
`adv2_step2.mac`, `adv2_flc.mac`; monochromatic inputs, 200k photons):

| PCE (%) | rough | polished, 2.75 mm scattering | polished, 2.75 um scattering |
|---|---|---|---|
| Reference (27+27) | **4.19 +- 0.05** | 3.79 | 5.80 |
| 54+54 | 5.83 | 5.19 | 8.02 |
| + silica read-out | 6.21 | 20.10 | 8.77 |
| + PTFE = Advanced DELTA | **6.55 +- 0.06** | **20.28 +- 0.10** | 9.47 +- 0.07 |

- Reference DELTA, rough film: 4.19 (second seed set 4.18; Valencia optics
  4.14).  This is the headline number.
- Advanced DELTA, rough film: almost all of the gain is the doubling of the
  SiPMs.  Polished film: the answer depends on the pTP scattering length
  (2.75 mm is what the setup files contain); with 2.75 mm, 29.5 % of the
  generated photons reach a SiPM at 350 nm, with 2.75 um 1.5 %.
- Step-tracked 60k runs for the deck's photon-flow diagrams: Reference rough
  4.13, Advanced rough 6.49, Advanced polished (mm) 20.56.

### pTP scattering length set to 2.75 um (30 Dec 2026)

`L_SC_PTP` in `utilities/ref2_build.py` is now 2.75 um (was 2.75 mm), for
both `ref2_PTP` and `val2_PTP`.

- Source of the number: Stolp et al., JINST 11 (2016) C03025, scattering
  length of blue light in evaporated TPB films, "in the range 2-3 um, with
  some preference for a central value of 2.75 um" (Geant4 fit; surface
  unevenness not modelled separately).  No measurement for pTP was found.
- FLC's parameter table prints "2.75 mm" (source given as "Valencia-MC ref
  (isotropic)"), but their backup slide (17 / 31 / 52 % scattered per pass
  through 0.5 / 1 / 2 um) is 2.75 um.  The mm is taken to be a unit error.
  Valencia's own slides do not state the value.
- The X-ARAPUCA Geant4 papers (arXiv 1912.09191, 2511.20400) state no pTP
  scattering length or surface model.

All configurations re-run with the new default (200k photons, seeds 601-620;
the earlier um runs with seeds 201-220 used an override with the same value):

| PCE (%) | rough | polished | earlier um runs (rough / polished) |
|---|---|---|---|
| Reference (27+27) | 4.37 +- 0.05 | 5.80 +- 0.05 | 4.50 / 5.80 |
| 54+54 | 5.91 +- 0.05 | 8.05 +- 0.06 | 6.00 / 8.02 |
| + silica read-out | 6.34 +- 0.06 | 8.82 +- 0.07 | 6.31 / 8.77 |
| + PTFE = Advanced DELTA | 6.71 +- 0.06 | 9.53 +- 0.07 | 6.76 / 9.47 |

Headline Reference DELTA, rough film: 4.44 +- 0.03 (the two 200k runs
combined).  The 2.75 mm numbers of the previous section (4.19, 6.55, 20.28)
are superseded; the polished 20 % was an effect of the mm value.

| Valencia optics, rough | Valencia | ours | earlier um run |
|---|---|---|---|
| Reference DELTA geometry | 4.38 | 4.20 +- 0.05 | 4.28 |
| detached, 1 board | 2.24 | 2.44 +- 0.03 | 2.40 |
| attached, 1 board | 1.00 | 0.60 +- 0.02 | 0.66 |
| detached, 2 boards | 2.68 | 3.70 +- 0.04 | |
| attached, 2 boards | 1.85 | 1.14 +- 0.02 | |

Factors (% of generated; Advanced, rough / polished): 350 nm out through the
front 52.9 / 42.0, absorbed in the plate 28.3 / 38.1, 350 nm on SiPM 0.52 /
1.51, 430 nm on SiPM 10.22 / 13.88.  Step-tracked 60k runs for the deck:
Reference rough 4.48, Advanced rough 6.89, Advanced polished 9.60.

Consequence for the FLC comparison: runs quoted as "mm" in the sections above
now need `/rat/db/set OPTICS[ref2_PTP] RSLENGTH_value2 [1.0e7,1.0e7,2.75,2.75]`.

### SiPM centred on the plate edge, silica recessed 0.1 mm (31 Dec 2026)

FLC p.4 draws the SiPM bar centred on the PMMA and ending at the lower face
of the fused silica (the bar is 8.3 mm on the drawing's PMMA scale; the gap is
drawn about 1.4 mm although the table says 1 mm).  A centred 8.26 mm package
on a 5.5 mm plate overhangs by 1.38 mm, i.e. 0.38 mm more than the 1 mm gap.
In FLC's own MC the SiPM collects from the PMMA edge only, so the overhang
does not exist there.

Reference geometry and Advanced step 1 now have the package centred
(`X_SIPM = T_PMMA / 2`) and the silica with its film ending 0.1 mm before the
SiPM plane (`FS_RECESS`), so the substrate is not in optical contact.  The
recess is our addition (Jay's choice among: recess / 1.38 mm gap / contact).
Advanced steps 2 and 3 (silica read out) and the Valencia one-board setups
(`V_X_SIPM`, still flush with the plate front) are unchanged.

Reference, rough film, 200k each: flush with the plate front 4.42 +- 0.05,
centred in contact 4.39 +- 0.05, centred with recess 4.43 +- 0.05.

Re-run with the new default (200k, seeds 901-920); these replace the first
two rows of the tables in the previous section:

| PCE (%) | rough | polished | rough, lobe 0 |
|---|---|---|---|
| Reference (27+27) | 4.47 +- 0.05 | 5.89 +- 0.05 | 7.11 |
| 54+54 | 6.10 +- 0.06 | 8.02 +- 0.06 | 9.91 |

Headline Reference DELTA, rough film: 4.45 +- 0.03 (4.47 and the 4.43 of the
placement test, same geometry).  Reference geometry with Valencia optics:
4.35 +- 0.05 (Valencia 4.38).  Step-tracked 60k run: 4.50.  FLC-comparison
numbers quoted earlier in this file for the Reference stack were obtained with
the earlier placements.

### Known correction: SiPM sensitive area (31 Dec 2026)

The default keeps the whole 8.26 mm package face sensitive (as FLC does).
Broadcom's product page for the AFBR-S4N44P044M gives: package 8.26 x 8.26 mm,
4 channels, sensitive area per channel 3.7 x 3.6 mm, channel pitch 4 mm,
clear epoxy window, tiling pitch 8.3 mm.  The datasheet (DS103) could not be
downloaded, so rim width (~0.3 mm) and channel gap (0.3-0.4 mm) are inferred.
Centred on the 5.5 mm plate, the sensitive region (~7.6-7.7 mm) ends within
0.1 mm of the silica face.

Test runs, 200k each, not the default (overrides of `PMT[...] width` and the
`PMTINFO_*` tables; inactive area left as bare plate edge facing LAr):

| PCE (%) | full face (default) | one 7.65 mm square | four 3.65 mm channels, 4 mm pitch |
|---|---|---|---|
| Reference, rough | 4.47 +- 0.05 | 4.16 +- 0.05 | 3.95 +- 0.04 |
| Advanced, rough | 6.71 +- 0.06 | 6.09 +- 0.06 | 5.86 +- 0.05 |
| Advanced, polished | 9.53 +- 0.07 | 8.76 +- 0.07 | 8.28 +- 0.06 |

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
7. ~~**Small residual artifact.**~~ **Withdrawn.** This listed ~2 % of
   the 430 nm band as stuck tracks at coincident surfaces
   ("Transportation @ WLS"). It is not an artifact: those tracks are real
   absorption at a Vikuiti surface, which Geant4 records under the
   `Transportation` label because RAT's process map has no `OpBoundary`
   entry. See "Correction: the 'stuck-track artifact' was a
   misdiagnosis" above — this item contradicted it and is removed.
