#!/usr/bin/env python3
r"""usage-table.py — OSINT's and CORPUS's weekly plan usage against budget, one table (Bill, 2026-11-30).

    python scripts/usage-table.py            write the share's usage-budget.md, at its root
    python scripts/usage-table.py --print    print it instead

**Usage** is a side's weekly plan usage, as `/usage` shows it. **Budget** is where it should be
by the morning: 14 points for each day of the side's week. CORPUS's week runs Friday to
Thursday (Friday 14 … Thursday 98; the status line's rule, Bill 2026-10-26); OSINT's runs
Sunday to Saturday (the share's `osint-daily-usage-targets.md`). Each side is on its own account.

A day's **usage** is the side's last reading from 12:00 the day before to 09:00 UTC; its **night** is
that less the first reading in the same span, or the usage itself where the week reset between.
A CORPUS row whose `source` is `estimate` is printed with `~`: tokens at the account's own ratio,
for the days before readings were logged.

CORPUS's readings are its own `logs/usage-log.csv` (`usage-log.py`). OSINT's come through the
share, `documentation/usage-osint.csv`, which OSINT writes; no Corpus script reads OSINT's
`logs/`. Fourteen days, newest first.

**Both 7d** is the one-account test *(Bill, 2026-11-30: can both sides run a normal week on one
plan at about 80%?)*: what OSINT and CORPUS each used in the seven days to that morning's 09:00,
added. A side's use is the sum of its readings' rises, a fall counting as a reset and adding the
reading itself; what a side used between its last reading and a reset is lost, so it reads low.
It assumes both accounts are on the same plan, which puts their points on one scale.

**One account from `MERGED`** *(Bill, 2026-12-02)*: OSINT runs on CORPUS's laptop and account, so
its readings from then are this account's. Its night column still brackets OSINT's own night;
its budget follows CORPUS's week; both 7d counts OSINT's old account only up to `MERGED`.
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.environ.get("CORPUS_OSINT_XFER", r"C:\corpus-osint-xfer")
CORPUS_LOG = os.path.join(ROOT, "logs", "usage-log.csv")
OSINT_LOG = os.path.join(SHARE, "documentation", "usage-osint.csv")
OUT = os.path.join(SHARE, "usage-budget.md")
FIRST_DAY = {"OSINT": 6, "CORPUS": 4}   # weekday() of a week's day 1: Sunday, Friday
DAYS = 14
MERGED = dt.datetime(2026, 12, 2, 12, 0)   # OSINT's readings after this are CORPUS's account


def num(v: str) -> float | None:
    try:
        return float(v.strip().rstrip("%"))
    except (ValueError, AttributeError):
        return None


def readings(side: str) -> list[tuple[dt.datetime, float]]:
    out = []
    if side == "CORPUS" and os.path.exists(CORPUS_LOG):
        for r in csv.DictReader(open(CORPUS_LOG, encoding="utf-8", newline="")):
            v = num(r["seven_day"])
            if v is not None:
                out.append((dt.datetime.fromisoformat(f"{r['date']}T{r['time_utc']}"), v,
                            r.get("source") == "estimate"))
    if side == "OSINT" and os.path.exists(OSINT_LOG):
        for r in csv.DictReader(open(OSINT_LOG, encoding="utf-8-sig", newline="")):
            v = num(r.get("7d usage", ""))
            if v is not None:
                out.append((dt.datetime.fromisoformat(f"{r['Date']}T{r['Time (UTC)']}"), v, False))
    return sorted(out)


def budget(side: str, day: dt.date) -> int:
    if side == "OSINT" and day > MERGED.date():
        side = "CORPUS"
    return ((day.weekday() - FIRST_DAY[side]) % 7 + 1) * 14


def cells(side: str, rs, day: dt.date) -> list[str]:
    """The night's readings, noon the day before to 09:00: the last is the day's usage, and the
    night is the last less the first, or the last itself where the week reset between."""
    a = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(12, 0))
    b_ = dt.datetime.combine(day, dt.time(9, 0))
    night = [(v, est) for t, v, est in rs if a <= t < b_]
    b = budget(side, day)
    if not night:
        return ["", str(b), ""]
    (first, _), (m, est) = night[0], night[-1]
    used = "" if len(night) < 2 else f"{m - first:.0f}" if m >= first else f"{m:.0f}"
    tilde = "~" if est else ""
    mark = f"**{tilde}{m:.0f}**" if m > b else f"{tilde}{m:.0f}"
    return [mark, str(b), (tilde + used) if used else ""]


def used(rs, a: dt.datetime, b: dt.datetime) -> float | None:
    """Points a side used from `a` to `b`, from its readings' rises; None unless a reading falls in the
    day before `a`, since a window not covered from its start would read low."""
    prior = [v for t, v, _ in rs if a - dt.timedelta(days=1) <= t < a][-1:]
    span = prior + [v for t, v, _ in rs if a <= t < b]
    if not prior or len(span) < 2:      # no reading near the start: the window is not covered
        return None
    return sum((y - x) if y >= x else y for x, y in zip(span, span[1:]))


def both(rs, day: dt.date) -> str:
    b = dt.datetime.combine(day, dt.time(9, 0))
    a = b - dt.timedelta(days=7)
    got = [used(rs["OSINT"], a, min(b, MERGED)) if a < MERGED else 0.0, used(rs["CORPUS"], a, b)]
    if None in got:
        return ""
    v = sum(got)
    return f"**{v:.0f}**" if v > 80 else f"{v:.0f}"


def table() -> str:
    today = dt.datetime.now(dt.timezone.utc).date()
    rs = {s: readings(s) for s in ("OSINT", "CORPUS")}
    lines = [
        "| day | OSINT usage | OSINT budget | OSINT night | CORPUS usage | CORPUS budget | CORPUS night | both 7d |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for i in range(DAYS):
        d = today - dt.timedelta(days=i)
        row = [d.strftime("%a %d %b")] + cells("OSINT", rs["OSINT"], d) + cells("CORPUS", rs["CORPUS"], d) + [both(rs, d)]
        lines.append("| " + " | ".join(row) + " |")
    latest = {s: (rs[s][-1] if rs[s] else None) for s in rs}
    now = "; ".join(f"{s} {x[1]:.0f}% at {x[0]:%d %b %H:%M}" for s, x in latest.items() if x)
    return (
        "---\ntype: log\ntitle: Usage and budget, OSINT and CORPUS\n---\n\n"
        "# Usage and budget\n\n"
        "*(Written by Corpus `scripts/usage-table.py` at each cycle; its docstring defines every column. "
        "Usage is the weekly plan usage each morning, in percent; budget is 14 points a day of the side's week, "
        "OSINT's from Sunday and CORPUS's from Friday; night is what the night before used. Bold is over budget; ~ is CORPUS's estimate from its tokens, before it logged readings. "
        "Since 2 December both sides run on one account, so OSINT's usage is that account's reading and its night is OSINT's own share of it; both 7d is the two together in the seven days to that morning, bold over 80.)*\n\n"
        f"Latest: {now or 'none'}.\n\n" + "\n".join(lines) + "\n"
    )


def main(argv: list[str]) -> int:
    text = table()
    if "--print" in argv:
        print(text)
        return 0
    open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"usage-table: wrote {os.path.relpath(OUT, SHARE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
