#!/usr/bin/env python3
r"""log-line.py — write one run line into corpus-manage/corpus-log.md, newest first.

`corpus-manage/corpus-log.md` reads **newest first** (flipped 2026-08-16). A run's line therefore has
to be *inserted* under the marker, not appended, and this exists so that neither
runbook has to hand-roll the insert.

**Why not `>> corpus-manage/corpus-log.md`.** That was the old recipe and it still works — it just puts
the newest run at the bottom of a file that now reads top-down, which is the one failure
mode nobody notices, because the line is present and correct and only its position is
wrong. The next run appends under it and the log is quietly half-sorted.

**Why not a `sed` insert after the marker.** Run lines carry `·`, em-dashes, slashes,
ampersands and backticks as ordinary content; all of those mean something to `sed`'s
replacement text. This takes the message as an argv string and never re-parses it.

The marker is the anchor rather than a line count, so the header can grow without
breaking this. If it is missing, this fails rather than guessing where the entries start
— a wrong guess writes a run line into the frontmatter.

**Every line carries how long the run took** *(Bill, 2026-08-17)*, as a third field:
`YYYY-MM-DD HH:MM · **JOB** · 3h02m · what happened`. The duration is **measured, not
remembered** — a run stamps the clock into `corpus-logs/.run-start-{job}` when it begins and the
closing call reads it back, so the number is not a session's recollection of when it
started. `--since` and `--took` state it by hand where no stamp was taken.

A run with no stamp and no override writes `unclocked` rather than dropping the field.
Omitting it would let the practice lapse invisibly: the line would still be present and
correct, and only a comparison against every other line would show that a run had stopped
recording it. `unclocked` is a fact about the run and reads as one.

The stamp file is per job, so two passes can be in flight at once, and a `--start` always
overwrites — a run that dies without logging leaves a stale stamp, and the next run of
that job clears it rather than inheriting it.

**The first two fields must not move.** `RUN_RE` in `scripts/lint-mirror-freshness.py`
finds the newest `· render ·` line by matching the timestamp and pass name, and stops
there; the duration sits after it, which is why it goes third rather than second.

**A timestamp in the future is refused, and the insert finds its place by date.**
`--at` used to be taken on trust, which is how 39 entries came to carry stamps up to 22
hours ahead of the run that wrote them (strategic review task 7; corrected 2026-08-28
from the commit that introduced each). A run cannot have reached a time it has not
reached, so a forward `--at` is an error rather than a preference. And because the line
goes in newest-first, an `--at` earlier than the entry at the top would leave the file
half-sorted if it went in at the top regardless — so the insert scans for the first
entry older than this one and goes above that. A line that does not land at the top says
so, because that is usually a sign the timestamp is wrong.

**The message is capped at 40 words and an over-cap line is refused** (strategic review
task 4; the same cap OSINT's `log-append.py` enforces). The log is a skim of what
happened — detail belongs in git, and anything owed a decision in
the share's `bill-notes.md`. A cap nobody counts drifts, so this one is counted here,
at the door.

**The line opens with the week's usage at the run's start and at its end** *(Bill, 2026-12-11)*:
`(8→16%) 2026-12-04 02:58 [Opus 5.5] · **BUILD** · …`, so what one run cost is the difference.
The start is read at `--start` and kept in the stamp file; a run that took no stamp writes
`(?→16%)`, as it writes `unclocked`, so a lapse shows. Both are whole percent of the account's
week from the endpoint `usage-log.py` reads; an unreadable one is `?`, and never stops the run.
A line nested in another run (BUDGET-EXTRACT inside BUILD) is counted in both: lines do not sum.
The model rides in square brackets from the session's transcript *(Bill, 2026-12-04)*, `[script]`
when no session wrote it. Lines before 2026-12-11 carry one reading only, `(12%)`.

**A run that marks its stages gets one sub-line a stage under its line** *(Bill, 2026-12-08)*:
`--start` also stamps `scripts/stage-spend.py`'s file, a runbook calls `stage-spend.py --mark
{job} {stage}` as each stage ends, and the closing call writes `  ↳ stage · took · N.N% · NN% of
run` beneath the line, the run's usage shared out by what the session spent in each window.
The time after the last mark is `close`. A run with no marks, and an `--at` line, get none. Sub-lines go with
their line when it is pruned.

Usage:  python scripts/log-line.py --start build
        python scripts/log-line.py build  "catalogue 9,407, 20 ledgers updated — ok"
        python scripts/log-line.py render "241/241 rendered, catalogue 10,731 — ok"
        python scripts/log-line.py render "..." --at "2026-08-16 13:00"
        python scripts/log-line.py build  "..." --since "2026-08-17 06:41"
        python scripts/log-line.py build  "..." --took 3h02m
Exit:   0 written, 1 the log is missing its marker, is not where it should be, or an
        argument does not parse.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import os
import re
import subprocess
import sys

# realpath: a sub-agent runs `scripts/` through `.workroot`'s junction, and its stamp must land
# where the parent's closing call reads it (REBUILD logged `unclocked` on 2026-12-10 for that).
ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
RUN_LOG = os.path.join(ROOT, "corpus-manage", "corpus-log.md")
LOGS = os.path.join(ROOT, "corpus-logs")
MARKER = "<!-- newest first: a new entry goes directly below this line -->"
UNCLOCKED = "unclocked"

# One terse line per run. Refused, not warned: a warning on a cap is a cap nobody keeps.
ENTRY_WORD_CAP = 40

# Must stay in step with RUN_RE in scripts/lint-mirror-freshness.py, which finds the
# newest `· render ·` line by matching exactly this shape.
PASS_RE = re.compile(r"^\w[\w-]*$")

# The shape this writes, read back: `insert_at` compares stamps as strings, which sorts
# correctly because the format is fixed-width and big-endian.
#
# **The time is optional because not every writer records one.** `progress-filler` writes
# date-only entries, and while the pattern demanded a time those lines were invisible to
# `insert_at`: it skipped straight past them to the first stamped line below, so four
# entries dated 2026-08-29 came to sit above every 2026-08-30 line and every later run
# would have been filed under them for good. The file's whole contract is that it reads
# top-down in time, so a line the comparator cannot see is a line that breaks it silently.
# A date-only stamp is normalised to that day's last minute rather than its first: an
# unclocked line is written at the end of the work it describes, which is where the four
# already sat relative to their own day.
ENTRY_RE = re.compile(r"^(?:\([^)]*\) )?(\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2})?)(?: \([^)]*\))?(?: \[[^\]]*\])? · ")


def entry_stamp(text: str) -> str:
    """The comparable stamp for a matched entry — a bare date reads as end of day."""
    return text if len(text) > 10 else f"{text} 23:59"

STAMP_FMT = "%Y-%m-%d %H:%M"

# **The log keeps a month** *(Bill, 2026-09-17)*. Every write drops the entries dated more
# than KEEP_DAYS before the newest entry, so the file prunes itself on any day a job runs;
# git holds the rest. Measured from the newest entry rather than the clock, so a
# back-dated write never prunes the lines around it. **The newest line of each job
# survives however old**: RENDER Step 0 reads the newest build line and
# lint-mirror-freshness the newest render line, and a month without a build must still
# read as *no recent build*, not as *no build ever*.
KEEP_DAYS = 31
SUB_PREFIX = "  ↳ "  # stage-spend.py's sub-line


def stage_spend():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "stage_spend", os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage-spend.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.LOGS = LOGS  # a test's scratch corpus-logs/, never the live marks
    return mod
JOB_RE = re.compile(r"^(?:\([^)]*\) )?\S+(?: \d{2}:\d{2})?(?: \([^)]*\))?(?: \[[^\]]*\])? · (?:\*\*)?(.+?)(?:\*\*)? · ")


# The usage endpoint answers 429 after about four calls in quick succession, and a
# cycle close writes a dozen lines in one minute: on 2026-12-12 every OSINT line from
# 00:12 read `?` at its end. One reading is shared through this file by OSINT's
# log-append.py and CORPUS's log-line.py: reused for USAGE_REUSE_S, and the fallback
# for USAGE_STALE_S when a call fails.
USAGE_CACHE = r"C:\CORPUS\corpus-logs\.usage-cache.json"   # gitignored in CORPUS
USAGE_REUSE_S, USAGE_STALE_S = 120, 1800


def _cached_week(read):
    """`read()` -> percent or None, through USAGE_CACHE; never raises."""
    import json
    import time
    now = time.time()
    try:
        with open(USAGE_CACHE, encoding="utf-8") as fh:
            cached = json.load(fh)
        age = now - float(cached["at"])
    except (OSError, ValueError, KeyError, TypeError):
        cached, age = None, -1.0
    if cached and 0 <= age < USAGE_REUSE_S:
        return cached.get("week")
    try:
        week = read()
    except Exception:  # noqa: BLE001 — a log line is never lost to a usage reading
        week = None
    if week is not None:
        try:
            with open(USAGE_CACHE, "w", encoding="utf-8", newline="\n") as fh:
                json.dump({"at": now, "week": week}, fh)
        except OSError:
            pass
        return week
    if cached and 0 <= age < USAGE_STALE_S:
        return cached.get("week")
    return None


def week_now() -> float | None:
    """The account's weekly usage now, whole percent, or None; never raises."""
    def read():
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "usage_log", os.path.join(ROOT, "scripts", "usage-log.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.reading()[0]
    return _cached_week(read)


def usage_span(start: float | None, end: float | None) -> str:
    """`(8→16%)`: the week's usage when the run started and when its line was written."""
    show = lambda w: "?" if w is None else f"{w:.0f}"  # noqa: E731
    return f"({show(start)}→{show(end)}%)"


def start_week(job: str) -> float | None:
    """The reading `--start` kept in the stamp file's second line, or None."""
    try:
        lines = io.open(stamp_path(job), encoding="utf-8").read().split("\n")
        return float(lines[1].split()[1]) if lines[1].startswith("week ") else None
    except (OSError, IndexError, ValueError):
        return None

def session_model() -> str:
    """`[Opus 5.5]`: the model of this Claude Code session's newest reply, read from its transcript
    (`CLAUDE_CODE_SESSION_ID`). `[script]` outside a session, `[?]` when the transcript says nothing."""
    import glob
    import json
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return "[script]"
    try:
        path = glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", sid + ".jsonl"))[0]
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 400_000))
            tail = fh.read().decode("utf-8", "replace").splitlines()
        for line in reversed(tail):
            if '"model"' not in line:
                continue
            try:
                model = (json.loads(line).get("message") or {}).get("model") or ""
            except ValueError:
                continue
            if model.startswith("claude-"):
                parts = model[len("claude-"):].split("-")
                return "[" + parts[0].capitalize() + (" " + ".".join(parts[1:3]) if len(parts) > 1 else "") + "]"
    except (IndexError, OSError):
        pass
    return "[?]"



