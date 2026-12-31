#!/usr/bin/env python3
"""corpus-status.py — what is outstanding, on one line, at the end of every job.

Modelled on OSINT's `STATUS.md` *(Bill, 2026-10-23)*: two nights went unbuilt because a hold
spoke to nobody, and the remedy is a reading that every job ends on, so whatever is waiting
or wedged is in front of Bill each time CC finishes something. It reads Corpus and the share
only; nothing of OSINT's beyond the mirror freshness lint already reads.

**The tally is the queues** — work waiting to start, each with who clears it:

- **bill-notes**   open blocks in the share's `bill-notes.md`. Bill clears.
- **cells-to-mark** maturity cells in the share's `cells-to-mark.md` with neither box ticked, his
                   reminder to go on marking *(Bill, 2026-12-31)*. Bill clears; Monday brings twenty more.
- **fetch**        unstruck lines in the share's `fetch-list.md`, documents only Bill's browser
                   can get. Bill clears.
- **corpus-housekeeping** open jobs in `corpus-housekeeping.md`. A `/poll` cycle works one a night.
- **prepared**     folders in `C:/OSINT/prepared/`, handovers awaiting OSINT's pull.
- **osint-new-queue**    items in `C:/OSINT/osint-new-queue/`, awaiting OSINT's ingest.
- **budget**       follow-ups in `corpus-logs/budget-followups.md`; most wait on a document or a ruling.
- **held-facts**   `held:` lines across `maturity/*/refused.csv`, facts that would move a stage.
- **stage-5**      studies still to adopt the stage 5 standard (R210), `lookups/maturity-stage-5.csv`.
- **dead-links** catalogue links `link-check.py` has confirmed dead and not yet sent to OSINT.
                   The cycle's step 1b sends them.
- **commits**      uncommitted paths, Corpus, share and `C:/OSINT`. A job commits what it changed. The share's
                   `osint-new-queue/` is left out: Bill's ad-hoc items sit there uncommitted until OSINT
                   moves them at the night's start, and `osint-new-queue` already counts them.
- **unpushed**     commits not on origin, Corpus, share and `C:/OSINT`. A job pushes what it commits.

**Gates are the half-finished states** — reported apart from the tally, in prose, because each
one is a reason the next cycle may not run or the site may be stale: a close owed and not yet
claimed, a cycle the trigger cannot judge, `corpus-logs/.hold-cycle` up, a build sentinel left
behind, the newest BUILD or RENDER line `errored`, a deploy stuck, the OSINT mirror stale, the
Corpus backup stale, the laptop started more than 36 hours ago, by the boot event so a Shut down
counts *(Bill, 2026-12-21)* *(Bill reboots daily, 2026-12-05: the
kernel pools grow until the low-memory reaper kills the render; housekeeping 240)*. **No gate
open is the normal reading.**

It prints the reading and writes no file: `corpus-logs/status.md` went on 2026-12-04 (Bill).

    python scripts/corpus-status.py            # the tally line, then the gates
    python scripts/corpus-status.py --gates    # gates only; prints nothing and exits 0 when none

**It commits the manifest copies its own reading writes** *(Bill, 2026-10-30)*. The cycle gate
reads OSINT's manifest, and `osint_lib` keeps a dated copy in `corpus-logs/manifests/` for every one
it meets (`scripts/stage-cost.py` reads them for each stage's cost). A daytime OSINT pass therefore leaves a copy no job changed and no job's explicit
staging picks up, so this commits and pushes new copies itself, those paths and nothing else.
A refused commit (another session holding the index) is left for the next reading.

Exit 0 no gate open, 1 a gate is open.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import io
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SHARE = os.environ.get("CORPUS_OSINT_XFER", r"C:\CORPUS\corpus-manage")
HANDOVER = os.environ.get("CORPUS_HANDOVER", r"C:\OSINT")

JOB = re.compile(r"^## \d+ · ", re.M)
FOLLOWUP = re.compile(r"^- \*\*", re.M)
# An open fetch line is `75. …`; a struck one is `x75. …`.
NUMBERED = re.compile(r"^\d+\. ", re.M)
MARKER = "<!-- newest first: a new block goes directly below this line -->"


def read(path: str) -> str:
    try:
        return io.open(path, encoding="utf-8").read()
    except OSError:
        return ""


def run(*cmd: str, cwd: str = ROOT, timeout: int = 180) -> tuple[int, str]:
    try:
        r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 99, str(exc)


def py(script: str, *args: str) -> tuple[int, str]:
    return run(sys.executable, os.path.join(ROOT, "scripts", script), *args)


def messages() -> int:
    text = read(os.path.join(SHARE, "bill-notes.md"))
    body = text.split(MARKER, 1)[1] if MARKER in text else ""
    return len(re.findall(r"^## ", body, re.M))


def unmarked() -> int:
    cells = re.split(r"^## \d+\. ", read(os.path.join(SHARE, "cells-to-mark.md")), flags=re.M)[1:]
    return sum(not re.search(r"^\s*- \[[^\]\s]\] (right|wrong)", c, re.M) for c in cells)


def entries(folder: str) -> int:
    path = os.path.join(HANDOVER, folder)
    try:
        return len([e for e in os.listdir(path) if not e.startswith(".") and e.lower() != "readme.md"])
    except OSError:
        return 0


def held_facts() -> int:
    n = 0
    for path in glob.glob(os.path.join(ROOT, "maturity", "*", "refused.csv")):
        n += sum(1 for line in read(path).splitlines() if ",held:" in line or line.startswith("held:"))
    return n


def git_count(repo: str, *args: str) -> int:
    code, out = run("git", "-C", repo, *args)
    return len([l for l in out.splitlines() if l.strip()]) if code == 0 else 0


def newest(job: str) -> str:
    for line in read(os.path.join(ROOT, "corpus-manage", "corpus-log.md")).splitlines():
        if f"· **{job}** ·" in line:
            return line
    return ""


def uptime_hours() -> float | None:
    """Hours since the laptop last started, from the newest Kernel-Boot event 27 (boot type 0x0
    full or 0x1 fast startup), so a Shut down with Fast Startup counts as a start, as a Restart
    does; falls back to GetTickCount64, which only a Restart resets. None where neither is to hand."""
    try:
        code, xml = run("wevtutil", "qe", "System", "/q:*[System[Provider[@Name='Microsoft-Windows-Kernel-Boot'] and EventID=27]]",
                        "/c:1", "/rd:true", "/f:xml")
        m = re.search(r"SystemTime='([^']+)'", xml) if code == 0 else None
        if m:
            t = dt.datetime.fromisoformat(m.group(1).rstrip("Z")[:26]).replace(tzinfo=dt.timezone.utc)
            return (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 3600
    except (ValueError, OSError):
        pass
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.GetTickCount64.restype = ctypes.c_ulonglong
        return k.GetTickCount64() / 3_600_000
    except (AttributeError, OSError):
        return None


REBOOT_HOURS = 36


def gates() -> list[str]:
    out = []
    up = uptime_hours()
    if up is not None and up > REBOOT_HOURS:
        booted = dt.datetime.now() - dt.timedelta(hours=up)
        out.append(f"no start in {up:.0f} hours (started {booted:%d %b %H:%M}) — reboot the laptop")
    code, line = py("osint-cycle-ready.py")
    line = line.splitlines()[-1] if line else ""
    if code == 0:
        out.append(f"cycle owed and not yet claimed — {line}; the next /poll tick runs it, "
                   "or run CYCLE.md by hand if no poll is armed")
    elif code == 2:
        out.append(f"cycle trigger cannot judge — {line}")
    elif line.startswith("held"):
        out.append(f"cycle {line}")
    if os.path.exists(os.path.join(ROOT, "corpus-logs", ".build-in-progress")) and "running" not in line:
        out.append("corpus-logs/.build-in-progress is present and no cycle claims it — a build died")
    for job in ("BUILD", "RENDER"):
        last = newest(job)
        if "errored" in last:
            out.append(f"newest {job} line errored — {last[:160]}")
    code, dep = py("deploy-state.py", "--quiet")
    if code == 2:
        out.append(f"deploy stuck — {dep.splitlines()[-1] if dep else ''}")
    code, fr = py("lint-osint-freshness.py")
    if code:
        out.append(f"OSINT mirror {'stale' if code == 1 else 'unreadable'} — "
                   f"{next((l for l in fr.splitlines() if 'reading' not in l), '') if fr else ''}")
    code, mf = py("lint-mirror-freshness.py")
    if code:
        out.append(f"Corpus backup {'stale' if code == 1 else 'never recorded'} — "
                   f"{mf.splitlines()[0] if mf else ''}")
    return out


def keep_manifests() -> None:
    """Commit and push the manifest copies the gates' reading left untracked, alone."""
    code, out = run("git", "-C", ROOT, "status", "--porcelain", "--untracked-files=all",
                    "--", "corpus-logs/manifests")
    paths = [l[3:].strip() for l in out.splitlines()
             if code == 0 and l.startswith("?? ") and re.search(r"/cycle-manifest-[^/]+\.json$", l)]
    if not paths:
        return
    stamps = [m.group(1) + ":" + m.group(2) for p in paths
              if (m := re.search(r"\d{4}-\d\d-\d\d-(\d\d)(\d\d)", p))]
    noun = "manifest" if len(paths) == 1 else "manifests"
    msg = (f"Manifest: keep OSINT's {', '.join(stamps)} mirror {noun}\n\n"
           "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n")
    if run("git", "-C", ROOT, "add", "--", *paths)[0] != 0:
        return
    r = subprocess.run(["git", "-C", ROOT, "commit", "-q", "-F", "-", "--", *paths],
                       input=msg, capture_output=True, text=True, encoding="utf-8")
    if r.returncode == 0:
        run("git", "-C", ROOT, "push", "-q")


