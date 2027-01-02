#!/usr/bin/env python3
"""incident-slides.py — the charts pages of the small datasets, each at `/datasets/{name}/charts/`:
cyber-incidents, internet-shutdowns, sector-systems and digital-trade-protocol.

    python scripts/incident-slides.py [--force]

RENDER.md Step 6, after the dataset pages. The decks are `incident-charts-pptx.py`;
`gallery_lib.py` draws and publishes them, and holds the rules. A `-CHARTS: held` line is a housekeeping job (RENDER.md).
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gallery_lib import CORPUS, SCRIPTS, publish  # noqa: E402

DECK = SCRIPTS / "incident-charts-pptx.py"
# name -> (log label, page title, description, chart title prefix -> file name). Sector systems' charts are in
# sections, (anchor, heading, charts), and the anchor is the sector's id: the table's Charts button links to it.
PAGES = {
    "cyber-incidents": ("CYBER-CHARTS", "Cyber incidents",
                        "Charts of cyber incidents in African countries in 2026: where, what happened, who was harmed and what officials did.",
                        [("Where cyber incidents", "where"), ("What happened", "sector-and-type"), ("What the incidents harmed", "harm"),
                         ("Who confirmed", "who-confirmed"), ("What officials did", "official-response")]),
    "internet-shutdowns": ("SHUTDOWN-CHARTS", "Internet shutdowns and outages",
                           "Charts of internet shutdowns, blocked platforms and network outages in African countries in 2026: where, when, why and for how long.",
                           [("Where service was lost", "where"), ("Shutdowns and blocked platforms", "shutdown-timeline"),
                            ("What caused them", "causes"), ("How long", "how-long"), ("What stopped working", "services")]),
    "sector-systems": ("SYSTEMS-CHARTS", "Sector systems",
                       "Charts of the information systems that run public health, education, identity, agriculture and land, and public finance in 54 African countries: what they do, which are in use, the software they share and who pays.",
                       [("all", "All sectors", [("What each sector has running", "sectors")]),
                        ("health", "Health", [("What health systems do", "types-and-status"), ("Which kinds of health system", "country-by-type"),
                                              ("The health software many", "products"), ("What countries use DHIS2", "dhis2"), ("Who has paid for health", "funders")]),
                        ("education", "Education", [("Which countries have", "education-emis"), ("What a working EMIS", "education-data-held"),
                                                    ("What education systems do", "education-types-and-status"), ("Which kinds of education system", "education-country-by-type"),
                                                    ("The education software many", "education-products"), ("Who has paid for education", "education-funders")]),
                        ("identity", "Identity", [("Where others can check", "identity-checks"), ("The companies behind", "identity-suppliers"),
                                                  ("What identity systems do", "identity-types-and-status"), ("Which kinds of identity system", "identity-country-by-type"),
                                                  ("The identity software many", "identity-products"), ("Who has paid for identity", "identity-funders")]),
                        ("agriculture", "Agriculture and land", [("Where land and farmers", "agriculture-registers"), ("How many farmers", "agriculture-farmers"),
                                                  ("What agriculture systems do", "agriculture-types-and-status"), ("Which kinds of agriculture system", "agriculture-country-by-type"),
                                                  ("The agriculture software many", "agriculture-products"), ("Who has paid for agriculture", "agriculture-funders")]),
                        ("finance", "Public finance", [("Electronic invoices", "finance-e-invoicing"), ("What customs runs on", "finance-customs"),
                                                  ("What finance systems do", "finance-types-and-status"), ("Which kinds of finance system", "finance-country-by-type"),
                                                  ("The finance software many", "finance-products"), ("Who has paid for finance", "finance-funders")])]),
    "digital-trade-protocol": ("TRADE-CHARTS", "Digital trade protocol",
                               "Charts of how far African countries have got towards ratifying the AfCFTA Protocol on Digital Trade, and how that compares with the main agreement.",
                               [("How far each country", "where"), ("The steps taken", "steps"), ("Deposits since adoption", "deposits")]),
}

# Education had a page of its own until 1 January 2027; a link to one of its images must go on showing the latest data.
COPIES = {"sector-systems": {f"education-{s}": f"datasets/sector-systems-education/charts/{s}.png"
                             for s in ("emis", "data-held", "types-and-status", "country-by-type", "products", "funders")}}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="rebuild even if the inputs have not moved")
    force, code = ap.parse_args().force, 0
    for name, (label, title, desc, slugs) in PAGES.items():
        src = CORPUS / "outputs" / "datasets" / name / f"{name}.csv"
        if len(src.read_text(encoding="utf-8").splitlines()) < 2:
            print(f"{label}: nothing collected yet")
            continue
        sections = slugs if len(slugs[0]) == 3 else None
        code |= publish(label=label, path=f"datasets/{name}/charts", title=title, description=desc,
                        intro=f"{name}-charts-intro", slugs=slugs, command=[str(DECK), name, "--src", str(src)],
                        inputs=[src, DECK, Path(__file__)], force=force,
                        sections=sections, copies=COPIES.get(name))
    sys.exit(code)
