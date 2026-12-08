#!/usr/bin/env python3
r"""usage.py — plan usage, one row a poll and one a day, in `corpus-manage/usage.csv` (Bill, 2026-12-02).

    python scripts/usage.py handover    CYCLE's first act: the sweep is done, CORPUS starts
    python scripts/usage.py end         CYCLE's last act: CORPUS is done
    python scripts/usage.py prereset    just before the weekly reset (Windows task, Thursday)

Columns, newest row first. Percentages are points of the one account's week.

- **Poll** — `Start` is the sweep's opening reading (OSINT's cycle manifest), `OSINT usage` runs
  from it to the handover, `CORPUS usage` from the handover to `End`. Anything else used on the
  account meanwhile counts here too.
- **Day** — from the last poll's `End` to this poll's `Start`, all of it logged to CORPUS. No time
  is given: readings cannot say how long anyone worked.
- **Budget** — 14 points a day from Friday: Friday 14 up to Thursday 98. The week turns at
  Thursday 19:00 UTC. A poll always finishes the day after it starts, so its row carries that
  next day's budget *(Bill, 2026-12-06)*.
- A blank is not known; `~` is an estimate.

Exit: 0 always; an unreadable endpoint leaves blanks and never stops a cycle.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANAGE = os.path.join(ROOT, "corpus-manage")
OUT = os.path.join(MANAGE, "usage.csv")
PENDING = os.path.join(ROOT, "corpus-logs", ".usage-handover")
PRERESET = os.path.join(ROOT, "corpus-logs", ".usage-prereset")
MANIFEST = r"C:\OSINT\cycle-manifest.json"
FIELDS = ["Date", "Type", "Start", "OSINT usage", "OSINT time", "CORPUS usage", "CORPUS time",
          "End", "Budget"]
STAMP = "%Y-%m-%d %H:%M"


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, second=0, microsecond=0)


def read_week() -> float | None:
    spec = importlib.util.spec_from_file_location("usage_log", os.path.join(ROOT, "scripts", "usage-log.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.reading()[0]


def pct(v) -> str:
    return "" if v is None else f"{v:.0f}"


def num(s: str) -> float | None:
    try:
        return float(s.lstrip("~"))
    except ValueError:
        return None


def used(start, end, before_reset=None) -> str:
    """Points between two readings. Across a reset: what was used before it, if read, plus `end`."""
    if start is None or end is None:
        return ""
    if before_reset is not None and before_reset >= start:
        return pct(before_reset - start + end)
    return pct(end - start) if end >= start else "~" + pct(end)


def span(a: dt.datetime, b: dt.datetime) -> str:
    minutes = max(0, int((b - a).total_seconds() // 60))
    return f"{minutes // 60}:{minutes % 60:02d}"


def budget(at: dt.datetime) -> str:
    """`at` is UTC. Thursday after the reset is already Friday's week."""
    day = (at.weekday() - 4) % 7 + 1          # Friday 1 .. Thursday 7
    if at.weekday() == 3 and at.hour >= 19:
        day = 1
    return str(14 * day)


def finish_budget(began: dt.datetime) -> str:
    """A poll's budget: the day after it started, read at noon, before any Thursday reset."""
    nxt = dt.datetime.strptime(local_date(began), "%Y-%m-%d") + dt.timedelta(days=1, hours=12)
    return budget(nxt)


def rows() -> list[dict]:
    if not os.path.exists(OUT):
        return []
    with open(OUT, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def save(table: list[dict], what: str) -> None:
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(table)
    if os.path.normcase(OUT) != os.path.normcase(os.path.join(ROOT, "corpus-manage", "usage.csv")):
        return                                 # a test's file is not committed
    for args in (["add", "--", "usage.csv"], ["commit", "-q", "-m", f"CORPUS usage: {what}", "--", "usage.csv"],
                 ["push", "-q"]):
        p = subprocess.run(["git", "-C", MANAGE, *args], capture_output=True, text=True, errors="replace")
        if p.returncode:
            print(f"usage: git {args[0]} failed: {p.stderr.strip()[:200]}")
            return


def sweep_start(now: dt.datetime) -> tuple[dt.datetime | None, float | None]:
    """The opening reading of the sweep that has just closed; none if it is over 18 hours old."""
    try:
        with open(MANIFEST, encoding="utf-8") as fh:
            s = json.load(fh)["usage"]["start"]
        at = dt.datetime.strptime(s["time_utc"], STAMP)
    except (OSError, KeyError, TypeError, ValueError):
        return None, None
    if now - at > dt.timedelta(hours=18):
        return None, None
    return at, s.get("seven_day")


def local_date(utc: dt.datetime) -> str:
    return utc.replace(tzinfo=dt.timezone.utc).astimezone().strftime("%Y-%m-%d")


def stored(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def handover(now: dt.datetime, week: float | None) -> None:
    began, start = sweep_start(now)
    table = rows()
    date = local_date(began or now)
    if stored(PENDING).get("sweep") == (began and began.strftime(STAMP)) and began:
        print("usage: this sweep's handover is already recorded")
        return
    last = next((r for r in table if r["Type"] == "Poll"), None)
    if last and began and num(last["End"]) is not None:
        before = num(last["End"])
        pre = stored(PRERESET)
        day = {"Date": date,
               "Type": "Day", "Start": pct(before), "CORPUS usage": used(before, start, pre.get("week")),
               "End": pct(start), "Budget": budget(began)}
        table.insert(0, day)
        if os.path.exists(PRERESET):
            os.remove(PRERESET)
    table.insert(0, {"Date": date, "Type": "Poll", "Start": pct(start),
                     "OSINT usage": used(start, week),
                     "OSINT time": span(began, now) if began else "", "Budget": finish_budget(began or now)})
    with open(PENDING, "w", encoding="utf-8") as fh:
        json.dump({"sweep": began and began.strftime(STAMP), "at": now.strftime(STAMP), "week": week}, fh)
    save(table, "handover")
    print(f"usage: handover at {pct(week) or 'n/a'}%")


def end(now: dt.datetime, week: float | None) -> None:
    pending = stored(PENDING)
    table = rows()
    row = next((r for r in table if r["Type"] == "Poll"), None)
    if not pending or row is None or row.get("End"):
        print("usage: no handover is open, nothing to close")
        return
    row["CORPUS usage"] = used(pending.get("week"), week)
    row["CORPUS time"] = span(dt.datetime.strptime(pending["at"], STAMP), now)
    row["End"] = pct(week)
    save(table, "poll closed")
    print(f"usage: poll closed at {pct(week) or 'n/a'}%")


def main(argv: list[str]) -> int:
    what = argv[0] if argv else ""
    if what not in ("handover", "end", "prereset"):
        print(__doc__)
        return 0
    now, week = utcnow(), read_week()
    if what == "prereset":
        with open(PRERESET, "w", encoding="utf-8") as fh:
            json.dump({"at": now.strftime(STAMP), "week": week}, fh)
        print(f"usage: pre-reset reading {pct(week) or 'n/a'}%")
        return 0
    (handover if what == "handover" else end)(now, week)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
