#!/usr/bin/env python3
"""test_log_line.py — prove the run line carries a duration, and the right one.

Same principle as `test_mirror_freshness.py`: this only ever
runs at the end of a job, where a wrong answer looks exactly like a right one — a line
reading `47m` is not visibly different from a line that should have read `4h47m`.

Each case points the module's path constants at a temp directory holding a synthetic
`log.md`, runs `main()` with a built argv, and asserts on the line that came out.

    python scripts/test_log_line.py
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import io
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "log_line", Path(__file__).resolve().parent / "log-line.py")
ll = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ll)

HEADER = f"""---
type: log
title: test log
---

{ll.MARKER}
2026-08-16 12:00 · build · 1h00m · an earlier run — ok
"""

failures: list[str] = []


def check(name: str, got, want) -> None:
    if got == want:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name}\n         got:  {got!r}\n         want: {want!r}")
        failures.append(name)


def run(tmp: Path, argv: list[str]) -> tuple[int, str, list[str]]:
    """Run main() against a fresh log in `tmp`; return (exit code, stdout, log lines)."""
    ll.ROOT = str(tmp)
    ll.LOGS = str(tmp / "corpus-logs")
    ll.RUN_LOG = str(tmp / "corpus-logs" / "log.md")
    (tmp / "corpus-logs").mkdir(exist_ok=True)
    if not (tmp / "corpus-logs" / "log.md").exists():
        (tmp / "corpus-logs" / "log.md").write_text(HEADER, encoding="utf-8", newline="\n")
    argv_before = sys.argv
    sys.argv = ["log-line.py", *argv]
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            rc = ll.main()
    finally:
        sys.argv = argv_before
    body = (tmp / "corpus-logs" / "log.md").read_text(encoding="utf-8").split("\n")
    at = body.index(ll.MARKER)
    return rc, out.getvalue(), body[at + 1:]


def entry(lines: list[str], stamp: str) -> str:
    """The line carrying `stamp`. Back-dated entries no longer land at the top: the
    insert keeps the file newest-first, so a case using `--at` has to name what it
    wrote rather than assume position 0."""
    return next(l for l in lines if bare(l).startswith(stamp))


def bare(line: str) -> str:
    """The line without its leading `(12%) ` usage, which leads since 2026-12-11."""
    return re.sub(r"^\([^)]*\) ", "", line)


def stamped(minutes_ago: int) -> str:
    return (dt.datetime.now() - dt.timedelta(minutes=minutes_ago)).strftime(ll.STAMP_FMT)


def day(days_ago: int, hhmm: str) -> str:
    """A stamp `days_ago` days back, at `hhmm`.

    A fixed date rots: the writer prunes entries more than 31 days behind the newest
    line in the file, so a fixture dated in a past month starts vanishing the moment
    the calendar passes it. These cases used 2026-08-17 and began failing on
    2026-09-18, thirty-two days later, with a StopIteration on a line that had been
    pruned as it was written.
    """
    return (dt.date.today() - dt.timedelta(days=days_ago)).isoformat() + " " + hhmm


print("format_took — a duration a reader takes in at a glance")
check("under a minute", ll.format_took(dt.timedelta(seconds=30)), "<1m")
check("minutes only", ll.format_took(dt.timedelta(minutes=47)), "47m")
check("hours pad the minutes", ll.format_took(dt.timedelta(hours=3, minutes=2)), "3h02m")
check("exactly an hour", ll.format_took(dt.timedelta(hours=1)), "1h00m")
check("days drop the minutes", ll.format_took(dt.timedelta(days=2, hours=4, minutes=9)),
      "2d 04h")
check("seconds never round up a minute", ll.format_took(dt.timedelta(minutes=5, seconds=59)),
      "5m")

print("parse_took — validated, so the field stays comparable")
check("bare number is minutes", ll.parse_took("90"), dt.timedelta(minutes=90))
check("the shape it emits", ll.parse_took("3h02m"), dt.timedelta(hours=3, minutes=2))
check("days and hours", ll.parse_took("2d 04h"), dt.timedelta(days=2, hours=4))
check("free text is refused", ll.parse_took("about three hours"), None)
check("an empty string is refused", ll.parse_took(""), None)

with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)

    print("a run with no stamp says so rather than dropping the field")
    rc, out, lines = run(tmp, ["build", "nothing was stamped — ok"])
    check("exit 0", rc, 0)
    check("field reads unclocked", lines[0].split(" · ")[2], ll.UNCLOCKED)
    check("the job is bold upper-case", lines[0].split(" · ")[1], "**BUILD**")

    print("--start then a closing call reports measured elapsed")
    rc, out, _ = run(tmp, ["--start", "build", "--at", stamped(182)])
    check("--start exits 0", rc, 0)
    check("the stamp was written", Path(ll.stamp_path("build")).exists(), True)
    rc, out, lines = run(tmp, ["build", "44 units — ok"])
    check("duration is the measured gap", lines[0].split(" · ")[2], "3h02m")
    check("the stamp is cleared once written", Path(ll.stamp_path("build")).exists(), False)

    print("the stamp is per job, so two passes can be in flight at once")
    run(tmp, ["--start", "build", "--at", stamped(120)])
    run(tmp, ["--start", "render", "--at", stamped(30)])
    _, _, lines = run(tmp, ["render", "241 documents — ok"])
    check("render reports its own start", lines[0].split(" · ")[2], "30m")
    _, _, lines = run(tmp, ["build", "44 units — ok"])
    check("build's stamp survived render's line", lines[0].split(" · ")[2], "2h00m")

    print("--took and --since state it by hand")
    _, _, lines = run(tmp, ["build", "x — ok", "--took", "4h15m"])
    check("--took is used verbatim", lines[0].split(" · ")[2], "4h15m")
    _, _, lines = run(tmp, ["build", "x — ok", "--since", day(2, "06:00"),
                            "--at", day(2, "09:30")])
    check("--since is measured against --at",
          entry(lines, day(2, "09:30")).split(" · ")[2], "3h30m")
    rc, out, _ = run(tmp, ["build", "x — ok", "--took", "ages"])
    check("an unparseable --took refuses the write", rc, 1)
    rc, out, _ = run(tmp, ["build", "x — ok", "--took", "1h", "--since", day(2, "06:00")])
    check("--took and --since together are refused", rc, 1)

    print("explicit beats a stamp that may belong to an abandoned run")
    run(tmp, ["--start", "build", "--at", stamped(600)])
    _, _, lines = run(tmp, ["build", "x — ok", "--took", "20m"])
    check("--took wins over the stamp", lines[0].split(" · ")[2], "20m")
    check("and leaves the stamp alone", Path(ll.stamp_path("build")).exists(), True)

    print("a clock that runs backwards is reported as unclocked, not as a negative")
    _, out, lines = run(tmp, ["build", "x — ok", "--since", day(2, "12:00"),
                              "--at", day(2, "09:00")])
    check("field reads unclocked",
          entry(lines, day(2, "09:00")).split(" · ")[2], ll.UNCLOCKED)
    check("and the run is told why", "is after this line's own time" in out, True)

    print("an unreadable stamp is cleared rather than left to poison every later run")
    io.open(ll.stamp_path("build"), "w", encoding="utf-8").write("yesterday\n")
    _, out, lines = run(tmp, ["build", "x — ok"])
    check("field reads unclocked", lines[0].split(" · ")[2], ll.UNCLOCKED)
    check("the bad stamp is gone", Path(ll.stamp_path("build")).exists(), False)

    print("the first two fields do not move — lint-mirror-freshness matches on them")
    import importlib.util
    _spec = importlib.util.spec_from_file_location(
        "mirror_freshness", Path(__file__).with_name("lint-mirror-freshness.py"))
    _mf = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mf)
    _, _, lines = run(tmp, ["render", "241 documents — ok"])
    m = _mf.RUN_RE.match(lines[0])
    check("the freshness regex still matches", bool(m), True)
    check("and still reads the pass name", m.group(2).lower() if m else None, "render")

    print("a timestamp ahead of the clock is refused, not written")
    rc, out, lines = run(tmp, ["build", "x - ok", "--at", stamped(-180)])
    check("a forward --at exits 1", rc, 1)
    check("and says why", "ahead of the clock" in out, True)
    check("nothing was written", any(bare(l).startswith("2026-08-27") for l in lines), False)
    rc, out, _ = run(tmp, ["--start", "build", "--at", stamped(-180)])
    check("a forward --start --at exits 1", rc, 1)
    check("the stamp was not taken", Path(ll.stamp_path("build")).exists(), False)
    rc, _, lines = run(tmp, ["build", "logged inside its own minute - ok",
                             "--at", stamped(0)])
    check("the current minute is not the future", rc, 0)

    print("insert_at keeps the file newest-first when a line arrives late")
    with tempfile.TemporaryDirectory() as td2:
        t2 = Path(td2)
        rc, _, lines = run(t2, ["build", "newer - ok", "--at", "2026-08-17 09:00"])
        rc, out, lines = run(t2, ["render", "older - ok", "--at", "2026-08-17 08:00"])
        check("the late line exits 0", rc, 0)
        check("the newer line is still on top", lines[0].split(" · ")[3], "newer - ok")
        check("the late line went below it", lines[1].split(" · ")[3], "older - ok")
        check("and the run is told", "goes below them" in out, True)
        rc, _, lines = run(t2, ["build", "oldest of all - ok", "--at", "2026-08-15 08:00"])
        check("older than every entry goes to the bottom",
              [l for l in lines if l.strip()][-1].split(" · ")[3], "oldest of all - ok")
        stamps = [bare(l).split(" · ")[0] for l in lines if " · " in l]
        check("the file reads newest-first throughout", stamps, sorted(stamps, reverse=True))

    print("the log keeps a month, and the newest line of every job")
    with tempfile.TemporaryDirectory() as td3:
        t3 = Path(td3)
        run(t3, ["render", "old render - ok", "--at", "2026-06-01 10:00"])
        _, out2, _ = run(t3, ["build", "old build - ok", "--at", "2026-06-02 10:00"])
        run(t3, ["build", "month-old build - ok", "--at", "2026-07-20 10:00"])
        run(t3, ["build", "edge build - ok", "--at", "2026-07-16 10:00"])
        rc, out, lines = run(t3, ["review", "today - ok", "--at", "2026-08-16 10:00"])
        msgs = [l.split(" · ")[3] for l in lines if " · " in l]
        check("the write still exits 0", rc, 0)
        check("an old line with a newer one of its job is pruned", "old build - ok" in msgs, False)
        check("a job's only line survives however old", "old render - ok" in msgs, True)
        check("31 days back from the newest is kept", "edge build - ok" in msgs, True)
        check("inside the month is kept", "month-old build - ok" in msgs, True)
        check("the write that pruned says so", "pruned 1 line" in out2, True)
        check("the fixture's own line (2026-08-16 build) is kept", "an earlier run — ok" in msgs, True)

    print("a marked run gets one sub-line a stage, and they leave with their line")
    with tempfile.TemporaryDirectory() as td4:
        t4 = Path(td4)
        run(t4, ["--start", "build"])
        ss = ll.stage_spend()
        ss.write_mark("build", "compiles")
        rc, _, lines = run(t4, ["build", "marked run - ok"])
        check("the write exits 0", rc, 0)
        check("the line, then compiles and close beneath it",
              [l.split(" · ")[0] for l in lines[1:3]], ["  ↳ compiles", "  ↳ close"])
        check("the marks are consumed", Path(ss.path("build")).exists(), False)
        lines = [l for l in lines if l]
        lines[0] = "2026-06-01 10:00" + bare(lines[0])[16:]
        lines.insert(0, "2026-08-16 10:00 · build · 1m · today - ok")
        ll.prune(lines, -1)
        check("a pruned line's sub-lines go with it", any("↳" in l for l in lines), False)

    print("the line opens with the usage at the run's start and at its end")
    with tempfile.TemporaryDirectory() as td5:
        t5 = Path(td5)
        real = ll.week_now
        try:
            ll.week_now = lambda: 8.0
            run(t5, ["--start", "render"])
            ll.week_now = lambda: 16.0
            _, _, lines = run(t5, ["render", "spanned - ok"])
            check("a started run reads start to end", lines[0].split(" ")[0], "(8→16%)")
            _, _, lines = run(t5, ["index", "no stamp - ok"])
            check("an unstarted run says so", lines[0].split(" ")[0], "(?→16%)")
            ll.week_now = lambda: None
            _, _, lines = run(t5, ["index", "no endpoint - ok"])
            check("an unreadable endpoint is ?", lines[0].split(" ")[0], "(?→?%)")
        finally:
            ll.week_now = real

    print("--start refuses a message; the closing call requires one")
    rc, out, _ = run(tmp, ["--start", "build", "message here"])
    check("--start with a message exits 1", rc, 1)

print()
if failures:
    print(f"FAILED: {len(failures)} case(s) — {', '.join(failures)}")
    sys.exit(1)
print("all cases pass")
