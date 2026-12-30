#!/usr/bin/env python3
"""Writes project/slides/*.html for the DELTA deck.  Numbers are copied from
runs (see DELTA_README.md); nothing is computed here."""
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "project")
IMG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "img.json")))
order = json.load(open(os.path.join(ROOT, "deck.json")))["order"]


def img(key, w, h, alt):
    return f'<img class="fig" src="{IMG[key]}" alt="{alt}" style="width:{w}px;height:{h}px;object-fit:contain">'


S = {}

S["intro"] = """<h2>Introduction</h2>
<ul>
<li><span class="k">goal</span>: predict the photon collection efficiency (PCE) of the DELTA photon collector with a Geant4 simulation that treats the pTP film as a <span class="rough">rough</span> surface</li>
<li>DELTA: VUV light shifted twice and read out by SiPMs on the thin edges of a plate
<ul><li>128 nm LAr scintillation → 350 nm in a pTP film → 430 nm in a PMMA + BBT plate → guided by total internal reflection to the SiPMs</li></ul></li>
<li>plan
<ul><li>check the model against the Valencia Geant4 simulation (J. Ureña, J. Martín-Albo, A. Cervera)</li>
<li>Reference DELTA with the rough film: the first headline number</li>
<li>Advanced DELTA with two pTP surfaces, <span class="rough">rough</span> and <span class="smooth">polished</span></li></ul></li>
<li>tools: APEX-PDS-Sim (ratpac-two 2.3.0, Geant4 11.2.1), all setups rebuilt from the groups’ slides</li>
<li>FLC’s DELTA-sim is a stand-alone Python Monte Carlo with a smooth pTP film; it is compared in the backup only</li>
</ul>"""

S["geometry"] = f"""<h2>Reference DELTA geometry</h2>
<div class="cols">
<div class="col">
<table class="t26">
<tr class="headrow"><th>layer</th><th>x-range (mm)</th><th>thickness</th><th>n</th></tr>
<tr><td>generation plane</td><td class="num">−3.1005</td><td class="num">0.1 mm above pTP</td><td class="num">1.24</td></tr>
<tr class="hl"><td>pTP film (WLS-1)</td><td class="num">−3.0005 … −3.0</td><td class="num">0.5 µm</td><td class="num">1.65</td></tr>
<tr><td>fused silica substrate</td><td class="num">−3.0 … −1.0</td><td class="num">2.0 mm</td><td class="num">1.46</td></tr>
<tr><td>LAr gap</td><td class="num">−1.0 … 0.0</td><td class="num">1.0 mm</td><td class="num">1.24</td></tr>
<tr class="hl"><td>PMMA + BBT plate (WLS-2)</td><td class="num">0.0 … +5.5</td><td class="num">5.5 mm</td><td class="num">1.49</td></tr>
</table>
<ul class="t26">
<li>collection area 450 × 495 mm²; large faces bare PMMA–LAr, no back reflector</li>
<li>27+27 SiPMs (Broadcom AFBR-S4N44P044M, 8.26 mm package) on the two 450 mm edges, in optical contact</li>
<li>Vikuiti ESR (specular, R = 0.98) between SiPMs and on the other two edges; substrate not instrumented</li>
</ul>
</div>
<div class="col">
{img("ref_corner", 620, 620, "corner of the simulated Reference DELTA geometry")}
<p class="note">corner of the simulated detector, from Geant4’s geometry export. the pTP film (yellow) is drawn 0.3 mm thick to be visible; SiPM packages in cyan, Vikuiti in white</p>
</div>
</div>"""

S["xsection"] = f"""<h2>Reference DELTA cross-section</h2>
{img("ref_section", 1330, 801, "true-scale cross-section of the Reference DELTA layer stack")}
<p class="note">cross-section at y = 0, true scale, built from the Geant4 geometry export. the 8.26 mm SiPM package starts at the front face of the plate and overhangs only behind it, so it does not cover the fused-silica edge</p>"""

