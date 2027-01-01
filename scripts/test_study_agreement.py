#!/usr/bin/env python3
"""test_study_agreement.py — a rebuild's agreement is scored against the stages as drawn.

    python scripts/test_study_agreement.py

Housekeeping 107: `agreement()` compared an old draw with today's stages, so customs and
cybersecuritylaw fell to 60% on 2026-12-01 when cells moved after their October draws. The
fixture is one study with three cells: one moved by a fact after the draw, one moved on the
draw day, one never moved. The second drafter agreed with all three as filed on the draw day.
"""
from __future__ import annotations

import csv
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_spec = importlib.util.spec_from_file_location("study_update", os.path.join(HERE, "study-update.py"))
su = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(su)

IND = "x.y--test"


def write(path, fields, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    root = tempfile.mkdtemp(prefix="agree-")
    sid = "teststudy"
    write(os.path.join(root, "maturity", sid, "agreement.csv"), ["iso3", "indicator_id", "second_stage"],
          [{"iso3": "AAA", "indicator_id": IND, "second_stage": "3"},
           {"iso3": "BBB", "indicator_id": IND, "second_stage": "4"},
           {"iso3": "CCC", "indicator_id": IND, "second_stage": "2"}])
    write(os.path.join(root, "outputs", "maturity", sid, "assessment.csv"), ["iso3", "indicator_id", "stage"],
          [{"iso3": "AAA", "indicator_id": IND, "stage": "4"},
           {"iso3": "BBB", "indicator_id": IND, "stage": "4"},
           {"iso3": "CCC", "indicator_id": IND, "stage": "2"}])
    write(os.path.join(root, "outputs", "maturity", sid, "history.csv"),
          ["date", "iso3", "indicator_id", "kind", "from", "to", "sources", "note"],
          [{"date": "2026-10-20", "iso3": "BBB", "indicator_id": IND, "kind": "fact", "from": "3", "to": "4"},
           {"date": "2026-11-05", "iso3": "AAA", "indicator_id": IND, "kind": "fact", "from": "3", "to": "5"},
           {"date": "2026-11-20", "iso3": "AAA", "indicator_id": IND, "kind": "ruling", "from": "5", "to": "4"}])
    fails = []

    got, drawn = su.agreement(sid, root, drawn="2026-10-20")
    if got != {IND: "100"} or drawn != "2026-10-20":
        fails.append(f"scored against the draw day: want 100 on 2026-10-20, got {got} {drawn}")

    # housekeeping 329: a row appended for the stage 5 gate neither re-dates the draw nor is scored
    gated = os.path.join(root, "gated.csv")
    write(gated, ["iso3", "indicator_id", "second_stage", "drawn", "gate"],
          [{"iso3": "AAA", "indicator_id": IND, "second_stage": "3", "drawn": "2026-10-20", "gate": ""},
           {"iso3": "BBB", "indicator_id": IND, "second_stage": "4", "drawn": "2026-10-20", "gate": ""},
           {"iso3": "CCC", "indicator_id": IND, "second_stage": "5", "drawn": "2026-12-31", "gate": "yes"}])
    got, drawn = su.agreement(sid, root, path=gated)
    if got != {IND: "100"} or drawn != "2026-10-20":
        fails.append(f"a gate row: want 100 on 2026-10-20, got {got} {drawn}")

    filed = su.filed_on(sid, "2026-10-19", root)
    if filed[("BBB", IND)] != "3" or filed[("AAA", IND)] != "3":
        fails.append(f"filed_on the day before: want AAA 3, BBB 3, got {filed}")

    today = su.filed_on(sid, "2026-12-04", root)
    if today[("AAA", IND)] != "4":
        fails.append(f"filed_on today is the assessment: want AAA 4, got {today[('AAA', IND)]}")

    for f in fails:
        print("FAIL -", f)
    print("test_study_agreement:", "FAIL" if fails else "ok - 4 cases")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
