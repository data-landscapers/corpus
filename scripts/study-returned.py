#!/usr/bin/env python3
r"""study-returned.py — what ingest admitted of a study's handover, and whether Phase 2 may open.

    python scripts/study-returned.py health

`maturity/documentation/maturity-study-method.md` §6. Corpus hands candidates over and never
writes to `raw/`; **a found document counts only once it has come back through ingest**, so
between the phases the one question is which did.

**The gate comes first, and the script refuses rather than reports when it is shut.** Phase 2
waits on two things, both read from where they are written:

1. the sweep cycle has pulled the handover: `C:\OSINT\prepared\maturity-study-{id}\`
   no longer carries `READY`, and
2. `cycle-manifest.json` was written after the pull, so the copy of `lookups/` being read is
   one made after ingest finished with the batch.

**The pull's time is the folder's own**: removing `READY` is the last change the pull makes
to it. Until 2026-12-02 the gate read an `osint-notes` delivery note instead, retired with
the notes (CORPUS housekeeping 111). A manifest older than the pull still opens the gate when
`lookups/` already holds the batch: at least half the staged URLs resolve, which a copy made
before the ingest cannot show, because staging screened every one of them as unheld.

A run before either holds would mark every document `not-returned` against an index that
could not yet contain it, and the gaps would be searched again.

Then every row of `maturity/{id}/search/staged.csv` is looked up by URL, normalised as
`status-stage.py` normalises it (the index holds addresses percent-decoded), in the
mirror's `lookups/raw-url-index.csv` and `lookups/rejected-urls.csv`, and
`maturity/{id}/search/returned.csv` records the outcome:

- `admitted`     — held; `slug` names the record, which joins the Phase 2 reading;
- `rejected`     — ingest declined it; `reason` is ingest's;
- `not-returned` — in neither. Not found, and its gap stands.

Exit: 0 written, 2 the gate is shut or a file is missing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osint_lib   # noqa: E402
import status_lib  # noqa: E402
import study_lib   # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "status_stage", os.path.join(os.path.dirname(os.path.abspath(__file__)), "status-stage.py"))
ss = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ss)

URL_INDEX = os.path.join(osint_lib.MIRROR, "lookups", "raw-url-index.csv")
REJECTED = os.path.join(osint_lib.MIRROR, "lookups", "rejected-urls.csv")


def pulled_at(folder: str) -> dt.datetime | None:
    """When the pull took `READY` away: the handover folder's own modification time."""
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(folder), dt.timezone.utc)
    except OSError:
        return None


def manifest_written(path: str) -> dt.datetime | None:
    try:
        with open(path, encoding="utf-8") as fh:
            stamp = json.load(fh).get("written_utc", "")
        return dt.datetime.strptime(stamp, osint_lib.TS).replace(tzinfo=dt.timezone.utc)
    except (OSError, ValueError):
        return None


def gate(folder: str, manifest: str, resolved: float = 0.0) -> str:
    """Why Phase 2 may not open yet, or an empty string. `folder` is the study's handover in
    `prepared/`; `resolved` is the share of staged URLs the lookups already hold."""
    if not os.path.isdir(folder):
        return f"there is no handover at {folder}"
    if os.path.exists(os.path.join(folder, "READY")):
        return f"{folder} still carries READY, so the sweep cycle has not pulled it"
    pulled, written = pulled_at(folder), manifest_written(manifest)
    if pulled is None:
        return f"the pull's time cannot be read from {folder}"
    if written is None:
        return f"the cycle manifest cannot be read at {manifest}"
    if written <= pulled and resolved < 0.5:
        return (f"the manifest was last written {written:%Y-%m-%d %H:%M} UTC and the handover "
                f"pulled {pulled:%Y-%m-%d %H:%M} UTC, so this copy of lookups/ predates the ingest")
    return ""


def outcomes(staged: list[dict], held: dict[str, str], rejected: dict[str, str]) -> list[dict]:
    out = []
    for row in staged:
        key = ss.norm(row.get("url", ""))
        if key in held:
            slug = os.path.splitext(os.path.basename(held[key]))[0]
            out.append({**row, "outcome": "admitted", "slug": slug, "reason": ""})
        elif key in rejected:
            out.append({**row, "outcome": "rejected", "slug": "", "reason": rejected[key]})
        else:
            out.append({**row, "outcome": "not-returned", "slug": "", "reason": ""})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="What ingest admitted of a study's handover.")
    ap.add_argument("study")
    ap.add_argument("--handover", default=status_lib.HANDOVER, help="the folder holding prepared/")
    a = ap.parse_args(argv)

    search = os.path.join(study_lib.study_dir(a.study), "search")
    staged = study_lib.read_csv(os.path.join(search, "staged.csv"))
    if not staged:
        print(f"study-returned: no rows in {os.path.join(search, 'staged.csv')}.")
        return 2
    index, declined = study_lib.read_csv(URL_INDEX), study_lib.read_csv(REJECTED)
    rows = outcomes(staged, {r["url_normalized"]: r["file"] for r in index},
                    {r["url_normalized"]: r.get("reason", "") for r in declined})
    resolved = sum(1 for r in rows if r["outcome"] != "not-returned") / len(rows)
    shut = gate(os.path.join(a.handover, "prepared", f"maturity-study-{a.study}"),
                osint_lib.MANIFEST, resolved)
    if shut:
        print(f"study-returned: Phase 2 waits - {shut}.")
        return 2
    if not index:
        print(f"study-returned: the URL index is empty or missing at {URL_INDEX}.")
        return 2

    study_lib.write_csv(os.path.join(search, "returned.csv"), study_lib.RETURNED_FIELDS, rows)
    count = {k: sum(1 for r in rows if r["outcome"] == k)
             for k in ("admitted", "rejected", "not-returned")}
    print(f"study-returned: {a.study} - {len(rows)} handed over: {count['admitted']} admitted, "
          f"{count['rejected']} rejected, {count['not-returned']} not returned.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