def dead_links() -> int:
    """`link-check.py owed`'s count; 0 before the first check or if the script fails."""
    _, out = py("link-check.py", "owed")
    m = re.search(r"owed: (\d+)", out)
    return int(m.group(1)) if m else 0


def stage_5() -> int:
    with open(os.path.join(ROOT, "lookups", "maturity-stage-5.csv"), encoding="utf-8", newline="") as f:
        return len({r["study"] for r in csv.DictReader(f) if not r["adopted"]})


def tally() -> str:
    counts = [
        ("bill-notes", messages()),
        ("cells-to-mark", unmarked()),
        ("fetch", len(NUMBERED.findall(read(os.path.join(SHARE, "fetch-list.md"))))),
        ("corpus-housekeeping", len(JOB.findall(read(os.path.join(SHARE, "corpus-housekeeping.md"))))),
        ("prepared", entries("prepared")),
        ("osint-new-queue", entries("osint-new-queue")),
        ("budget", len(FOLLOWUP.findall(read(os.path.join(ROOT, "corpus-logs", "budget-followups.md"))))),
        ("held-facts", held_facts()),
        ("stage-5", stage_5()),
        ("dead-links", dead_links()),
        ("commits", git_count(ROOT, "status", "--porcelain") + git_count(SHARE, "status", "--porcelain")
                    + git_count(HANDOVER, "status", "--porcelain", "--", ".", ":!osint-new-queue")),
        ("unpushed", git_count(ROOT, "log", "--oneline", "@{u}..") + git_count(SHARE, "log", "--oneline", "@{u}..")
                     + git_count(HANDOVER, "log", "--oneline", "@{u}..")),
    ]
    return " ; ".join(f"{k} - {v}" for k, v in counts)


def main() -> int:
    ap = argparse.ArgumentParser(description="What is outstanding, on one line.")
    ap.add_argument("--gates", action="store_true", help="gates only; silent when none is open")
    args = ap.parse_args()

    open_gates = gates()
    keep_manifests()
    lines = [] if args.gates else [tally()]
    if open_gates:
        lines += [f"gate: {g}" for g in open_gates]
    elif not args.gates:
        lines.append("gates: none open")

    if lines:
        print("\n".join(lines))
    return 1 if open_gates else 0


if __name__ == "__main__":
    sys.exit(main())
