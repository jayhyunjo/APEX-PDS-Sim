# Slide deck

The deck is a Slides artifact (30 Dec 2026):

    https://claude.ai/artifact/7SM2jJPEiMjXskFMFknFZa

Its source is `deck/project/` (`deck.json`, `deck.css`, one file per slide in
`slides/`).  The slide files are written by `deck/gen.py`, which holds the text
and tables; `deck/img.json` maps each figure to its uploaded asset.  To change
a slide, edit `gen.py`, run it, and send the changed files to the artifact.

`index.html` is the earlier single-page deck
(https://claude.ai/artifact/9NL1eL6qTaJS61QhFDER7m), superseded.

## Figures: all generated from the simulation, none drawn by hand

| file | produced by |
|---|---|
| `ref2_sim_view.png`, `ref2_sim_corner.png` | `utilities/delta_vrml_render.py --x0 2.75 --ptp-um 0.5` on the VRML export of `ref2_vis.mac` (pTP film drawn 0.3 mm thick); the view adds `--root <tracked run> -n 4 --mono`, the corner `--zoom --no-tracks` |
| `ref2_sim_section.png`, `adv2_sim_section.png` | same script with `--section` on the true-scale export (`ref2_vis.mac` / `adv2_vis.mac` without the two film-thickness lines) |
| `ref2_sankey.png` | `utilities/delta_sankey.py --style valencia --stack -3.11 5.51 --full` on a step-tracked `ref2_flc.mac` run (60k photons) |
| `adv2_sankey_rough.png`, `adv2_sankey_smooth.png` | same with `--stack -2.86 6.51` on step-tracked `adv2_flc.mac` runs (60k photons), the second with `GEO[PTP] finish "polished"` |
| `delta_*.png`, `advanced_*.png`, `delta_sankey_valencia.png` | earlier setup; used only by `index.html` |

Step-tracked run: add `/rat/procset include_tracking 1` after
`/rat/proclast ptpntuple`.

## House rules for this deck

- Every number on a slide must come from a run, not from arithmetic on
  another number. If a macro or a ratdb value changes, re-run the affected
  rows rather than scaling what is already there.
- No venue, occasion or audience on the cover unless it was asked for.
- When a conclusion changes, grep the whole deck for the old one — the
  verdict has appeared on more than one slide before.
