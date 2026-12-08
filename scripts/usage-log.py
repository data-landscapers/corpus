#!/usr/bin/env python3
r"""usage-log.py — the account's weekly plan usage, read live (Bill, 2026-11-30).

    python scripts/usage-log.py         print the reading

The reading is the one Claude Code's `/usage` shows (`api.anthropic.com/api/oauth/usage`, with
this machine's login). `reading()` is what `usage.py`, `log-line.py` and `poll-loop.py` import.
It logs nothing: `corpus-manage/usage.csv` (`usage.py`) is the record, and the CSV this once kept went
with housekeeping 118 *(Bill, 2026-12-04)*. An unreadable endpoint returns `None` and never
stops a run: the endpoint is undocumented.

Exit: 0 always.
"""
from __future__ import annotations

import json
import pathlib
import sys
import urllib.request

URL = "https://api.anthropic.com/api/oauth/usage"


def reading() -> tuple[float | None, str]:
    """(seven-day percent or None, resets_at as 'YYYY-MM-DD HH:MM' UTC or '')."""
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
    except Exception as e:  # noqa: BLE001 — an undocumented endpoint; never stop a run
        print(f"usage-log: unreadable ({type(e).__name__}: {e})", file=sys.stderr)
        return None, ""


def main() -> int:
    week, resets = reading()
    print(f"usage {'n/a' if week is None else f'{week:.0f}%'}" + (f", resets {resets} UTC" if resets else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