S["view"] = f"""<h2>Simulated detector</h2>
<div class="cols32">
<div class="col">{img("ref_view", 760, 760, "full view of the simulated detector with four detected photons")}</div>
<div class="col">
<ul class="small">
<li>four detected photons from a run of the Reference DELTA setup</li>
<li>faces from the Geant4 geometry export, tracks as stored by the simulation</li>
<li>each photon is shifted to 430 nm in the plate and guided by total internal reflection to a SiPM on one of the two instrumented edges</li>
</ul>
</div>
</div>"""

S["optics"] = """<h2>Optical properties</h2>
<table class="t27">
<tr class="headrow"><th> </th><th>simple inputs (FLC’s parameter table)</th><th>Valencia optics</th></tr>
<tr><td>LAr index</td><td>1.24 at all wavelengths</td><td>Sellmeier fit of Babicz et al. 2020: 1.359 at 128 nm, 1.233 at 350 nm, 1.230 at 430 nm</td></tr>
<tr><td>128 nm light at the pTP</td><td>no Fresnel reflection, all absorbed in the film</td><td>pTP index 1.65 at 128 nm, real Fresnel step</td></tr>
<tr class="hl"><td>pTP (WLS-1)</td><td colspan="2">n = 1.65; yield 0.82; 350 nm line; scattering length 2.75 mm</td></tr>
<tr class="hl"><td>PMMA + BBT (WLS-2)</td><td colspan="2">n = 1.49; 350 nm absorbed over 2.7 mm, yield 0.90; 430 nm line; attenuation length 2000 mm</td></tr>
<tr><td>fused silica, Vikuiti</td><td colspan="2">n = 1.46, transparent; specular reflector, R = 0.98</td></tr>
<tr><td>SiPM</td><td>window n = 1.49; efficiency 0.63 at 430 nm, 0.50 at 350 nm where the silica is read out</td><td>epoxy window n = 1.55; Broadcom curve (0.50 at 350 nm, 0.625 at 430 nm)</td></tr>
</table>
<ul class="t27">
<li>the simple inputs are used for the Reference and Advanced DELTA results; the Valencia optics for the check against Valencia</li>
<li>Valencia’s slides do not give the plate curves, the spectra or the film thickness; those rows are taken from FLC</li>
<li>pTP scattering length: FLC’s table says 2.75 mm, their backup slide implies 2.75 µm. We use mm; the µm value is shown where it matters</li>
</ul>"""

S["generation"] = """<h2>Photon generation and SiPM model</h2>
<ul>
<li><span class="k">generation</span>: 128 nm photons, uniform over the 450 × 495 mm² plane 0.1 mm above the pTP
<ul><li>isotropic in the hemisphere towards the plate</li>
<li>100 photons/event × 2000 events = 200k photons per run</li></ul></li>
<li><span class="k">SiPM</span>: 8.26 × 8.26 mm² box, 1 mm deep, in optical contact with the plate edge
<ul><li>a photon that reaches it is detected with the efficiency or lost; none come back out</li>
<li>the package starts at the front face of the plate and overhangs by 2.76 mm behind it</li>
<li>in Advanced DELTA the same package spans silica, gap and plate (8.25 mm)</li></ul></li>
<li>each photon is followed to its end and its final fate recorded, so every generated photon appears in exactly one budget category</li>
<li>statistical errors only; 200k photons give ±0.05 on a PCE of 4 %</li>
</ul>"""