def prune(lines: list[str], at: int) -> int:
    """Drop entries older than KEEP_DAYS before the newest; return how many went."""
    entries = [(i, entry_stamp(m.group(1))) for i, l in enumerate(lines)
               if i > at and (m := ENTRY_RE.match(l))]
    if not entries:
        return 0
    newest = max(s for _, s in entries)
    cutoff = (dt.datetime.strptime(newest, STAMP_FMT)
              - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    newest_of_job: dict[str, tuple[int, str]] = {}
    for i, s in entries:
        j = JOB_RE.match(lines[i])
        job = j.group(1).lower() if j else ""
        if job not in newest_of_job or s > newest_of_job[job][1]:
            newest_of_job[job] = (i, s)
    keep = {i for i, _ in newest_of_job.values()}
    drop = {i for i, s in entries if s[:10] < cutoff and i not in keep}
    for i in sorted(drop):  # an entry's stage sub-lines go with it
        j = i + 1
        while j < len(lines) and lines[j].startswith(SUB_PREFIX):
            drop.add(j)
            j += 1
    lines[:] = [l for i, l in enumerate(lines) if i not in drop]
    return len(drop)
TOOK_RE = re.compile(r"^(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?$")


def stamp_path(job: str) -> str:
    """Where a run of `job` records the clock it started on.

    One file per job rather than one file for all of them: BUILD and a status-init pass
    can be in flight together, and a shared file would have the second `--start` erase
    the first run's start time and hand it the wrong duration."""
    return os.path.join(LOGS, f".run-start-{job}")


def format_took(delta: dt.timedelta) -> str:
    """A duration a reader can take in at a glance, not a precise interval.

    Minutes are the floor: these are jobs measured in hours, and a run line reporting
    seconds would be claiming a precision the clock stamp does not have — the start is
    recorded to the minute, so the error bar is already about a minute wide."""
    total = int(delta.total_seconds())
    if total < 60:
        return "<1m"
    minutes = total // 60
    days, minutes = divmod(minutes, 60 * 24)
    hours, minutes = divmod(minutes, 60)
    if days:
        return f"{days}d {hours:02d}h"
    if hours:
        return f"{hours}h{minutes:02d}m"
    return f"{minutes}m"


def parse_took(text: str) -> dt.timedelta | None:
    """`--took` in the shapes this script writes, plus a bare number meaning minutes.

    Validated rather than passed through: the field is meant to be comparable across
    lines, and a free-text duration ("about three hours") is one nobody can sort on."""
    text = text.strip()
    if text.isdigit():
        return dt.timedelta(minutes=int(text))
    m = TOOK_RE.match(text)
    if not m or not any(m.groups()):
        return None
    d, h, mi = (int(g) if g else 0 for g in m.groups())
    return dt.timedelta(days=d, hours=h, minutes=mi)


def resolve_took(args, when: dt.datetime):
    """How long the run took, and the stamp file to clear once the line is written.

    Returns `(took, stamp_or_None, warning_or_None)`, or `(None, ...)` when an argument
    does not parse and the caller should exit 1. Precedence is explicit over measured:
    a `--took` or `--since` on the command line is someone stating a duration they know,
    and it beats a stamp that may belong to an abandoned run."""
    if args.took is not None:
        delta = parse_took(args.took)
        if delta is None:
            print(f"log-line: --took '{args.took}' is not a duration. Use 3h02m, 47m, "
                  f"'2d 04h', or a bare number of minutes.")
            return None, None, None
        return format_took(delta), None, None

    began = None
    stamp = None
    if args.since:
        try:
            began = dt.datetime.strptime(args.since, STAMP_FMT)
        except ValueError:
            print(f"log-line: --since '{args.since}' is not 'YYYY-MM-DD HH:MM'.")
            return None, None, None
    else:
        path = stamp_path(args.job)
        if os.path.exists(path):
            raw = io.open(path, encoding="utf-8").read().strip().split("\n")[0].strip()
            try:
                began = dt.datetime.strptime(raw, STAMP_FMT)
                stamp = path
            except ValueError:
                # A stamp nobody can read is worse than none: it would silently produce
                # `unclocked` for every future run of this job until someone noticed.
                return UNCLOCKED, path, (
                    f"{path} holds '{raw}', which is not 'YYYY-MM-DD HH:MM' - logging "
                    f"this run as {UNCLOCKED} and clearing the stamp.")

    if began is None:
        return UNCLOCKED, None, None

    delta = when - began
    if delta < dt.timedelta(0):
        # The run cannot have finished before it started. Reporting a negative duration
        # would be reporting the clock, not the job.
        return UNCLOCKED, stamp, (
            f"the start recorded for '{args.job}' ({began:%Y-%m-%d %H:%M}) is after this "
            f"line's own time ({when:%Y-%m-%d %H:%M}) - logging as {UNCLOCKED}.")
    return format_took(delta), stamp, None


def refuse_future(when: dt.datetime, flag: str) -> bool:
    """True when `when` is ahead of the clock, having said so.

    A minute of grace, because `--at` is minute-granular and a run logging inside its own
    current minute is stating the truth, not the future."""
    ahead = when - dt.datetime.now()
    if ahead <= dt.timedelta(minutes=1):
        return False
    print(f"log-line: {flag} '{when:%Y-%m-%d %H:%M}' is ahead of the clock. A run cannot "
          f"log a time it has not reached; drop {flag} to stamp now, or give the time the "
          f"run actually happened.")
    return True


def insert_at(lines: list[str], marker_at: int, when: dt.datetime) -> int:
    """Where this entry goes so the file stays newest-first.

    Directly below the marker in the ordinary case, since the newest run is the newest
    line. A run logging late — its true time earlier than a line already written — goes
    below that line instead of above it, because the file's whole contract is that it
    reads top-down in time."""
    stamp = when.strftime(STAMP_FMT)
    after_last = marker_at + 1
    for i in range(marker_at + 1, len(lines)):
        m = ENTRY_RE.match(lines[i])
        if not m:
            continue
        if entry_stamp(m.group(1)) <= stamp:
            return i
        after_last = i + 1
    return after_last


def commit_log(job: str) -> None:
    """The log is in `corpus-manage/`, its own repository, so no job's commit carries it: this does.
    Warns and carries on. Only for the real log, never a test's."""
    if os.path.normcase(RUN_LOG) != os.path.normcase(os.path.join(ROOT, "corpus-manage", "corpus-log.md")):
        return
    repo, name = os.path.split(RUN_LOG)
    for step in (["add", "--", name], ["commit", "-q", "-m", f"CORPUS log: {job}", "--", name],
                 ["push", "-q"]):
        p = subprocess.run(["git", "-C", repo, *step], capture_output=True, text=True,
                           errors="replace")
        if p.returncode:
            print(f"log-line: git {step[0]} failed in corpus-manage/: {p.stderr.strip()[:200]}")
            return


def main() -> int:
    ap = argparse.ArgumentParser(description="Write one line to corpus-manage/corpus-log.md, newest first.")
    ap.add_argument("job", help="the pass name, e.g. build or render")
    ap.add_argument("message", nargs="?", help="what happened, one terse line")
    ap.add_argument("--at", default=None, metavar="'YYYY-MM-DD HH:MM'",
                    help="timestamp to record (default: now)")
    ap.add_argument("--start", action="store_true",
                    help="stamp the clock for this job and exit; the closing call reads "
                         "it back as the run's duration")
    ap.add_argument("--since", default=None, metavar="'YYYY-MM-DD HH:MM'",
                    help="when the run began, where no --start stamp was taken")
    ap.add_argument("--took", default=None, metavar="3h02m",
                    help="the duration outright, e.g. 3h02m, 47m, '2d 04h' (a bare "
                         "number is minutes)")
    args = ap.parse_args()

    if not PASS_RE.match(args.job):
        print(f"log-line: '{args.job}' is not a usable pass name (letters, digits, - and _).")
        return 1

    if args.start:
        if args.message:
            print("log-line: --start takes the job only - the message belongs on the "
                  "closing call, when there is something to report.")
            return 1
        began = dt.datetime.now()
        if args.at:
            try:
                began = dt.datetime.strptime(args.at, STAMP_FMT)
            except ValueError:
                print(f"log-line: --at '{args.at}' is not 'YYYY-MM-DD HH:MM'.")
                return 1
            if refuse_future(began, "--at"):
                return 1
        os.makedirs(LOGS, exist_ok=True)
        week = None if args.at else week_now()  # a back-dated start has no reading of its own
        with io.open(stamp_path(args.job), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(began.strftime(STAMP_FMT) + "\n")
            if week is not None:
                fh.write(f"week {week:.1f}\n")
        if not args.at:
            try:
                stage_spend().write_mark(args.job, "start", reset=True, week_now=week)
            except Exception as exc:  # noqa: BLE001 — the breakdown never stops a run
                print(f"log-line: stage marks not started ({exc})")
        print(f"log-line: {args.job} run started {began:%Y-%m-%d %H:%M} - the closing "
              f"call will report how long it took.")
        return 0

    if args.message is None:
        ap.error("a message is required unless --start is given")

    words = len(args.message.split())
    if words > ENTRY_WORD_CAP:
        print(f"log-line: the message is {words} words against the cap of "
              f"{ENTRY_WORD_CAP}. The log line is a skim - detail belongs in git, and "
              f"anything owed a decision in the share's bill-notes.md. Trim and rerun.")
        return 1

    if args.since and args.took:
        print("log-line: --since and --took both state the same thing; give one.")
        return 1

    if args.at:
        try:
            when = dt.datetime.strptime(args.at, "%Y-%m-%d %H:%M")
        except ValueError:
            print(f"log-line: --at '{args.at}' is not 'YYYY-MM-DD HH:MM'.")
            return 1
        if refuse_future(when, "--at"):
            return 1
    else:
        when = dt.datetime.now()

    took, stamp, warning = resolve_took(args, when)
    if took is None:
        return 1
    if warning:
        print(f"log-line: {warning}")

    if not os.path.exists(RUN_LOG):
        print(f"log-line: {RUN_LOG} does not exist - nothing to write into.")
        return 1

    with io.open(RUN_LOG, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    try:
        at = lines.index(MARKER)
    except ValueError:
        print("log-line: corpus-manage/corpus-log.md carries no newest-first marker, so where the "
              "entries begin cannot be established. Expected the line:")
        print(f"  {MARKER}")
        return 1

    # The job name is written bold and upper-case so a run stands out on a skim
    # (Bill, 2026-09-17); readers match it case-insensitively with or without the stars.
    began_week = None if args.since or args.took else start_week(args.job)
    entry = "{} {:%Y-%m-%d %H:%M} {} · **{}** · {} · {}".format(
        usage_span(began_week, week_now()), when, session_model(), args.job.upper(), took, args.message.strip())
    where = insert_at(lines, at, when)
    try:
        subs = [] if args.at else stage_spend().sublines(args.job)
    except Exception:  # noqa: BLE001 — the breakdown never costs the line
        subs = []
    lines[where:where] = [entry] + subs
    if where != at + 1:
        print(f"log-line: this line is older than the {where - at - 1} above it, so it "
              f"goes below them rather than at the top - check the timestamp is right.")

    pruned = prune(lines, at)
    body = "\n".join(lines)
    if not body.endswith("\n"):
        body += "\n"
    with io.open(RUN_LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)

    commit_log(args.job)

    # Only now: a stamp consumed before the write is lost if the write fails, and the
    # retry would then report `unclocked` for a run whose start time was on disk.
    if stamp:
        try:
            os.remove(stamp)
        except OSError as exc:
            print(f"log-line: wrote the line but could not clear {stamp} ({exc}); the "
                  f"next --start for this job overwrites it.")

    # Guarded: the run line holds `·` and em-dashes, and a console that cannot encode
    # them would otherwise take down a job that has already done its work and written
    # its line. A captured stdout has no reconfigure at all, which is how the tests run.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    place = "the top of" if where == at + 1 else "its place in"
    print(f"log-line: wrote to {place} corpus-manage/corpus-log.md - {entry}")
    for sub in subs:
        print(sub)
    if pruned:
        print(f"log-line: pruned {pruned} line(s) older than {KEEP_DAYS} days before the "
              f"newest; git holds them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
