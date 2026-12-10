////////////////////////////////////////////////////////////////////////
// Advanced DELTA geometry.
// FLC slides "DELTA-Simu_Advanced-Delta-1", slides 10-15.  Target
// PCE = 11.04 % (vs 4.33 % for Reference DELTA).
//
// ratdb/Ptp/delta.geo (Reference DELTA) is deliberately left untouched
// so both configurations stay runnable; this file is selected with
//   /rat/db/set DETECTOR geo_file "Ptp/advanced.geo"
//
// Stack along x (plate normal).  PMMA stays centred at x = 0 so the
// Reference and Advanced coordinates are directly comparable:
//
//   genVol     [-5.6010, -5.6000]   0.1 mm above the pTP, LAr
//   pTP          -5.500 .. -5.498   2 um, on the FusSilica outer face
//   FusSilica    -5.500 .. -3.750   1.75 mm  (Reference: 2.00 mm)
//   front gap    -3.750 .. -2.750   1 mm LAr, optical decoupling
//   PMMA/BBT     -2.750 .. +2.750   5.5 mm, 495 x 450 mm^2
//   back gap     +2.750 .. +3.750   1 mm LAr                   <- NEW
//   PTFE         +3.750 .. +5.750   2 mm, R = 0.98 Lambertian  <- NEW
//
// The front and back LAr gaps are not separate volumes: they are the
// LAr of the mother (inner_surface), exactly as in Reference.
//
// SiPMs: 54 per z-edge (Reference 27), centred at x = -1.3750 so the
// 8.26 mm package spans FusSilica + front gap + PMMA = 8.25 mm.  One
// row therefore reads BOTH the 430 nm light in the PMMA and the 350 nm
// light TIR-guided in the fused silica.
//
// No Vikuiti strips on the z-edges: 54 x 8.26 = 446.04 mm of the
// 450 mm edge is SiPM, leaving 0.073 mm gaps.  See advanced_layout.py.
////////////////////////////////////////////////////////////////////////

{
name: "GEO",
index: "world",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "",
type: "box",
size: [700.0, 700.0, 700.0], // mm, half-length
material: "air",
invisible: 1,
}

{
name: "GEO",
index: "inner_surface",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "world",
type: "box",
size: [600.0, 600.0, 600.0],
position: [0.0, 0.0, 0.0],
material: "LAr_delta",
color: [0.42, 0.47, 0.57, 0.1],
drawstyle: "solid",
}

// Fused-silica substrate, THINNED 2.0 -> 1.75 mm, and now doubling as
// the 350 nm TIR waveguide: n = 1.46 against LAr 1.24 gives
// theta_c = 58.1 deg, so 350 nm light from the pTP that enters the
// silica steeply stays in it until it reaches a z-edge SiPM.
{
name: "GEO",
index: "substrate",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [0.875, 225.0, 247.5],
position: [-4.625, 0.0, 0.0],
material: "FusedSilica_delta",
color: [0.7, 0.7, 0.8, 0.2],
drawstyle: "solid",
}

// pTP coating, 2 um, flush with the LAr-facing surface of the substrate.
// position is LOCAL to the mother (substrate) and box_* are HALF-lengths:
// local x = -(0.875 - 0.001) puts the film on the outer face.
{
name: "GEO",
index: "PTP",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "substrate",
type: "PTPCoating",
box_length: 0.001,
box_width: 225.0,
box_thickness: 247.5,
position: [-0.874, 0.0, 0.0],
coating_material: "PTP_delta",
material: "PTP_delta",
// Surface finish: GROUND on the FREE face only -- the film is rough
// where it grew against vacuum/LAr; the buried face conforms to the
// polished fused-silica substrate and is smooth (Jay, 2026-12-10).
//
// NO TUNED PARAMETER HERE.  Both numbers below are Geant4's own:
//   sigma_alpha 1.0 rad  = the G4OpticalSurface constructor default for
//     a unified surface (the 'value' argument defaults to 1.0 and the
//     unified branch assigns it to sigma_alpha -- G4OpticalSurface.cc).
//     It smears the facet normal used for the Fresnel/TIR decision
//     (G4OpBoundaryProcess.cc:1087), i.e. it FRUSTRATES TIR, which is
//     exactly the rough-film behaviour the DELTA design is built around.
//   specular_lobe 1.0    = the UNIFIED model's own specification of a
//     ground dielectric (reflection specular about the micro-facet).
//     Omitting it leaves Geant4's degenerate Lambertian fallback, which
//     overshoots both references by 57-73 %.
// This combination reproduces FLC (-1.5 %) and Valencia (-3.2 %).
// Geant4 facts (G4OpticalSurface.cc / G4OpBoundaryProcess.cc): the
// reflection-type constants default to 0, so a unified/ground surface
// with no property table makes EVERY reflection Lambertian and ignores
// sigma_alpha entirely.  That is what "ground" means without further
// input, and per policy we do not tune surface parameters to match a
// benchmark.  specular_lobe / specular_spike / backscatter /
// sigma_alpha remain available as GEO fields for SENSITIVITY STUDIES
// (see the sigma_alpha scan in DELTA_README.md), not as defaults.
// The FLC-benchmark macros override finish to "polished" at run time.
finish: "ground",
rough_face: "outer",  // free (LAr) face rough, buried face polished -- Jay 2026-12-10
specular_lobe: 1.0,
model: "unified",
polish: 1.0,        // INERT under model "unified" -- Geant4 reads
                    // `polish` only for glisur and `sigma_alpha` only for
                    // unified (G4OpBoundaryProcess::GetFacetNormal).  Changing
                    // this number here does NOTHING; use sigma_alpha.
surfaceType: "dielectric_dielectric",
sigma_alpha: 1.0,
coating_color: [1.0, 0.8, 0.0, 0.5],
drawstyle: "solid",
}

