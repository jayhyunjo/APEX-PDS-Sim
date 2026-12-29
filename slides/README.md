# Slide deck

`index.html` is a self-contained deck (fonts inlined, figures alongside) —
open it in a browser, arrow keys or PageUp/PageDown to move between slides.
It is tracked here rather than left in a scratch directory so the slides
travel with the code and the numbers that produced them.

## Figures — all generated from the simulation, none drawn by hand

| file | produced by |
|---|---|
| `delta_sim_view.png`, `delta_sim_corner.png`, `delta_sim_section.png` | `utilities/delta_vrml_render.py` from Geant4's VRML export (`/vis/open VRML2FILE`) |
| `ref2_sim_view.png`, `ref2_sim_corner.png`, `ref2_sim_section.png` | `utilities/delta_vrml_render.py --x0 2.75 --ptp-um 0.5` from the VRML export of the rebuilt Reference DELTA (`ref2_vis.mac` for the view and corner, where the pTP film is drawn 0.3 mm thick; the true-scale geometry for the section) |
| `ref2_sankey.png` | `utilities/delta_sankey.py --style valencia --stack -3.11 5.51 --full` on a step-tracked `ref2_flc.mac` run (60k photons) |
| `advanced_sim_section.png` | `utilities/delta_vrml_render.py` on the Advanced geometry (earlier setup) |
| `delta_*.png`, `advanced_sim_view.png` | earlier setup; no longer used by the deck |

## Publishing

The deck is published at

    https://claude.ai/artifact/9NL1eL6qTaJS61QhFDER7m

## House rules for this deck

- Every number on a slide must come from a run, not from arithmetic on
  another number. If a macro or a ratdb value changes, re-run the affected
  rows rather than scaling what is already there.
- No venue, occasion or audience on the cover unless it was asked for.
- When a conclusion changes, grep the whole deck for the old one — the
  verdict has appeared on more than one slide before.