S["surface"] = """<h2>pTP surface model</h2>
<table>
<tr class="headrow"><th>setting</th><th><span class="rough">rough</span> (default in this work)</th><th><span class="smooth">polished</span></th></tr>
<tr><td>LAr-facing side of the film</td><td>ground, Geant4 unified model</td><td>polished: Snell’s law, Fresnel reflection, total internal reflection</td></tr>
<tr><td>side on the substrate</td><td colspan="2">polished in both (evaporated film on a polished substrate)</td></tr>
<tr><td>σ<sub>α</sub> (facet slope spread)</td><td>1.0 rad, the Geant4 constructor default</td><td>not used</td></tr>
<tr class="hl"><td>reflection type (specular lobe)</td><td>1: mirror reflection off the tilted facet. Our choice; the Geant4 default is 0 (diffuse)</td><td>not used</td></tr>
</table>
<ul class="small">
<li>the real film is expected to be rough: light trapped in a smooth film would not reach the second shifter, which is the reason for the double-WLS design</li>
<li>rough: each time a photon meets the surface, Geant4 draws a tilted micro-facet and applies refraction and Fresnel reflection on it, so trapped 350 nm light is released within a few encounters</li>
<li>polished: 350 nm light emitted beyond 48.7° is trapped in the film and the silica</li>
<li>neither σ<sub>α</sub> nor the lobe has been measured for pTP; with lobe 0 the PCE is higher (backup)</li>
</ul>"""

S["valencia"] = """<h2>Check against Valencia with the rough film</h2>
<table>
<tr class="headrow"><th>configuration</th><th>Valencia</th><th>ours, rough film</th><th>difference</th></tr>
<tr class="hl"><td>Reference DELTA geometry (27+27)</td><td class="num">4.38 %</td><td class="num">4.14 ± 0.05 %</td><td class="num">−5 %</td></tr>
<tr class="hl"><td>detached pTP, one board</td><td class="num">2.24 %</td><td class="num">2.34 ± 0.03 %</td><td class="num">+4 %</td></tr>
<tr><td>attached pTP, one board</td><td class="num">1.00 %</td><td class="num">0.73 ± 0.02 %</td><td class="num">−27 %</td></tr>
<tr><td>detached pTP, two boards</td><td class="num">2.68 %</td><td class="num">3.43 ± 0.04 %</td><td class="num">+28 %</td></tr>
<tr><td>attached pTP, two boards</td><td class="num">1.85 %</td><td class="num">1.27 ± 0.03 %</td><td class="num">−31 %</td></tr>
</table>
<ul class="small">
<li>Geant4, Valencia optics, 200k photons each; one board = 30 SiPMs on one 450 mm edge, Vikuiti on the back face and the other edges</li>
<li><span class="k">detached</span> (pTP on a separate substrate, as in DELTA): the two configurations agree within about 5 %</li>
<li><span class="k">attached</span> (pTP coated on the plate) and the two-board cases are not reproduced; several Valencia inputs are not in their slides (backup)</li>
<li>attached, one board: 0.87 ± 0.02 % if the SiPM package is centred on the plate edge instead of flush with its front face</li>
<li>a polished film does worse on the Valencia set: 3.26 % Reference, 1.84 % detached, 4.49 % attached</li>
</ul>"""

