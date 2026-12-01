#!/usr/bin/env python3
r"""usage-log.py — CORPUS's weekly plan usage, read and logged (Bill, 2026-11-30).

    python scripts/usage-log.py run [--quiet]     log a reading if the last is 4 hours old or more
    python scripts/usage-log.py now               log a reading whatever the last one's age

The reading is the one Claude Code's `/usage` shows, from the same endpoint OSINT's own
`usage-log.py` reads (`api.anthropic.com/api/oauth/usage`, with this machine's login). CORPUS's
account is not OSINT's: its week resets on its own clock, which each row carries.

`logs/usage-log.csv`, oldest first: `date`, `time_utc`, `seven_day` (percent, one decimal, or
`n/a`), `resets_at` (UTC), `source` (`reading`, or `estimate` for the backfill of 30 November:
tokens since the week's reset at 68.1M a point, R175). `poll-loop.py` calls `run` at every tick, so a night logs about three
readings: the first tick, one in the small hours and the morning one `usage-table.py` reads.
The cycle commits the file with the analytics (`CYCLE.md` step 1a). An unreadable endpoint is
logged as `n/a` and never stops the poll: the endpoint is undocumented.

Exit: 0 always.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "usage-log.csv")
FIELDS = ["date", "time_utc", "seven_day", "resets_at", "source"]
URL = "https://api.anthropic.com/api/oauth/usage"
EVERY = dt.timedelta(hours=4)


def reading() -> tuple[float | None, str]:
    try:
        creds = pathlib.Path.home() / ".claude" / ".credentials.json"
        token = json.loads(creds.read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
        req = urllib.request.Request(URL, headers={"Authorization": f"Bearer {token}",
                                                   "anthropic-beta": "oauth-2025-04-20"})
        with urllib.request.urlopen(req, timeout=30) as r:
            week = json.load(r).get("seven_day") or {}
        util = week.get("utilization")
        resets = (week.get("resets_at") or "")[:16].replace("T", " ")
        return (float(util) if util is not None else None), resets
    except Exception as e:  # noqa: BLE001 — an undocumented endpoint; never stop the poll
        print(f"usage-log: unreadable ({type(e).__name__}: {e})", file=sys.stderr)
        return None, ""


def last() -> dt.datetime | None:
    if not os.path.exists(LOG):
        return None
    rows = list(csv.DictReader(open(LOG, encoding="utf-8", newline="")))
    if not rows:
        return None
    return dt.datetime.fromisoformat(f"{rows[-1]['date']}T{rows[-1]['time_utc']}+00:00")


def last_failed() -> bool:
    """The newest row is `n/a`. **A failed reading is retried at the next tick, not in four
    hours** *(2026-12-01: the 22:05 reading failed on a login no session had refreshed, and the
    night's table was left one reading short)*; a run of failures logs one `n/a` row, not one a tick."""
    if not os.path.exists(LOG):
        return False
    rows = list(csv.DictReader(open(LOG, encoding="utf-8", newline="")))
    return bool(rows) and rows[-1]["seven_day"] == "n/a"


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "run"
    now = dt.datetime.now(dt.timezone.utc)
    prior, failed = last(), last_failed()
    if cmd == "run" and prior and now - prior < EVERY and not failed:
        return 0
    week, resets = reading()
    if week is None and failed:
        return 0
    new = not os.path.exists(LOG)
    with open(LOG, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow({"date": now.strftime("%Y-%m-%d"), "time_utc": now.strftime("%H:%M"),
                    "seven_day": "n/a" if week is None else f"{week:.1f}", "resets_at": resets,
                    "source": "reading"})
    print(f"usage {'n/a' if week is None else f'{week:.0f}%'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
