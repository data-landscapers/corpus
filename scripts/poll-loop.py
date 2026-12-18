#!/usr/bin/env python3
r"""poll-loop.py — the one poll: dead links, then the sweep cycle, then /cycle.

*(Bill, 2026-10-29.)* Replaces arming `/poll` by hand. It runs in the `CORPUS-POLL` terminal
tab, which starts it, and ticks every 10 minutes from 20:00 to 06:00. **A tick costs no model
turn**: the checks are scripts, and a tick that finds nothing prints one line.

**Outside the window it still builds a close** *(Bill, 2026-12-18: a sweep that finished after
06:00 left no cycle)*: every five minutes of the pause, `osint-cycle-ready.py --claim` alone, so a
sweep closing at any hour gets its `/cycle`, and the sweep's watchdog. Nothing else runs by day, apps are not closed, and the
check prints only when it opens a tab.

**The night runs in order** *(Bill, 2026-12-02: one poll, not two)*:

- **The window's first hour (`LINK_HOUR`; 20:00 to 21:00 by default), the dead-link hour**: `link-check.py run` in large slices.
  Link checks run in this hour only, so the night's batch is whole when it is sent.
- **After it**: `dead-links-apply.py` mends the hour's confirmed dead links in `raw/`;
  then the sweep cycle's trigger, `C:\OSINT\scripts\poll-loop.py --now`, run in `C:\OSINT`,
  opens the sweep cycle once a night in its own tab, and reopens it once after a failed Exa
  canary. No sweep cycle opens later than `SWEEP_OPEN` after that (01:00 by default): it would close after this poll stops.
- **At the sweep cycle's manifest**, `/cycle`, as below. One agent runs all of it *(Bill,
  2026-12-02)*: `C:\OSINT` is its evidence store, not a second side.

Claude is opened only for work, in a new tab:

- **a close to build** — `osint-cycle-ready.py --claim` exit 0 — runs `/cycle`;
- **a deploy block owed or spent** — `deploy-state.py --fix` exit 2 with no block quoting
  its line, or exit 0 with a `· deploy` block still open — runs `/poll-alert deploy`;
- **a critical error** — `--claim` exit 2 — runs `/poll-alert critical` and stops the loop,
  the one thing that does.

**The night's first tick closes Claude Code, Obsidian, Excel and Word** (`close-apps.py`; Bill,
2026-12-02), once a night, before any tab of its own is open. It also starts `memory-watch.ps1`,
a reading every 20 seconds until 07:00 under `%LOCALAPPDATA%\corpus-memory\` (housekeeping 240).

**Each tick runs the sweep's watchdog** (`C:\OSINT\scripts\sweep-watchdog.py`): a sweep cycle
silent for 40 minutes, the shape of an agent waiting on a question, is killed and resumed.

Each tick also runs `traffic.py pull`, which keeps Cloudflare's request log, and
`link-check.py run`, a slice of the catalogue's source links, and `osint-backup.py run`, which
copies OSINT's new git-ignored files to the private bucket; none needs a turn.

A cycle already running reads as exit 1 while its claim is younger than the trigger's
`LIVE_HOURS`, so a tick beside it is a quiet one. What the alert prompt needs to quote goes
in `ALERT`, outside the repository.

**A night's hours can be moved** *(Bill, 2026-11-03)*: a row in `lookups/poll-window.csv`
(`night`, the date the evening falls on; `start`; `stop`; `reason`) replaces 21:00-06:00 for
that night only. The file is read at every tick and every pause, so an edit needs no restart
of a loop running this version. A night with no row keeps the default.

Usage:  python scripts/poll-loop.py               # in the CORPUS-POLL tab
        python scripts/poll-loop.py --once        # one tick now, whatever the hour, then stop
        python scripts/poll-loop.py --interval 15
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.environ.get("CORPUS_OSINT_XFER", r"C:\CORPUS\corpus-manage")
MESSAGES = os.path.join(SHARE, "bill-notes.md")
ALERT = os.path.join(tempfile.gettempdir(), "corpus-poll-alert.txt")
# **The API fallback** *(Bill, 2026-11-30)*: a Console key, one line, outside every repository.
# Absent, there is no fallback and a spent week stalls the tab as before.
API_KEY_FILE = os.path.join(os.path.expanduser("~"), ".claude", "corpus-api-key.txt")
SPENT = 98.0      # percent of the week at which a new tab starts on the key, not the plan

# The window: ticks run from START to STOP, across midnight (Bill, 2026-10-29). Outside it
# the machine is Bill's, and a close waits for the night. WINDOWS moves one night's hours.
START, STOP = dt.time(20, 0), dt.time(6, 0)
# The window's first hour checks links; the sweep cycle may open in the four hours after it.
LINK_HOUR, SWEEP_OPEN = dt.timedelta(hours=1), dt.timedelta(hours=4)
OSINT_ROOT = os.environ.get("CORPUS_OSINT_MIRROR", r"C:\OSINT")
WINDOWS = os.path.join(ROOT, "lookups", "poll-window.csv")

DEPLOY_BLOCK = re.compile(r"^## \d+ · .* · (?:CORPUS )?deploy\s*$", re.M)


def run(*args: str) -> tuple[int, str]:
    # UTF-8 out, or a child printing `→` to the cp1252 pipe dies in its own error handler and
    # the tick shows the UnicodeEncodeError, not the error (osint-backup.py, 2026-12-01).
    p = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return p.returncode, (p.stdout + p.stderr).strip()


def as_date(v: str) -> dt.date | None:
    """`2026-11-03`, or `03/11/2026` as Excel saves it on a UK machine (day first)."""
    v = v.strip()
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(v, f).date()
        except ValueError:
            pass
    return None


def as_time(v: str) -> dt.time:
    """`01:00`, `1:00` or `1:00:00`."""
    h, m, *_ = (v.strip() + ":0").split(":")
    return dt.time(int(h), int(m))


def night(day: dt.date) -> tuple[dt.datetime, dt.datetime]:
    """The window of the night that begins on `day`: its row in WINDOWS, else the default.
    A stop at or before the start is the next morning's."""
    start, stop = START, STOP
    try:
        with open(WINDOWS, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                if as_date(r.get("night", "")) == day:
                    start, stop = as_time(r["start"]), as_time(r["stop"])
    except (OSError, ValueError, KeyError) as e:
        print(f"poll: {WINDOWS} unreadable ({e}); default hours", flush=True)
    a = dt.datetime.combine(day, start)
    b = dt.datetime.combine(day if stop > start else day + dt.timedelta(days=1), stop)
    return a, b


def in_window(now: dt.datetime) -> bool:
    return any(a <= now < b for a, b in (night(now.date() - dt.timedelta(days=1)), night(now.date())))


def week_spent() -> bool:
    """True when the account's weekly usage, read live (`usage-log.py`), is at `SPENT` or
    over. Claude Code does not fall back from a plan to a key by itself, so the choice is made
    here, when a tab opens; a tab that runs out mid-session still stalls, and the next one opens
    on the key."""
    try:
        spec = importlib.util.spec_from_file_location("usage_log", os.path.join(ROOT, "scripts", "usage-log.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        week = mod.reading()[0]
        return week is not None and week >= SPENT
    except Exception:  # noqa: BLE001 — no reading, no fallback
        return False


def open_claude(title: str, prompt: str, model: str = "sonnet") -> None:
    """A new tab in the main Terminal window, running an interactive session on `prompt`.

    The session name carries the start time, so /resume tells one night's cycle from another.
    **The model is named on the command line, not left to the account default** *(Bill,
    2026-11-30)*: Sonnet, the cycle tab included *(Bill, 2026-12-05)*; the step-ups are the
    agents in `.claude/agents/`, not the tab."""
    name = f"{title.lower()}-{dt.datetime.now():%m%d-%H%M}"
    # The key is read inside the tab, so it never appears on a command line. `\;` because wt.exe
    # reads a bare `;` as the end of its own subcommand.
    key = (f"$env:ANTHROPIC_API_KEY = (Get-Content -Raw '{API_KEY_FILE}').Trim()\\; "
           if os.path.exists(API_KEY_FILE) and week_spent() else "")
    if key:
        name += "-api"
    subprocess.Popen(["wt.exe", "-w", "main", "new-tab", "--title", title, "-d", ROOT,
                      "pwsh", "-NoExit", "-Command",
                      f"{key}claude -n {name} --model {model} --dangerously-skip-permissions '{prompt}'"])


def alert(kind: str, line: str) -> None:
    with open(ALERT, "w", encoding="utf-8") as fh:
        fh.write(line + "\n")
    open_claude("CORPUS-ALERT", f"/poll-alert {kind}")


def deploy_messages() -> str:
    try:
        with open(MESSAGES, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def tick() -> tuple[str, bool]:
    """One poll. Returns the line to print and whether the loop goes on."""
    # The night's first tick closes Claude Code, Obsidian, Excel and Word (close-apps.py), before
    # any tab of the poll's own is open (Bill, 2026-12-02: the render ran short of memory).
    note = ""
    now = dt.datetime.now()
    evening = (now - dt.timedelta(hours=12)).date() if now.hour < 12 else now.date()
    stamp = os.path.join(tempfile.gettempdir(), f"corpus-close-apps-{evening}")
    if not os.path.exists(stamp):
        open(stamp, "w").close()
        _, closed = run("scripts/close-apps.py")
        if closed:
            note += f" · {closed.splitlines()[-1]}"
        # A memory reading every 20 seconds until 07:00, in its own hidden console, so the minute
        # of a low-memory kill has one (housekeeping 240). A failure to start it is a note, never
        # a stop. Never DETACHED_PROCESS (0x8): pwsh with no console exits at once and writes
        # nothing, which is how no night was logged from 6 to 11 Dec 2026.
        try:
            subprocess.Popen(["pwsh", "-NoProfile", "-File", os.path.join(ROOT, "scripts", "memory-watch.ps1"),
                              "-Until", "07:00"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, creationflags=0x08000000 | 0x00000200)
        except OSError as exc:
            note += f" · memory watch not started: {exc}"

    code, line = run("scripts/deploy-state.py", "--fix", "--quiet")
    text = deploy_messages()
    if code == 2 and line and line not in text:
        alert("deploy", line)
        note += " · deploy stuck, alert opened"
    elif code == 0 and DEPLOY_BLOCK.search(text):
        alert("deploy-cleared", "")
        note += " · deploy cleared, alert opened"

    # The site's request log: a complete day not yet held is pulled, which the night's first
    # tick does; every later tick finds it held and costs nothing. Its trouble is a note, not a stop.
    _, traffic = run("scripts/traffic.py", "pull", "--quiet")
    if traffic:
        note += f" · {traffic.splitlines()[-1]}"

    # The dead-link hour, then the sweep cycle (the docstring's order). No model turn here:
    # the sweep cycle opens in its own tab.
    phase = night_phase(dt.datetime.now())
    if phase == "links":
        _, links = run("scripts/link-check.py", "run", "--quiet", "--limit", "1000", "--minutes", "8")
        if links:
            note += f" · {links.splitlines()[-1]}"
    elif phase == "sweep":
        _, sent = run("scripts/dead-links-apply.py")
        if sent and "none owed" not in sent:
            note += f" · {sent.splitlines()[-1]}"
        note += f" · sweep: {sweep_trigger()}"

    # The sweep's watchdog, every tick (2026-12-18): a sweep cycle silent 40 minutes is killed and
    # resumed in a new tab, because a hung agent wakes nothing inside the session. Quiet unless it acts.
    if sweep_watch := sweep_watchdog():
        note += f" · watchdog: {sweep_watch}"

    # OSINT's git-ignored evidence, to the private bucket (osint-backup.py, R196). No model
    # turn, at most six minutes of uploads, and a listing when nothing is new.
    _, backup = run("scripts/osint-backup.py", "run", "--quiet", "--minutes", "6")
    if backup:
        note += f" · {backup.splitlines()[-1]}"

    line, going = close_check(note)
    if line:
        return line, going
    _, gates = run("scripts/corpus-status.py", "--gates")
    gates = " · ".join(l.strip() for l in gates.splitlines() if l.strip())
    return "nothing to do" + (f" · {gates}" if gates else "") + note, True


def close_check(note: str = "") -> tuple[str, bool]:
    """`osint-cycle-ready.py --claim`: a close opens `/cycle`, a critical error the alert and a stop.
    "" when nothing is owed. The night's tick ends on it; by day it is all the poll does."""
    code, out = run("scripts/osint-cycle-ready.py", "--claim")
    first = out.splitlines()[0] if out else ""
    if code == 0:
        open_claude("CORPUS-CYCLE", "/cycle")
        return f"cycle started in a new tab — {first}{note}", True
    if code == 2:
        alert("critical", out)
        return f"critical, poll stopped — {first}{note}", False
    return "", True


def night_phase(now: dt.datetime) -> str:
    """`links` for the window's first `LINK_HOUR`, `sweep` for the `SWEEP_OPEN` after that,
    else `late`. Relative to the window's start, so a `poll-window.csv` row moves the whole
    night (Bill, 2026-12-02: a 12:00 start runs links to 13:00, the sweep at 13:00)."""
    for day in (now.date(), now.date() - dt.timedelta(days=1)):
        a, b = night(day)
        if a <= now < b:
            sweep = a + LINK_HOUR
            return "links" if now < sweep else "sweep" if now < sweep + SWEEP_OPEN else "late"
    return "late"


def sweep_trigger() -> str:
    """The sweep cycle's trigger, one check: it opens the cycle, stands down, or reopens it."""
    p = subprocess.run([sys.executable, "scripts/poll-loop.py", "--now"], cwd=OSINT_ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    out = (p.stdout + p.stderr).strip()
    return (out.splitlines()[-1].split("  ", 1)[-1] if out else f"exit {p.returncode}")[:160]


def sweep_watchdog() -> str:
    r"""`C:\OSINT\scripts\sweep-watchdog.py`, one check: a line only when it killed or gave up."""
    p = subprocess.run([sys.executable, "scripts/sweep-watchdog.py"], cwd=OSINT_ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    out = (p.stdout + p.stderr).strip()
    return out.splitlines()[-1][:160] if out else ""


def next_slot(now: dt.datetime, minutes: int) -> dt.datetime:
    """The next tick on the interval's grid, moved to the next night's start if it falls outside."""
    t = now.replace(second=0, microsecond=0)
    t += dt.timedelta(minutes=minutes - t.minute % minutes)
    if not in_window(t):
        t = min(a for a, _ in (night(now.date()), night(now.date() + dt.timedelta(days=1))) if a > now)
    return t


def main() -> int:
    ap = argparse.ArgumentParser(description="The poll: build each closed sweep cycle.")
    ap.add_argument("--interval", type=int, default=10, help="minutes between ticks")
    ap.add_argument("--once", action="store_true", help="one tick, then stop")
    args = ap.parse_args()
    a, b = night(dt.date.today())
    print(f"poll: every {args.interval} min, tonight {a:%H:%M}-{b:%H:%M} "
          f"(default {START:%H:%M}-{STOP:%H:%M}). Ctrl+C stops it.")
    now = dt.datetime.now()
    when = now if args.once or in_window(now) else next_slot(now, args.interval)
    announced = None
    while True:
        wait = (when - dt.datetime.now()).total_seconds()
        if wait > 0:
            if wait > (args.interval + 1) * 60:
                if announced != when:
                    print(f"{dt.datetime.now():%H:%M}  paused until {when:%H:%M}", flush=True)
                    announced = when
                # A long pause wakes every five minutes to re-read the night's hours, so an
                # edit to poll-window.csv moves it without a restart.
                time.sleep(min(wait, 300))
                if sweep_watch := sweep_watchdog():   # a sweep overrunning 06:00 is still watched
                    print(f"{dt.datetime.now():%H:%M}  watchdog: {sweep_watch}", flush=True)
                line, going = close_check(" (outside the night window)")
                if line:
                    print(f"{dt.datetime.now():%H:%M}  {line}", flush=True)
                    if not going:
                        return 2
                now = dt.datetime.now()
                new = now if in_window(now) else next_slot(now, args.interval)
                when = new
                continue
            time.sleep(wait)
        line, going = tick()
        print(f"{dt.datetime.now():%H:%M}  {line}", flush=True)
        if args.once or not going:
            return 0 if going else 2
        when = next_slot(dt.datetime.now(), args.interval)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\npoll: stopped")
        sys.exit(0)