S["valbudget"] = """<h2>Photon budgets against Valencia</h2>
<table class="t27">
<tr class="headrow"><th>path (% of generated)</th><th>detached: Valencia</th><th>detached: ours</th><th>attached: Valencia</th><th>attached: ours</th></tr>
<tr class="hl"><td>PCE</td><td class="num">2.24</td><td class="num">2.34</td><td class="num">1.00</td><td class="num">0.73</td></tr>
<tr><td>128 nm absorbed in pTP</td><td class="num">91.7</td><td class="num">95.9</td><td class="num">91.7</td><td class="num">95.9</td></tr>
<tr><td>350 nm escaped</td><td class="num">47.4</td><td class="num">52.5</td><td class="num">19.6</td><td class="num">31.3</td></tr>
<tr><td>350 nm absorbed in plate</td><td class="num">24.4</td><td class="num">26.1</td><td class="num">52.8</td><td class="num">47.3</td></tr>
<tr><td>350 nm lost on foil</td><td class="num">1.6</td><td class="num">0.04</td><td class="num">1.7</td><td class="num">0.05</td></tr>
<tr><td>430 nm escaped</td><td class="num">10.7</td><td class="num">9.9</td><td class="num">42.4</td><td class="num">38.6</td></tr>
<tr><td>430 nm lost on foil</td><td class="num">5.1</td><td class="num">5.0</td><td class="num">1.7</td><td class="num">1.1</td></tr>
<tr><td>430 nm reaching SiPMs</td><td class="num">3.2</td><td class="num">3.7</td><td class="num">1.5</td><td class="num">1.1</td></tr>
<tr><td>430 nm absorbed in plate</td><td class="num">2.4</td><td class="num">4.9</td><td class="num">1.3</td><td class="num">1.6</td></tr>
</table>
<ul class="small">
<li>one-board configurations, the only ones for which Valencia show a photon-flow diagram</li>
<li>detached: same shape, differences of a few percent of the generated photons per path</li>
<li>attached: 12 % more of the generated photons escape at 350 nm in ours; in our model, light trapped in the 0.5 µm film can only leave through the rough front face</li>
</ul>"""

S["refpce"] = """<h2>Reference DELTA with the rough pTP film</h2>
<table>
<tr class="headrow"><th>Geant4, rough pTP film, 200k photons</th><th>PCE</th></tr>
<tr class="hl"><td>Reference DELTA, simple inputs</td><td class="num">4.19 ± 0.05 %</td></tr>
<tr><td>same, second set of random seeds</td><td class="num">4.18 ± 0.05 %</td></tr>
<tr><td>Reference DELTA, Valencia optics</td><td class="num">4.14 ± 0.05 %</td></tr>
<tr><td>Valencia’s number for this geometry</td><td class="num">4.38 %</td></tr>
</table>
<ul>
<li>the first headline number: <span class="k">PCE = 4.19 ± 0.05 %</span> (statistical), about 5 % below Valencia</li>
<li>where the photons go (% of generated)
<ul><li>18 % lost in the pTP conversion (yield 0.82)</li>
<li>54 % leave as 350 nm light through the rough pTP face, back into the LAr</li>
<li>25 % absorbed in the plate; 26 % of those reach a SiPM as 430 nm light</li></ul></li>
<li>the simple inputs are the ones used for Advanced DELTA, so the 4.19 % is the starting point of the next slides</li>
<li>the model has two unmeasured surface settings (σ<sub>α</sub>, lobe); the error does not include them</li>
</ul>"""

S["refflow"] = f"""<h2>Reference DELTA photon flow</h2>
{img("ref_sankey", 1600, 806, "photon flow diagram of Reference DELTA with the rough pTP film")}
<p class="note">60k photons with stored steps, Reference DELTA, simple inputs, rough pTP film: PCE 4.13 % here, 4.19 ± 0.05 % in the 200k run. R = % of parent, A = % of all generated</p>"""

S["advwhat"] = """<h2>Advanced DELTA: what changes</h2>
<table>
<tr class="headrow"><th>step</th><th>change with respect to the previous row</th></tr>
<tr><td>Reference</td><td>27+27 SiPMs on the plate edges, silica not read out, bare back face</td></tr>
<tr><td>54+54</td><td>twice the SiPMs on the same two edges</td></tr>
<tr><td>+ silica read-out</td><td>fused silica 1.75 mm; one 8.26 mm package spans silica + gap + plate, so 350 nm light guided in the silica is detected (efficiency 0.50); Vikuiti on the other two silica edges</td></tr>
<tr class="hl"><td>+ PTFE = Advanced DELTA</td><td>PTFE reflector (diffuse, R = 0.98) behind the plate, after a 1 mm LAr gap</td></tr>
</table>
<ul>
<li>the steps are FLC’s; geometry and materials rebuilt from their slides, same code as the Reference</li>
<li>each step is run with the <span class="rough">rough</span> and the <span class="smooth">polished</span> pTP film; nothing else changes between the two</li>
<li>the silica read-out only pays if 350 nm light is guided in the silica, which depends on the pTP surface</li>
</ul>"""

