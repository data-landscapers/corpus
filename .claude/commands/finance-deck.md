---
description: Regenerate the all-finance slide deck from the published tables
---

1. Run `python scripts/finance-charts-pptx.py`. It writes `Claude outputs/all-finance-deck-{today}.pptx`; the script's docstring is the slide list.
2. Any `WARNING` line means a subtitle's fixed claim no longer holds or a topic is missing from `lookups/taxonomy.csv`: fix the claim or the lookup in the script, rerun, and say what changed.
3. Commit the new deck (explicit path, never the `~$` lock file) and push.
4. Reply with the deck's path and any claim that changed, then the status line.
