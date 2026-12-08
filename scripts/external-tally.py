#!/usr/bin/env python3
r"""external-tally.py — what one external source's claims did to the maturity cells, counted.

    python scripts/external-tally.py unegov       # counts printed, -> corpus-logs/external-tally-unegov.csv

Written for the briefing on the UN E-Government Survey questionnaires *(Bill, 2026-12-08)*, and
good for any source in `lookups/external-sources.csv`. It reads only committed files, so it can
be run at any point of the pass and again after it; nothing it prints is stored anywhere else.

**The funnel**, one claim at a time:

1. **Extracted**: the source's rows in `reference/external/claims.csv` (its latest edition).
2. **Comparable**: those whose question maps to a study (`fit` not `none`). The rest have no
   indicator of ours to compare with.
3. **Outcome** in the study's ledger, `maturity/{id}/external.csv` (`study-external.py`):
   `open` (not yet read), `superseded`, `continental`, `read-before` (its primary was already
   held and read), `nothing` (the claim gave no fact the ladder can use), or `fact`.
4. **Effect on the cell**, for a `fact`: the cell's history (`outputs/maturity/{id}/history.csv`)
   is searched for a `fact` row on the same country, dated on or after the edition, whose note
   names the claim's id or whose `sources` include one of its evidence rows. **The note is the
   sure link**: a reassessment may cite the primary the claim led to rather than the claim's own
   row, and 31 of the first pass's 65 moves (2026-11-11) match by neither, so a pass logs its
   notes as `External claims ({source} {claim id};...): ...`. Its `from` and `to` make it `up`, `down`
   or `held` (reassessed, stage kept). A fact with no such row called for no reassessment:
   `agrees`, the cell already stood where the fact puts it. A claim touching cells both ways
   is `mixed`.

`agreed` in the summary is `agrees` plus `held`. Cells are counted too, since several claims can
move one cell: a cell that moved more than once is counted by its first `from` and last `to`.
**History rows naming the source in their note but matched to no claim are printed**, so a move
logged without its evidence row is seen rather than lost from the count.

Exit: 0 counted, 2 an unknown source.
"""
from __future__ import annotations

import collections
import csv
import glob
import os
import sys

CORPUS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAIMS = os.path.join(CORPUS, "reference", "external", "claims.csv")
OUT = os.path.join(CORPUS, "corpus-logs", "external-tally-{}.csv")
FIELDS = ["claim", "iso3", "item", "study", "fit", "outcome", "effect", "cells", "row_ids", "note"]

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def stage(v: str) -> int:
    v = (v or "").strip()
    return int(v) if v.isdigit() else 0          # "no evidence" sits below rung 1


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.split("\n\n")[1])
        return 2
    src = argv[0]
    claims = [c for c in rows(CLAIMS) if c["source"] == src]
    if not claims:
        print(f"{src}: no claims in {os.path.relpath(CLAIMS, CORPUS)}")
        return 2
    edition = max(c["edition"] for c in claims)

    ledger, history = [], {}
    for path in sorted(glob.glob(os.path.join(CORPUS, "maturity", "*", "external.csv"))):
        sid = os.path.basename(os.path.dirname(path))
        mine = [dict(r, study=sid) for r in rows(path) if r["source"] == src]
        if not mine:
            continue
        ledger += mine
        hp = os.path.join(CORPUS, "outputs", "maturity", sid, "history.csv")
        history[sid] = [h for h in rows(hp) if h["date"] >= edition] if os.path.exists(hp) else []

    used = set()
    out = []
    for r in ledger:
        effect, cells = "", []
        if r["outcome"] == "fact":
            ids = set(filter(None, r["row_ids"].split(";")))
            for i, h in enumerate(history[r["study"]]):
                if h["kind"] == "fact" and h["iso3"] == r["iso3"] and (
                        r["claim"] in h["note"] or ids & set(h["sources"].split(";"))):
                    used.add((r["study"], i))
                    d = stage(h["to"]) - stage(h["from"])
                    cells.append(("up" if d > 0 else "down" if d < 0 else "held", h))
            kinds = {k for k, _ in cells}
            effect = ("agrees" if not kinds else "mixed" if {"up", "down"} <= kinds
                      else "up" if "up" in kinds else "down" if "down" in kinds else "held")
        out.append({"claim": r["claim"], "iso3": r["iso3"], "item": r["item"], "study": r["study"],
                    "fit": r["fit"], "outcome": r["outcome"], "effect": effect,
                    "cells": ";".join(f"{h['indicator_id']} {h['from']}>{h['to']}" for _, h in cells),
                    "row_ids": r["row_ids"], "note": r["note"]})

    on_study = [c for c in claims if c["studies"] and c["fit"] not in ("", "none")]
    print(f"{src}, edition {edition}")
    print(f"  extracted   {len(claims):>6}  claims, {len({c['iso3'] for c in claims})} countries")
    print(f"  comparable  {len(on_study):>6}  on a study; {len(claims) - len(on_study)} with no indicator of ours")
    print(f"  in ledgers  {len(out):>6}  claim-study pairs")
    oc = collections.Counter(r["outcome"] for r in out)
    for k in ("open", "superseded", "continental", "read-before", "nothing", "fact"):
        if oc[k]:
            print(f"    {k:<12}{oc[k]:>6}")
    ec = collections.Counter(r["effect"] for r in out if r["outcome"] == "fact")
    if ec:
        print(f"  facts: agreed {ec['agrees'] + ec['held']} ({ec['agrees']} without reassessment, "
              f"{ec['held']} reassessed and held), up {ec['up']}, down {ec['down']}"
              + (f", mixed {ec['mixed']}" if ec["mixed"] else ""))

    moved = {}
    for sid, hs in history.items():
        for i, h in enumerate(hs):
            if (sid, i) in used:
                key = (sid, h["iso3"], h["indicator_id"])
                first = moved.get(key, (h["from"], h["to"]))[0]
                moved[key] = (first, h["to"])
    cc = collections.Counter("up" if stage(t) > stage(f) else "down" if stage(t) < stage(f) else "held"
                             for f, t in moved.values())
    print(f"  cells: {len(moved)} reassessed, {cc['up']} up, {cc['down']} down, {cc['held']} held")

    stray = [(sid, h) for sid, hs in history.items() for i, h in enumerate(hs)
             if (sid, i) not in used and h["kind"] == "fact" and f"({src}" in h["note"]]
    for sid, h in stray:
        print(f"  UNMATCHED {sid} {h['iso3']} {h['indicator_id']} {h['from']}>{h['to']}: no claim's row in {h['sources']}")

    path = OUT.format(src)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: (r["iso3"], r["study"], r["item"])))
    print(f"  -> {os.path.relpath(path, CORPUS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