S["advgeo"] = f"""<h2>Advanced DELTA cross-section</h2>
{img("adv_section", 1310, 801, "true-scale cross-section of the Advanced DELTA layer stack")}
<p class="note">cross-section at y = 0, true scale, built from the Geant4 geometry export. 54 packages per edge; each covers the silica edge, the LAr gap and the plate edge</p>"""

S["advpce"] = """<h2>Advanced DELTA: PCE for a rough and a polished film</h2>
<table>
<tr class="headrow"><th>PCE (%)</th><th><span class="rough">rough</span></th><th><span class="smooth">polished</span>, scattering 2.75 mm</th><th><span class="smooth">polished</span>, scattering 2.75 µm</th></tr>
<tr><td>Reference (27+27)</td><td class="num">4.19</td><td class="num">3.79</td><td class="num">5.80</td></tr>
<tr><td>54+54</td><td class="num">5.83</td><td class="num">5.19</td><td class="num">8.02</td></tr>
<tr><td>+ silica read-out</td><td class="num">6.21</td><td class="num">20.10</td><td class="num">8.77</td></tr>
<tr class="hl"><td>+ PTFE = Advanced DELTA</td><td class="num">6.55 ± 0.06</td><td class="num">20.28 ± 0.10</td><td class="num">9.47 ± 0.07</td></tr>
</table>
<ul class="small">
<li>Geant4, simple inputs, 200k photons per entry; 2.75 mm is the scattering length in our setup files</li>
<li><span class="rough">rough</span>: 6.55 %, a factor 1.56 over the Reference. Almost all of it comes from doubling the SiPMs (×1.39); silica read-out and PTFE add 0.4 and 0.3</li>
<li><span class="smooth">polished</span>: the result depends on the scattering length of the pTP film
<ul><li>2.75 mm: the light stays guided in the silica and 29 % of the generated photons reach a SiPM at 350 nm</li>
<li>2.75 µm: the light is scattered out of the film before it reaches the edge; 9.47 %</li></ul></li>
<li>with the rough film the scattering length hardly matters: 6.76 % with 2.75 µm</li>
</ul>"""

S["advflowrough"] = f"""<h2>Advanced DELTA photon flow, <span class="rough">rough</span> film</h2>
{img("adv_sankey_rough", 1600, 806, "photon flow diagram of Advanced DELTA with the rough pTP film")}
<p class="note">60k photons with stored steps, Advanced DELTA, rough pTP film: PCE 6.49 % here, 6.55 ± 0.06 % in the 200k run; 0.6 % of the photons reach a SiPM at 350 nm</p>"""

S["advflowsmooth"] = f"""<h2>Advanced DELTA photon flow, <span class="smooth">polished</span> film</h2>
{img("adv_sankey_smooth", 1600, 806, "photon flow diagram of Advanced DELTA with the polished pTP film")}
<p class="note">60k photons with stored steps, Advanced DELTA, polished pTP film, scattering length 2.75 mm: PCE SMOOTHPCE % here, 20.28 ± 0.10 % in the 200k run; 30 % of the photons reach a SiPM at 350 nm</p>"""