// WLS-2: PMMA + BBT plate, 495 x 450 x 5.5 mm^3, TIR waveguide.
// Unchanged from Reference DELTA.
{
name: "GEO",
index: "WLS",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [2.75, 225.0, 247.5],
position: [0.0, 0.0, 0.0],
material: "PMMA_BBT",
color: [0.4, 0.4, 1.0, 0.2],
drawstyle: "solid",
}

// PTFE back-reflector, 2 mm, behind a 1 mm LAr gap on the PMMA bottom
// face.  R = 0.98 Lambertian (see OPTICS[PTFE_delta] in advanced.ratdb).
//
// What it buys: a 430 nm photon below theta_c = 56.3 deg leaves the
// PMMA bottom face and would be lost.  Instead it crosses the gap, is
// diffusely reflected at a random angle, and re-enters the PMMA; if the
// new angle exceeds theta_c it is TIR-trapped and reaches a SiPM.  It
// does NOT recycle 350 nm light -- BBT absorbs that within 2.7 mm of
// PMMA before it can get here.
{
name: "GEO",
index: "ptfe_back",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [1.0, 225.0, 247.5],
position: [4.75, 0.0, 0.0],
material: "PTFE_delta",
surface: "PTFE_delta",
color: [0.95, 0.95, 0.9, 0.4],
drawstyle: "solid",
}

// Photon generation volume: thin LAr slab 0.1 mm above the pTP face,
// spanning exactly the 450 x 495 mm^2 collection surface.  Same
// material as the mother so it is optically invisible.
{
name: "GEO",
index: "genVol",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [0.0005, 225.0, 247.5],
position: [-5.6005, 0.0, 0.0],
material: "LAr_delta",
color: [0.3, 0.3, 0.1, 0.1],
drawstyle: "solid",
}

// Vikuiti ESR sheets on the two non-instrumented y-edges (DELTA
// "x-edges"), in optical contact, specular R = 0.98.  Advanced DELTA
// puts them on the fused silica as well as the PMMA, because the silica
// is now a waveguide that must not leak at its y-edges either.
{
name: "GEO",
index: "vik_ypos",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [2.75, 0.25, 247.5],
position: [0.0, 225.25, 0.0],
material: "Vikuiti_delta",
surface: "Vikuiti_delta",
color: [0.9, 0.9, 0.9, 0.3],
drawstyle: "solid",
}
{
name: "GEO",
index: "vik_yneg",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [2.75, 0.25, 247.5],
position: [0.0, -225.25, 0.0],
material: "Vikuiti_delta",
surface: "Vikuiti_delta",
color: [0.9, 0.9, 0.9, 0.3],
drawstyle: "solid",
}
{
name: "GEO",
index: "vik_ypos_fs",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [0.875, 0.25, 247.5],
position: [-4.625, 225.25, 0.0],
material: "Vikuiti_delta",
surface: "Vikuiti_delta",
color: [0.9, 0.9, 0.9, 0.3],
drawstyle: "solid",
}
{
name: "GEO",
index: "vik_yneg_fs",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "box",
size: [0.875, 0.25, 247.5],
position: [-4.625, -225.25, 0.0],
material: "Vikuiti_delta",
surface: "Vikuiti_delta",
color: [0.9, 0.9, 0.9, 0.3],
drawstyle: "solid",
}

// 54 + 54 SiPMs on the two z-edges.  The index MUST keep a "sipm"
// substring: NtupleProc's ptkSiPMEntryX and delta_sipm_arrivals.py both
// detect arrivals by matching it in the volume name.
{
name: "GEO",
index: "sipm_array",
valid_begin: [0.0, 0.0],
valid_end: [0.0, 0.0],
mother: "inner_surface",
type: "pmtarray",
pmt_model: "sipm_delta",
pmt_detector_type: "idpmt",
sensitive_detector: "/mydet/pmt/inner",
pos_table: "PMTINFO_advanced",
color: [0.8, 0.2, 0.2, 0.4],
orientation: "manual",
}
