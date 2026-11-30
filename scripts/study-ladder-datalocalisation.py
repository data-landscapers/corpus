#!/usr/bin/env python3
r"""study-ladder-datalocalisation.py — the data localisation study's four questions, counted.

    python scripts/study-ladder-datalocalisation.py --as-at 2026-09-30
    python scripts/study-ladder-datalocalisation.py --as-at 2026-09-30 --dry

`maturity/documentation/maturity-study-method.md` §7, as
`study-ladder-cloudstrategy.py` does it. The ladder is
`maturity-study-datalocalisation.md` §2 and §3:

1. **A rule, or one being written**: a `standing` of `draft`, `in-force` or `ended`.
2. **In force**: the newest of the `in-force` and `ended` facts is `in-force`, however
   old; an `ended` of the same date wins. A later `draft` does not undo it: a draft beside
   a rule in force is a further rule being written.
3. **An enforcer is named**: a `use` of `enforcer`, of any age.
4. **The rule has been applied in the last three years**: a `use` of `applied` dated
   inside them.

A `use` fact lifts nothing where the rule on record has ended or is only a draft: the
ladder puts both at stage 2.
**Each step of the ladder must be met to progress** *(Bill, 2026-11-09, message 114)*: a later
yes no longer answers the earlier ones, and a cell takes the last rung its evidence reaches
without a gap. Stage 1 is a `standing` of `none` dated inside three years with no rule or
draft on record. A fact dated after the as-at sets nothing. A year or a month stands for
its last day.

`corrections.csv`, where the parent's reading removed or revalued a row, is applied to
`evidence.csv` first, once. Writes each `stage.json` and `ladder-test.csv`.

Exit: 0 written, 2 the study cannot be read.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study_lib  # noqa: E402

STUDY = "datalocalisation"
GAPS = {
    "5": "Nothing on the four questions.",
    "4": "No source from the last three years naming an organisation ordered, penalised or "
         "exempted under the rule, or counting those that have moved data to comply, is held.",
    "3": "No source found names a body that enforces the rule: a regulator, agency or ministry "
         "unit that checks compliance or grants exemptions.",
    "2": "No source found says a rule that data must be kept in the country is in force.",
    "1": "",
}


def last_day(as_of: str) -> dt.date:
    p = [int(x) for x in as_of.split("-")]
    if len(p) == 1:
        return dt.date(p[0], 12, 31)
    if len(p) == 2:
        return dt.date(p[0], p[1], calendar.monthrange(p[0], p[1])[1])
    return dt.date(*p)


def correct(rows: list[dict], fixes: list[dict]) -> tuple[list[dict], int]:
    by_id = {f"{f['iso3']}-{f['n']}": f for f in fixes}
    out, changed = [], 0
    for r in rows:
        f = by_id.get(r["row_id"])
        if f and f["action"] == "removed":
            changed += 1
            continue
        if f and f["action"].startswith("revalued: ") and r["value"] != f["action"].split(": ", 1)[1]:
            r, changed = {**r, "value": f["action"].split(": ", 1)[1]}, changed + 1
        out.append(r)
    return out, changed


def stage(rows: list[dict], as_at: dt.date) -> dict:
    def when(r: dict) -> dt.date:
        # A year or a month from a source published by the as-at is inside it (stager brief).
        d = last_day(r["as_of"])
        if (d > as_at and r["date_precision"] != "day" and r["source_slug"][:10] <= as_at.isoformat()
                and r["as_of"] <= as_at.isoformat()[:len(r["as_of"])]):
            return as_at
        return d
    live = [(when(r), r) for r in rows if when(r) <= as_at]
    live.sort(key=lambda p: (p[0], p[1]["value"] == "ended"), reverse=True)
    three = study_lib.months_back(as_at, 36)
    pick = lambda aspect, values, since=None, n=2: [  # noqa: E731
        r["row_id"] for d, r in live if r["aspect"] == aspect and r["value"] in values
        and (since is None or d >= since)][:n]
    settled = [r for d, r in live if r["aspect"] == "standing" and r["value"] in ("in-force", "ended")]
    running = bool(settled) and settled[0]["value"] == "in-force"
    policy = pick("standing", ("in-force",)) if running else []
    ended = [] if running else [r["row_id"] for r in settled][:2]
    draft = pick("standing", ("draft",))
    named = pick("use", ("enforcer",))
    moved = pick("use", ("applied",), three)
    none = pick("standing", ("none",), three)
    if not rows:
        return {"stage": "no evidence", "standing": "", "use": "", "sources": [],
                "gaps": "Nothing found names a rule that data must be kept in the country, or "
                        "says there is none."}
    if running and named and moved:
        s, src = "5", moved + named[:1] + policy[:1]
    elif running and named:
        s, src = "4", named + policy[:1]
    elif running:
        s, src = "3", policy
    elif ended or draft:
        s, src = "2", (draft[:1] + ended[:1]) if draft else ended
    elif none:
        s, src = "1", none
    else:
        return {"stage": "unplaced", "standing": "", "use": "", "sources": [],
                "gaps": "No rule or draft is on record, and no source dated in the last three "
                        "years says the country has neither."}
    return {"stage": s, "sources": list(dict.fromkeys(src)), "gaps": GAPS[s],
            "standing": "in-force" if s in "345" else "none" if s == "1" else "draft" if draft else "ended",
            "use": "applied" if s == "5" else "enforcer" if s == "4" else ""}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Stage the data localisation study from its answers.")
    ap.add_argument("--as-at", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    try:
        study_lib.load(STUDY)
    except study_lib.StudyError as e:
        print(f"study-ladder: {e}")
        return 2
    as_at = dt.date.fromisoformat(a.as_at)
    base = os.path.join(study_lib.study_dir(STUDY), "evidence")
    fixes = study_lib.read_csv(os.path.join(study_lib.study_dir(STUDY), "corrections.csv"))
    test, count = [], {}
    for iso in sorted(study_lib.countries()):
        path = os.path.join(base, iso, "evidence.csv")
        rows, changed = correct(study_lib.read_csv(path), [f for f in fixes if f["iso3"] == iso])
        if changed and not a.dry:
            study_lib.write_csv(path, study_lib.EVIDENCE_FIELDS, rows)
        cell = stage(rows, study_lib.counted_at(os.path.join(base, iso, "stage.json"), as_at))
        count[cell["stage"]] = count.get(cell["stage"], 0) + 1
        line = {"sub_indicator": "rule", "stage": cell["stage"], "standing": cell["standing"],
                "use": cell["use"], "cap": "", "flags": "",
                "stage_sources": ";".join(cell["sources"]), "gaps": cell["gaps"],
                "note": "Counted from the four questions by study-ladder-datalocalisation.py."}
        test.append({"iso3": iso, **{k: line[k] for k in ("stage", "standing", "use", "stage_sources")}})
        if a.dry:
            continue
        os.makedirs(os.path.join(base, iso), exist_ok=True)
        study_lib.write_stage(os.path.join(base, iso, "stage.json"), iso, [line])
    if not a.dry:
        study_lib.write_csv(os.path.join(study_lib.study_dir(STUDY), "ladder-test.csv"),
                            ["iso3", "stage", "standing", "use", "stage_sources"], test)
    print("study-ladder: " + ", ".join(f"{k}: {count[k]}" for k in sorted(count, reverse=True))
          + (" (dry run, nothing written)." if a.dry else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