S["advwhy"] = """<h2>Why the pTP surface decides Advanced DELTA</h2>
<table>
<tr class="headrow"><th>Advanced DELTA, % of generated photons</th><th><span class="rough">rough</span></th><th><span class="smooth">polished</span>, 2.75 mm</th><th><span class="smooth">polished</span>, 2.75 µm</th></tr>
<tr><td>350 nm leaving through the front (pTP side)</td><td class="num">54.1</td><td class="num">26.4</td><td class="num">42.0</td></tr>
<tr><td>350 nm absorbed in the plate</td><td class="num">27.0</td><td class="num">24.7</td><td class="num">38.1</td></tr>
<tr class="hl"><td>350 nm reaching a SiPM</td><td class="num">0.64</td><td class="num">29.5</td><td class="num">1.49</td></tr>
<tr><td>430 nm reaching a SiPM</td><td class="num">9.86</td><td class="num">8.91</td><td class="num">13.96</td></tr>
<tr class="hl"><td>PCE</td><td class="num">6.55</td><td class="num">20.28</td><td class="num">9.47</td></tr>
</table>
<ul class="small">
<li>53 % of the pTP emission is beyond the critical angle of a smooth pTP–LAr face (48.7°)
<ul><li><span class="rough">rough</span>: this light leaves through the front within a few encounters with the surface, so there is little for the silica read-out to collect</li>
<li><span class="smooth">polished</span>: it is guided in the film and the silica, and ends on the SiPMs or is scattered out, depending on the scattering length</li></ul></li>
<li>430 nm light reaching a SiPM per photon absorbed in the plate is 36–37 % in all three columns; the films differ only in the 350 nm stage</li>
<li>PTFE: light entering a flat plate from the LAr is refracted below the critical angle and cannot be trapped; the gain is 0.2–0.7 in every column</li>
</ul>"""

S["summary"] = """<h2>Summary</h2>
<ul>
<li>Geant4 model with a <span class="rough">rough</span> pTP film checked against Valencia: Reference DELTA geometry and the detached one-board configuration agree within about 5 %; attached and two-board cases do not</li>
<li><span class="k">Reference DELTA, rough film: PCE = 4.19 ± 0.05 %</span></li>
<li><span class="k">Advanced DELTA</span>
<ul><li><span class="rough">rough</span> film: 6.55 ± 0.06 %</li>
<li><span class="smooth">polished</span> film: 20.28 ± 0.10 % with a 2.75 mm scattering length in the pTP, 9.47 ± 0.07 % with 2.75 µm</li></ul></li>
<li>with a rough film the gain of Advanced DELTA is the doubling of the SiPMs; the silica read-out and the PTFE add little</li>
<li>the silica read-out works only if the pTP surface is smooth enough to guide 350 nm light, and then the scattering length in the film sets the size of the gain</li>
<li>errors are statistical; the surface settings of the rough film (σ<sub>α</sub>, lobe) are not measured</li>
</ul>"""

S["open"] = """<h2>Open questions</h2>
<ul>
<li><span class="k">pTP surface</span>: roughness (σ<sub>α</sub>) and reflection type of the real film; with the Geant4 default lobe the Reference is 7.3 % and Advanced 11.3 %</li>
<li><span class="k">pTP scattering length</span>: 2.75 mm or 2.75 µm; decisive for a polished film</li>
<li><span class="k">for Valencia</span>
<ul><li>surface definition of the pTP film in their Geant4 model</li>
<li>substrate thickness and gap, plate absorption and emission curves, pTP emission spectrum</li>
<li>the attached and two-board configurations, which we do not reproduce</li></ul></li>
<li><span class="k">for FLC</span>
<ul><li>whether the film is smooth in DELTA-sim, and which scattering length is used in each configuration</li>
<li>how the direction of light returned by the PTFE is computed</li></ul></li>
</ul>"""

S["backup"] = None  # divider

