#!/usr/bin/env python3
r"""test_finance_shared_deals.py — a deal naming several places is one row in the all-countries file.

    python scripts/test_finance_shared_deals.py

Housekeeping 250: `all-nonstate.csv` gave a multi-country deal whole to whichever country came
first. `deal_recipient` picks one recipient for it (the region it names, else its countries'
shared region, else Africa), and `shared_with` says its amount is shared.

Exit: 0 every case passes, 1 one fails.
"""
from __future__ import annotations

import csv
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("bfp", os.path.join(HERE, "build-finance-page.py"))
bfp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bfp)

REGIONS = {"BFA": "XWA", "SEN": "XWA", "KEN": "XEA", "XWA": "XAF"}


def run() -> int:
    bad = 0
    cases = [
        ("one place", ["SEN"], "SEN"),
        ("one region shared", ["BFA", "SEN"], "XWA"),
        ("a region named", ["BFA", "XWA", "KEN"], "XWA"),
        ("regions differ", ["SEN", "KEN"], "XAF"),
        ("a place with no region", ["SEN", "ZZZ"], "XAF"),
    ]
    for name, places, want in cases:
        got = bfp.deal_recipient(places, REGIONS)
        ok = got == want
        bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {places} -> {got} (want {want})")

    # The all-countries file: one row for a deal listed under two countries, shared_with filled.
    keep = bfp._ns_row
    bfp._ns_row = lambda r, country, lab: [country, r["fn"], ""]
    try:
        deal = {"fn": "luxways.md", "places": ["BFA", "SEN"], "published": "2026-01-01"}
        solo = {"fn": "solo.md", "places": ["KEN"], "published": "2025-01-01"}
        by_place = {"BFA": {"ns": [deal]}, "SEN": {"ns": [deal]}, "KEN": {"ns": [solo]}}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "all.csv")
            n = bfp.csv_nonstate_all(by_place, {}, path, REGIONS)
            with open(path, encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.reader(fh))[1:]
        ok = n == 2 and rows == [["XWA", "luxways.md", "BFA;SEN"], ["KEN", "solo.md", ""]]
        bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} the all-countries file counts a shared deal once: {rows}")
    finally:
        bfp._ns_row = keep
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run())
