#!/usr/bin/env python3
"""search-yield.py — of each rebuild's searches, how many moved a cell (strategic review 9, R220).

    python scripts/search-yield.py            the last 40 nights of rebuilds, printed
    python scripts/search-yield.py --write    and filed in `corpus-logs/maturity-review.csv`

One search is one country, searched on every question of the ladder (`MATURITY-UPDATE.md`, step 8).
It moved a cell when a document it staged was admitted by ingest and then named as a source of a
stage change logged in that study's `history.csv` after the search. The columns are `searched`
(countries), `search_admitted` (documents), `search_moved` (searches that moved a cell).

**Settled after four nights**: the sweep pulls the batch the next night and the cycle reads the
arrivals the night after. A younger search is printed as `open` and not filed. A later search of the
same study overwrites its row, so review 10's month is read from the log line this prints and git.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("ss", os.path.join(HERE, "status-stage.py"))
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)
REVIEW = os.path.join(ROOT, "corpus-logs", "maturity-review.csv")
INDEX = r"C:\OSINT\lookups\raw-url-index.csv"
COLS = ["searched", "search_admitted", "search_moved"]


def rows(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    held = {r["url_normalized"]: os.path.basename(r["file"])[:-3] for r in rows(INDEX)}
    review = rows(REVIEW)
    today, out = dt.date.today(), []
    for r in review:
        d = os.path.join(ROOT, "maturity", r["study"])
        try:
            when = json.load(open(os.path.join(d, "study.json"), encoding="utf-8")).get("searched") or ""
        except OSError:
            continue
        staged = rows(os.path.join(d, "search", "staged.csv"))
        if not when or when != r["last_reviewed"] or (today - dt.date.fromisoformat(when)).days > 40:
            continue
        n = len({x["iso3"] for x in rows(os.path.join(d, "search", "searched.csv"))})
        slugs = {}
        for s in staged:
            slug = held.get(ss.norm(s["url"]))
            if slug:
                slugs.setdefault(s["iso3"], set()).add(slug)
        evidence = {iso: {e["row_id"]: e["source_slug"] for e in rows(os.path.join(d, "evidence", iso, "evidence.csv"))}
                    for iso in slugs}
        moved = set()
        for h in rows(os.path.join(ROOT, "outputs", "maturity", r["study"], "history.csv")):
            if h["date"] <= when or h["from"] == h["to"] or h["kind"] in ("ladder", "ruling"):
                continue
            src = {evidence.get(h["iso3"], {}).get(s.strip(), s.strip()) for s in h["sources"].split(";")}
            if src & slugs.get(h["iso3"], set()):
                moved.add(h["iso3"])
        young = (today - dt.date.fromisoformat(when)).days < 4
        out.append((when, r["study"], n, len(staged), sum(map(len, slugs.values())), len(moved), young))
        if not young:
            r.update(zip(COLS, (n, out[-1][4], len(moved))))
    out.sort()
    print("searched    study                      searches  staged  admitted  moved a cell")
    for w, s, n, st, ad, mv, y in out:
        print(f"{w}  {s:26}{n:>8}{st:>8}{ad:>10}{'open' if y else mv:>14}")
    done = [o for o in out if not o[6]]
    t = [sum(o[i] for o in done) for i in (2, 3, 4, 5)]
    if done:
        print(f"{len(done)} rebuilds settled: {t[0]:,} searches, {t[1]:,} staged, {t[2]:,} admitted, {t[3]:,} moved a cell ({t[3] / max(t[0], 1):.1%})")
    if "--write" in sys.argv and review:
        fields = list(rows(REVIEW)[0]) + [c for c in COLS if c not in rows(REVIEW)[0]]
        with open(REVIEW, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, restval="", lineterminator="\n")
            w.writeheader()
            w.writerows(review)
    return 0


if __name__ == "__main__":
    sys.exit(main())