S["bflc"] = """<h2>Backup: FLC’s DELTA-sim</h2>
<table class="t27">
<tr class="headrow"><th>PCE (%)</th><th>FLC</th><th>our re-implementation of FLC’s algorithm</th><th>Geant4, polished film</th><th>Geant4, no Fresnel, isotropic scattering</th></tr>
<tr><td>Reference (27+27)</td><td class="num">4.33</td><td class="num">4.04</td><td class="num">3.79</td><td class="num">3.92</td></tr>
<tr><td>54+54</td><td class="num">5.88</td><td class="num">5.59</td><td class="num">5.19</td><td class="num">5.46</td></tr>
<tr><td>54+54 + PTFE, silica not read out</td><td class="num">7.58</td><td class="num">7.39</td><td class="num">5.52</td><td class="num">5.93</td></tr>
<tr><td>+ silica read-out</td><td class="num">8.72</td><td class="num">8.92</td><td class="num">8.77</td><td class="num">8.88</td></tr>
<tr><td>+ PTFE = Advanced DELTA</td><td class="num">11.04</td><td class="num">11.52</td><td class="num">9.47</td><td class="num">9.47</td></tr>
</table>
<ul class="small">
<li>DELTA-sim is a stand-alone Python Monte Carlo, not Geant4; its flow charts show total internal reflection at the pTP–LAr face, a smooth film</li>
<li>a re-implementation written from FLC’s slides reproduces all five numbers within 7 % with three assumptions (ours, to be confirmed by FLC)
<ul><li>smooth pTP film</li>
<li>scattering length 2.75 mm where the silica is not read out, 2.75 µm where it is (same choice in the Geant4 columns)</li>
<li>light returned by the PTFE is not refracted when it enters the plate</li></ul></li>
<li>Geant4 with a polished film is 12 % below FLC at the first two steps and cannot give the PTFE gain (+2.3 in FLC, +0.7 in Geant4), because it refracts the returning light</li>
</ul>"""

S["bfilms"] = """<h2>Backup: other film settings</h2>
<table class="t27">
<tr class="headrow"><th>PCE (%), simple inputs</th><th>rough, lobe 1 (this work)</th><th>rough, lobe 0 (Geant4 default)</th><th>rough, lobe 1, 2.75 µm</th><th>rough, lobe 0, 2.75 µm</th></tr>
<tr><td>Reference (27+27)</td><td class="num">4.19</td><td class="num">7.29</td><td class="num">4.50</td><td class="num">7.07</td></tr>
<tr><td>54+54</td><td class="num">5.83</td><td class="num">9.89</td><td class="num">6.00</td><td class="num">9.84</td></tr>
<tr><td>+ silica read-out</td><td class="num">6.21</td><td class="num">10.39</td><td class="num">6.31</td><td class="num">10.08</td></tr>
<tr class="hl"><td>+ PTFE = Advanced DELTA</td><td class="num">6.55</td><td class="num">11.30</td><td class="num">6.76</td><td class="num">11.00</td></tr>
</table>
<table class="t27">
<tr class="headrow"><th>PCE (%), Valencia optics</th><th>Valencia</th><th>rough, lobe 1</th><th>rough, lobe 0</th><th>polished</th><th>rough on both faces</th></tr>
<tr><td>Reference DELTA geometry</td><td class="num">4.38</td><td class="num">4.14</td><td class="num">6.55</td><td class="num">3.26</td><td class="num">3.85</td></tr>
<tr><td>detached, one board</td><td class="num">2.24</td><td class="num">2.34</td><td class="num">3.74</td><td class="num">1.84</td><td class="num">2.17</td></tr>
<tr><td>attached, one board</td><td class="num">1.00</td><td class="num">0.73</td><td class="num">0.81</td><td class="num">4.49</td><td class="num">1.13</td></tr>
</table>
<ul class="small">
<li>200k photons per entry; lobe 0: reflected light is scattered in all directions instead of mirrored off the facet, and more of it reaches the plate</li>
<li>lobe 1 is kept because it is the rough setting closest to Valencia’s numbers; it is a choice, not a measured property</li>
</ul>"""

