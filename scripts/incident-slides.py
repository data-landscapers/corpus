#!/usr/bin/env python3
"""incident-slides.py — the charts pages of the two incident datasets:
`/datasets/cyber-incidents/charts/` and `/datasets/internet-shutdowns/charts/`.

    python scripts/incident-slides.py [--force]

RENDER.md Step 6, after the two dataset pages. The decks are `incident-charts-pptx.py`;
`gallery_lib.py` draws and publishes them, and holds the rules. `CYBER-CHARTS: held` or
`SHUTDOWN-CHARTS: held` is a housekeeping job (RENDER.md).
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gallery_lib import CORPUS, SCRIPTS, publish  # noqa: E402

DECK = SCRIPTS / "incident-charts-pptx.py"
# name -> (log label, page title, description, chart title prefix -> file name)
PAGES = {
    "cyber-incidents": ("CYBER-CHARTS", "Cyber incidents",
                        "Charts of cyber incidents in African countries in 2026: where, what happened, who was harmed and what officials did.",
                        [("Where cyber incidents", "where"), ("What happened", "sector-and-type"), ("What the incidents harmed", "harm"),
                         ("Who confirmed", "who-confirmed"), ("What officials did", "official-response")]),
    "internet-shutdowns": ("SHUTDOWN-CHARTS", "Internet shutdowns and outages",
                           "Charts of internet shutdowns, blocked platforms and network outages in African countries in 2026: where, when, why and for how long.",
                           [("Where service was lost", "where"), ("Shutdowns and blocked platforms", "shutdown-timeline"),
                            ("What caused them", "causes"), ("How long", "how-long"), ("What stopped working", "services")]),
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="rebuild even if the inputs have not moved")
    force, code = ap.parse_args().force, 0
    for name, (label, title, desc, slugs) in PAGES.items():
        src = CORPUS / "outputs" / "datasets" / name / f"{name}.csv"
        code |= publish(label=label, path=f"datasets/{name}/charts", title=title, description=desc,
                        intro=f"{name}-charts-intro", slugs=slugs, command=[str(DECK), name, "--src", str(src)],
                        inputs=[src, DECK, Path(__file__)], force=force)
    sys.exit(code)
