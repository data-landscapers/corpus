#!/usr/bin/env python3
"""data-centres-slides.py — the data-centres charts page: `/datasets/data-centres/slides/`.

    python scripts/data-centres-slides.py [--force]

RENDER.md Step 6, straight after `datasets.py` (whose change log the deck reads). The deck is
`data-centres-charts-pptx.py`; `gallery_lib.py` draws and publishes it, and holds the rules.
The page reads *Charts* since 2026-12-21 (Bill); the address keeps `slides/`, because the page
promises that a link to an image goes on working. `DC-SLIDES: held` is a housekeeping job (RENDER.md).
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gallery_lib import CORPUS, SCRIPTS, publish  # noqa: E402

SRC = CORPUS / "outputs" / "datasets" / "data-centres" / "data-centres.csv"
CHANGES = CORPUS / "site" / "datasets" / "data-centres" / "data-centres-changes.csv"
DECK = SCRIPTS / "data-centres-charts-pptx.py"

# Title prefix -> file name. The title slide has none: it is in the deck, not the gallery.
SLUGS = [("Corpus tracks", "tracked-daily"),
         ("Where the data centres are", "where-the-data-centres-are"),
         ("When Africa’s data centres opened", "when-they-opened"),
         ("The pipeline", "pipeline-by-country"),
         ("Capacity", "capacity"),
         ("Who controls the capacity", "who-controls-capacity"),
         ("Who controls", "who-controls"),
         ("The hyperscalers", "hyperscalers"),
         ("Chinese involvement", "chinese-involvement"),
         ("Can a backup stay at home", "backup-at-home"),
         ("Localise to the region", "backup-in-the-region")]
TITLE_SLIDE = "Africa’s Data Centres"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="rebuild even if the inputs have not moved")
    sys.exit(publish(
        label="DC-SLIDES", path="datasets/data-centres/slides", title="Data centres",
        description="Charts of Africa's data centres, from the Data Landscapers data centres table, redrawn whenever the data changes.",
        intro="data-centres-slides-intro", slugs=SLUGS, title_slide=TITLE_SLIDE,
        command=[str(DECK), "--src", str(SRC), "--changes", str(CHANGES)],
        inputs=[SRC, CHANGES, DECK, Path(__file__)], force=ap.parse_args().force))