S["bval"] = """<h2>Backup: Valencia inputs missing from our model</h2>
<ul>
<li><span class="k">plate self-absorption with re-emission</span>
<ul><li>the counts in Valencia’s diagrams add up only if part of the plate’s own light is absorbed again by the dye and re-emitted: 18 % of plate photons (detached), 8.5 % (attached)</li>
<li>ours is 0, because we emit a single 430 nm line; reproducing it needs the measured Milano-Bicocca curves</li></ul></li>
<li><span class="k">pTP emission spectrum</span>: Valencia use a measured spectrum from 328 to 434 nm, we use a 350 nm line</li>
<li><span class="k">Vikuiti reflectivity</span>: a measured curve from 350 to 600 nm in theirs, a flat 0.98 in ours</li>
<li><span class="k">geometry</span>: substrate thickness and gap are not in their slides; we use 2 mm and 1 mm</li>
<li><span class="k">two boards</span>: the second board gains ×1.47 (detached) and ×1.74 (attached) in ours, ×1.20 and ×1.85 in Valencia’s</li>
<li>Valencia on their own numbers: the absolute PCE “may not be accurate” without dedicated cryogenic measurements</li>
</ul>"""

S["btools"] = """<h2>Backup: setups and tools</h2>
<table class="t27">
<tr class="headrow"><th>setup</th><th>macro</th><th>geometry</th></tr>
<tr><td>Reference DELTA, simple inputs</td><td><span class="mono">ref2_flc.mac</span></td><td><span class="mono">Ptp/ref2.geo</span></td></tr>
<tr><td>Reference DELTA, Valencia optics</td><td><span class="mono">ref2_valencia.mac</span></td><td><span class="mono">Ptp/ref2.geo</span></td></tr>
<tr><td>Valencia detached / attached, one and two boards</td><td><span class="mono">val2_detached.mac</span>, <span class="mono">val2_attached.mac</span>, <span class="mono">…_2b.mac</span></td><td><span class="mono">Ptp/val2_*.geo</span></td></tr>
<tr><td>54+54; + silica read-out; Advanced DELTA</td><td><span class="mono">adv2_step1.mac</span>, <span class="mono">adv2_step2.mac</span>, <span class="mono">adv2_flc.mac</span></td><td><span class="mono">Ptp/adv2_s1.geo</span>, <span class="mono">_s2</span>, <span class="mono">_s3</span></td></tr>
</table>
<ul class="small">
<li>all generated by <span class="mono">utilities/ref2_build.py</span> from the numbers in the groups’ slides</li>
<li>polished film: <span class="mono">/rat/db/set GEO[PTP] finish "polished"</span> before <span class="mono">/run/initialize</span>; 2.75 µm scattering: <span class="mono">OPTICS[ref2_PTP] RSLENGTH_value2</span></li>
<li>budgets: <span class="mono">ref2_budget.py</span>, <span class="mono">ref2_factors.py</span>, <span class="mono">adv2_budget.py</span>; photon-flow diagrams: <span class="mono">delta_sankey.py</span>; geometry figures: <span class="mono">delta_vrml_render.py</span></li>
<li>FLC’s algorithm re-implemented in <span class="mono">utilities/flc_emulator.py</span></li>
<li>code and notes: github.com/jayhyunjo/APEX-PDS-Sim, <span class="mono">DELTA_README.md</span></li>
</ul>"""

FIG = {"xsection", "refflow", "advgeo", "advflowrough", "advflowsmooth"}
want = sys.argv[1:] or [k for k in order if k != "cover"]
for sid in want:
    n = order.index(sid) + 1
    if sid == "backup":
        html = '<section id="backup" class="cover">\n<h1>Backup</h1>\n</section>\n'
    else:
        body = S[sid]
        if "SMOOTHPCE" in body:
            body = body.replace("SMOOTHPCE", IMG["smooth_pce"])
        cls = ' class="figslide"' if sid in FIG else ""
        html = f'<section id="{sid}"{cls}>\n{body}\n<p class="pagenum">{n}</p>\n</section>\n'
    open(os.path.join(ROOT, "slides", sid + ".html"), "w").write(html)
    print("wrote", sid)
