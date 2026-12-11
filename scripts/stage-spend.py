#!/usr/bin/env python3
r"""stage-spend.py — what each stage of a run cost of the week, for the log's sub-lines (Bill, 2026-12-08).

    python scripts/stage-spend.py --start build            stamp the run's start (log-line.py --start does it)
    python scripts/stage-spend.py --mark build compiles    a stage has just ended
    python scripts/stage-spend.py --show build             print the sub-lines so far, consume nothing

Bill asked for the BUILD line in `corpus-manage/corpus-log.md` and the INGEST line in
`corpus-manage/osint-log.md` to be subdivided, because each takes about 5% of the week and he wants
to see where over several nights. `log-line.py` and OSINT's `log-append.py` call `sublines()`
when they write the run's line and put what it returns directly under it, one `  ↳` line a
stage; with no stamp file for the job they write the line alone, as before.

**Why not a usage reading per stage.** The endpoint gives whole percent of the week, so a
5% run's stages read mostly 0 and 1. The split is made from the session's own transcripts
instead: every assistant message in `~/.claude/projects/*/{session}.jsonl` and its
`{session}/subagents/**`, deduplicated by id, priced at `token-week.py`'s list rates, and
bucketed by its timestamp into the windows between marks. The run's measured delta (the
reading at `--start` against the reading now) is then shared out in proportion, so the
sub-lines sum to the whole-percent change the parent line shows. Where either reading is
missing, each line carries its share of the run alone.

**A window counts everything the session spent in it.** Work run beside a stage in the same
session (a REVIEW agent alongside the build) is charged to that stage; other sessions are not.

The stamp file is `corpus-logs/.stages-{job}.jsonl` in this repository, for OSINT's passes too. A
`--start` overwrites it, a written line consumes it, and one older than 18 hours is ignored
as a dead run's. Exit 0 always: a log line is never lost to this.
"""
from __future__ import annotations

import datetime as dt
import glob
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))  # through .workroot too
LOGS = os.path.join(ROOT, "corpus-logs")
PROJECTS = os.path.join(os.path.expanduser("~"), ".claude", "projects")
STALE = dt.timedelta(hours=18)


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"),
                                                  os.path.join(ROOT, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def path(job: str) -> str:
    return os.path.join(LOGS, f".stages-{job.strip().lower().replace(' ', '-')}.jsonl")


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def week() -> float | None:
    try:
        return _load("usage-log").reading()[0]
    except Exception:  # noqa: BLE001
        return None


def write_mark(job: str, stage: str, reset: bool = False, week_now: float | None = None) -> None:
    os.makedirs(LOGS, exist_ok=True)
    # Only the start and the close are read: the split comes from the transcripts, and the
    # endpoint answers 429 to a run that asks too often.
    row = {"stage": stage, "utc": now_utc().isoformat(timespec="seconds"),
           "week": (week_now if week_now is not None else week()) if reset else None,
           "session": os.environ.get("CLAUDE_CODE_SESSION_ID", "")}
    with open(path(job), "w" if reset else "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row) + "\n")


def read_marks(job: str) -> list[dict]:
    try:
        with open(path(job), encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
    except (OSError, ValueError):
        return []
    if not rows or rows[0].get("stage") != "start":
        return []
    if now_utc() - dt.datetime.fromisoformat(rows[0]["utc"]) > STALE:
        return []
    return rows


def spend(sessions: set[str], since: dt.datetime) -> list[tuple[dt.datetime, float]]:
    """(time, list-price dollars) per assistant message of these sessions since `since`."""
    cost = _load("token-week").cost
    rates = _load("token-week").RATES
    msgs: dict[str, tuple[dt.datetime, float]] = {}
    files: list[str] = []
    for sid in sessions:
        files += glob.glob(os.path.join(PROJECTS, "*", sid + ".jsonl"))
        files += glob.glob(os.path.join(PROJECTS, "*", sid, "**", "*.jsonl"), recursive=True)
    floor = since.timestamp() - 60
    for p in set(files):
        if os.path.getmtime(p) < floor:
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"assistant"' not in line or '"usage"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                m = r.get("message") or {}
                if r.get("type") != "assistant" or not m.get("id") or not r.get("timestamp"):
                    continue
                model = m.get("model")
                if model not in rates:
                    continue
                t = dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
                if t >= since:
                    msgs[m["id"]] = (t, cost(model, m.get("usage") or {})[1])
    return list(msgs.values())


def took(a: dt.datetime, b: dt.datetime) -> str:
    mins = int((b - a).total_seconds() // 60)
    return "<1m" if mins < 1 else (f"{mins // 60}h{mins % 60:02d}m" if mins >= 60 else f"{mins}m")


def sublines(job: str, consume: bool = True) -> list[str]:
    """One `  ↳ stage · took · N.N% · NN% of run` line a stage; [] with no live stamp file."""
    try:
        marks = read_marks(job)
        if len(marks) < 2:  # no stage marked: the line stands alone
            if marks and consume:
                os.remove(path(job))
            return []
        end = {"stage": "close", "utc": now_utc().isoformat(timespec="seconds"), "week": week(),
               "session": os.environ.get("CLAUDE_CODE_SESSION_ID", "")}
        marks = marks + [end]
        times = [dt.datetime.fromisoformat(m["utc"]) for m in marks]
        sessions = {m["session"] for m in marks if m.get("session")}
        buckets = [0.0] * (len(marks) - 1)
        for t, usd in spend(sessions, times[0]):
            for i in range(len(buckets)):
                if times[i] <= t < times[i + 1] or (i == len(buckets) - 1 and t >= times[i]):
                    buckets[i] += usd
                    break
        total = sum(buckets)
        w0, w1 = marks[0].get("week"), end["week"]
        delta = (w1 - w0) if (w0 is not None and w1 is not None and w1 >= w0) else None
        out = []
        for i, usd in enumerate(buckets):
            share = usd / total if total else 0.0
            pct = f"{delta * share:.1f}% · " if delta is not None and total else ""
            out.append(f"  ↳ {marks[i + 1]['stage']} · {took(times[i], times[i + 1])} · "
                       f"{pct}{share:.0%} of run")
        if consume:
            os.remove(path(job))
        return out
    except Exception as e:  # noqa: BLE001 — never lose the parent line
        print(f"stage-spend: breakdown skipped ({type(e).__name__}: {e})", file=sys.stderr)
        return []


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) == 2 and argv[0] == "--start":
        write_mark(argv[1], "start", reset=True)
        print(f"stage-spend: {argv[1]} started")
    elif len(argv) == 3 and argv[0] == "--mark":
        if not read_marks(argv[1]):
            print(f"stage-spend: no live --start for {argv[1]}; mark not written")
            return 0
        write_mark(argv[1], argv[2])
        print(f"stage-spend: {argv[1]} · {argv[2]} marked")
    elif len(argv) == 2 and argv[0] == "--show":
        print("\n".join(sublines(argv[1], consume=False)) or "stage-spend: no live run")
    else:
        print(__doc__.split("\n\n")[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
