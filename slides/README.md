# Slide deck

`index.html` is a self-contained deck (fonts inlined, figures alongside) —
open it in a browser, arrow keys or PageUp/PageDown to move between slides.
It is tracked here rather than left in a scratch directory so the slides
travel with the code and the numbers that produced them.

## Figures — all generated from the simulation, none drawn by hand

| file | produced by |
|---|---|
| `delta_sim_view.png`, `delta_sim_corner.png`, `delta_sim_section.png` | `utilities/delta_vrml_render.py` from Geant4's VRML export (`/vis/open VRML2FILE`) |
| `delta_sankey_valencia.png` | `utilities/delta_sankey.py --style valencia` on a tracking-enabled run |

## Publishing

The deck is published as a Claude artifact at

    https://claude.ai/code/artifact/43c371c7-c5b2-4cdc-8db9-d58e245a25f0
    https://claude.ai/code/artifact/692e954f-d631-4f0b-aecc-9d301f399297

(two URLs for the same deck — a duplicate was created when the repo moved;
both are kept in sync so either share link stays valid.)

## House rules for this deck

- Every number on a slide must come from a run, not from arithmetic on
  another number. If a macro or a ratdb value changes, re-run the affected
  rows rather than scaling what is already there.
- No venue, occasion or audience on the cover unless it was asked for.
- When a conclusion changes, grep the whole deck for the old one — the
  verdict has appeared on more than one slide before.
