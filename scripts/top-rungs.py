#!/usr/bin/env python3
r"""top-rungs.py — what each maturity ladder's stage 5 asks for, and how many cells stand on it (R208).

    python scripts/top-rungs.py            the tally by kind, and any row the ladder has moved under
    python scripts/top-rungs.py --stamp    after re-reading a moved rung, record its new digest
    python scripts/top-rungs.py --cells    one line a sub-indicator with a stage 5 cell, most first
    python scripts/top-rungs.py --gate     stage 5 cells whose sources would fail R211's gate, by study

`lookups/maturity-top-rungs.csv` holds the reading, made by hand from the fifth of `study.json`'s
`criteria`; the counts are read from the published assessments and never stored. `requires` is one of:

- `level`   — a share of what the thing should reach, or a measured value at a threshold
- `count`   — so many instances (three systems, four cases), with nothing to set them against
- `figure`  — a figure published, whatever it says
- `act`     — one dated act: a law applied, a rule issued, a report published
- `feature` — a thing or a link exists or is in service

`measure` is `yes` where rungs 1 to 4 are bands of one measured figure, which R198 exempts.
`rung_of` is the digest of the criterion the row was read from.

Exit: 0 every row current, 1 a rung moved, or is missing, since it was read.
"""
from __future__ import annotations

import collections
import csv
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
LOOKUP = os.path.join(ROOT, "lookups", "maturity-top-rungs.csv")
FIELDS = ["study", "indicator_id", "requires", "measure", "rung_of", "note"]
KINDS = ("level", "count", "figure", "act", "feature")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def digest(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:12]


def rungs() -> dict[str, tuple[str, str]]:
    """`indicator_id -> (study, rung 5)` for every issued study."""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "maturity", "*", "study.json"))):
        with open(path, encoding="utf-8") as f:
            study = json.load(f)
        if os.path.exists(os.path.join(ROOT, "outputs", "maturity", study["id"], "assessment.csv")):
            for sub in study["sub_indicators"]:
                out[sub["indicator_id"]] = (study["id"], sub["criteria"][4])
    return out


def cells() -> dict[str, collections.Counter]:
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for path in glob.glob(os.path.join(ROOT, "outputs", "maturity", "*", "assessment.csv")):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                out[r["indicator_id"]][r["stage"]] += 1
    return out


def gate() -> None:
    import importlib.util
    spec = importlib.util.spec_from_file_location("lint_study", os.path.join(ROOT, "scripts", "lint-study.py"))
    lint = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lint)
    why = collections.Counter()
    for sid in sorted({s for s, _ in rungs().values()}):
        ev = lint.study_lib.evidence(sid)
        bad = []
        for r in lint.study_lib.read_csv(os.path.join(ROOT, "outputs", "maturity", sid, "assessment.csv")):
            w = lint.gate_problem(r, ev.get(r["iso3"], [])) if r["stage"] == "5" else ""
            if w:
                why[w] += 1
                bad.append(r["iso3"])
        if bad:
            print(f"{len(bad):3} {sid}: {' '.join(bad)}")
    print(f"gate: {sum(why.values())} cells would fail, {dict(why)}")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    with open(LOOKUP, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    now, count = rungs(), cells()
    five = lambda i: count[i]["5"]  # noqa: E731
    staged = lambda i: sum(count[i][s] for s in "12345")  # noqa: E731
    if "--stamp" in argv:
        for r in rows:
            r["rung_of"] = digest(now[r["indicator_id"]][1])
        with open(LOOKUP, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    if "--cells" in argv:
        for r in sorted(rows, key=lambda r: -five(r["indicator_id"])):
            if five(r["indicator_id"]):
                print(f"{five(r['indicator_id']):3} {r['requires']:8} {r['study']}")
    if "--gate" in argv:
        gate()
    print(f"{'requires':9} rungs  at 5  staged  share   empty")
    for k in KINDS + ("all",):
        ids = [r["indicator_id"] for r in rows if k in (r["requires"], "all")]
        a, b = sum(map(five, ids)), sum(map(staged, ids))
        print(f"{k:9} {len(ids):5} {a:5} {b:7} {100 * a / max(b, 1):5.1f}% {sum(not five(i) for i in ids):6}")
    ex = [r["indicator_id"] for r in rows if r["measure"] == "yes"]
    print(f"measures, exempt: {len(ex)} rungs, {sum(map(five, ex))} at 5")
    bad = [f"{r['study']}: rung 5 has moved since it was sorted" for r in rows
           if r["indicator_id"] in now and r["rung_of"] != digest(now[r["indicator_id"]][1])]
    bad += [f"{s}: {i} is not sorted" for i, (s, _) in now.items() if i not in {r["indicator_id"] for r in rows}]
    bad += [f"{r['study']}: `{r['requires']}` is not a kind" for r in rows if r["requires"] not in KINDS]
    for b in bad:
        print("top-rungs: " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
