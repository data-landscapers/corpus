---
description: Regenerate the all-finance slide deck from the published tables
---

1. Run `python scripts/finance-charts-pptx.py`. It writes `Claude outputs/all-finance-deck-{today}.pptx`; the script's docstring is the slide list.
   A `PermissionError` means Bill has that file open in PowerPoint: never close it; rerun with `--out` and the next free `-v2`, `-v3` name.
2. Any `WARNING` line means a subtitle's fixed claim no longer holds or a topic is missing from `lookups/taxonomy.csv`: fix the claim or the lookup in the script, rerun, and say what changed.
3. Commit the new deck (explicit path, never the `~$` lock file) and push.
The site's copy is separate: `scripts/finance-slides.py` redraws `/finance/all/slides/` in the render (RENDER.md Step 6).

4. Reply with the deck's path and any claim that changed, then the status line.
