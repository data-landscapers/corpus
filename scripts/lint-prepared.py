#!/usr/bin/env python3
r"""lint-prepared.py — handed-over work leaves the share when the job that wanted it closes.

    python scripts/lint-prepared.py
    python scripts/lint-prepared.py --share some/other/dir   # for tests

`prepared/` is work CORPUS hands OSINT ready to run: a patch series, or a script with its
input, with a `BRIEF.md` saying what it does. OSINT checks it and applies it itself. The
share's `README.md` said all of that and then stopped, so **nothing had ever been deleted
from `prepared/` since the repository began on 2026-08-20** — by 2026-09-20 it held 5.3 MB
across 33 items, every one of them spent. This is what stops that happening again.

**The rule is the notes rule, applied to a folder**: when the job that wanted the handover
closes, the handover goes, in the commit that records the close. Deleted rather than
archived — git holds every byte, and the register's done-note is the account of what the job
did. A numbered note is archived because a closed number still has to resolve for anything
citing it; a spent patch series has no such reader.

**CORPUS prunes, and it can tell without asking.** The closure signal lives in the share
itself — `osint-housekeeping-resolved.md` for a job, the strategic review register for an
R-line, the `-drops-absorbed-` rename for an acquisition drop list — so establishing that a
handover is spent needs no OSINT process file and stays inside the interface. That is the
whole reason this is CORPUS's chore and not OSINT's.

**A closed name is necessary and not sufficient** *(note 40, 2026-09-20)*. The first prune
deleted `job-96-116/` and `job-105/` on the strength of their names — 96, 116 and 105 were all
struck — and their files were the registered inputs to housekeeping **121 and 122**, which were
open, and were the only copy. OSINT lost two days of a backlog session to it. So every item is
first tested against the **open** entries of both registers: one that still names it is waiting,
whatever its folder is called. The registers write the path both ways round, so the folder name
is matched with either separator.

What it resolves, and how:

- **`job-NN`, `job-NN-MM`** — every number in the name is looked up in the housekeeping
  registers. Spent when all of them are struck to the resolved file and none is still open.
- **`note-NNN`** — a handover Corpus asked for in a `osint-notes` note rather than a job,
  because only OSINT issues job numbers. Spent when the note has moved to the resolved file.
- **`status-acquire-{ISO3}-drops-absorbed-*.csv`** — spent by its own name: `status-acquire.md`
  defines that rename as what OSINT does when the close absorbs the list. A `…-drops.csv`
  that has *not* been renamed is live and is left alone.
- **Anything else** — read `Closed by:` from its `BRIEF.md` (its own, or a sibling for a bare
  file) and resolve `job NN` against the housekeeping registers, `osint-notes NNN`
  against the notes files or `RNN` against the review register. **An item that names no
  closer is reported, not failed**: this cannot tell a
  handover nobody has got to from one whose closer was never written down, and guessing in
  either direction is worse than saying so.

Exit: 0 nothing spent is sitting there, 1 something spent is (the prune is owed), 2 no share.
"""
from __future__ import annotations

import argparse
import io
import os
import glob
import re
import sys

SHARE = os.environ.get("CORPUS_OSINT_XFER", r"C:\CORPUS\manage")
HANDOVER = os.environ.get("CORPUS_HANDOVER", r"C:\OSINT")  # holds `prepared/`

HOUSEKEEPING = "osint-housekeeping.md"          # OSINT's register
NOTES = "osint-notes.md"
NOTES_RESOLVED = "osint-notes-resolved.md"
RESOLVED = "osint-housekeeping-resolved.md"
# The review registers, read together: numbering continues across reviews, so an R-line names one line
# in whichever file holds it. They live in Corpus, local only, since 2026-12-02.
REVIEWS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "documentation", "strategic-reviews")
REGISTERS = ("strategic-review-register*.md",)

ARCHIVED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "documentation", "archived")  # the two osint archives, local only


def in_share(share: str, name: str) -> str:
    """`name` in the share, or in `documentation/archived/` for an archive that left the real one."""
    path = os.path.join(share, name)
    if share == SHARE and not os.path.exists(path):
        return os.path.join(ARCHIVED, name)
    return path


JOB_DIR = re.compile(r"^job-(\d+(?:-\d+)*)$")
NOTE_DIR = re.compile(r"^note-(\d+)$")
DROPS_ABSORBED = re.compile(r"^status-acquire-[A-Z]{3}-drops-absorbed-\d{4}-\d{2}-\d{2}\.csv$")
DROPS_LIVE = re.compile(r"^status-acquire-[A-Z]{3}-drops\.csv$")
CLOSED_BY = re.compile(r"^\s*(?:\*\*)?Closed by:(?:\*\*)?\s*(.+?)\s*$", re.M | re.I)
REF_JOB = re.compile(r"\bjob\s*#?\s*(\d+)\b", re.I)
REF_R = re.compile(r"\bR(\d+[a-zA-Z]?)\b")
REF_NOTE = re.compile(r"\b(?:notes?-for-osint|osint-notes?)\s*#?\s*(\d+)\b", re.I)  # old name in old briefs


def _read(path: str) -> str:
    try:
        return io.open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def job_state(num: str, open_src: str, resolved_src: str) -> str:
    """`closed`, `open` or `unknown` for one housekeeping job number.

    The registers mark a struck job with an `x` prefix at the head of its line and leave the
    number alone, so the two tests are `^xNN.` in the resolved file and `^NN.` in the open
    one. Both are checked rather than one: a job present in neither is `unknown`, and an
    unknown is not the same as a closed one."""
    closed = re.search(rf"^x{num}\.\s", resolved_src, re.M) is not None
    still_open = re.search(rf"^{num}\.\s", open_src, re.M) is not None
    if still_open:
        return "open"
    return "closed" if closed else "unknown"


def note_state(num: str, open_src: str, resolved_src: str) -> str:
    """`closed`, `open` or `unknown` for one osint-notes number.

    Notes head their text `**164** [ACT] (date)` or, in older ones, `### 164.`. Closing moves
    the whole note to the resolved file and leaves nothing at the number, so presence in the
    open file is open and presence only in the resolved one is closed."""
    head = rf"^(?:\*\*{num}\*\*|#+ {num}\.)"
    if re.search(head, open_src, re.M):
        return "open"
    return "closed" if re.search(head, resolved_src, re.M) else "unknown"


def r_state(ref: str, register_src: str) -> str:
    """`closed`, `open` or `unknown` for one review-register R-line."""
    if re.search(rf"^- \[x\] \*\*R{ref}\b", register_src, re.M | re.I):
        return "closed"
    if re.search(rf"^- \[ \] \*\*R{ref}\b", register_src, re.M | re.I):
        return "open"
    return "unknown"


def closer_of(path: str, root: str) -> str:
    """The `Closed by:` line of an item's brief, or an empty string.

    A folder carries its own `BRIEF.md`. A bare file handed over on its own — a JSONL batch,
    a drop list — has no folder to put one in, so a `BRIEF.md` sitting beside it in
    `prepared/` is read instead; that is the only place a bare file's closer can live."""
    for candidate in (os.path.join(path, "BRIEF.md"),
                      os.path.join(root, "prepared", "BRIEF.md")):
        m = CLOSED_BY.search(_read(candidate))
        if m:
            return m.group(1).strip()
    return ""


OPEN_JOB = re.compile(r"^(\d+)\.\s", re.M)
OPEN_R = re.compile(r"^- \[ \] \*\*(R\d+[a-zA-Z]?)\b", re.M)
ENTRY_END = re.compile(r"^(?:- \[|#|\d+\.\s)", re.M)


def cited_by_open(name: str, src: dict) -> str:
    """What open register entry names this item, or an empty string.

    Both registers write the path either way round (`prepared\\job-105\\…` and
    `prepared/job-105/…`), so the folder name alone is matched and both separators are
    accepted. Only the entries that are still **open** are searched: a closed job naming the
    folder is the ordinary case and is what makes it spent."""
    for text, pat, what in ((src["open"], OPEN_JOB, "housekeeping job"),
                            (src["register"], OPEN_R, "review line")):
        for m in pat.finditer(text):
            # An entry ends at the next entry of **any** state, or a heading. Ending it at the next
            # open one folded every closed line in between into it, so a done R87 read as named
            # by the open R80 above it (2026-09-25).
            nxt = ENTRY_END.search(text, m.end())
            body = text[m.start(): nxt.start() if nxt else len(text)]
            if re.search(r"prepared[\\/]%s\b" % re.escape(name), body):
                return f"{what} {m.group(1)}"
    return ""


def verdict(name: str, path: str, root: str, src: dict) -> tuple[str, str]:
    """`(state, why)` for one entry in `prepared/`. State is spent, live or unresolved."""
    if DROPS_ABSORBED.match(name):
        return "spent", "renamed `-drops-absorbed-`, which is what OSINT's close does to it"
    if DROPS_LIVE.match(name):
        return "live", "an acquisition drop list not yet absorbed"

    # **A folder's name is not the whole of who needs it** *(note 40, 2026-09-20)*. The first
    # prune deleted `job-96-116/` and `job-105/` because 96, 116 and 105 were all struck — and
    # their files were the registered inputs to jobs 121 and 122, which were open, and were the
    # only copy. So the closed-name test is necessary and not sufficient: an item still named by
    # an **open** entry in either register is waiting, whatever its folder is called.
    named = cited_by_open(name, src)
    if named:
        return "live", f"still named by {named}, which is open"

    m = JOB_DIR.match(name)
    if m:
        nums = m.group(1).split("-")
        states = {n: job_state(n, src["open"], src["resolved"]) for n in nums}
        if all(v == "closed" for v in states.values()):
            return "spent", "housekeeping job(s) " + ", ".join(nums) + " closed"
        openish = [n for n, v in states.items() if v == "open"]
        if openish:
            return "live", "housekeeping job(s) " + ", ".join(openish) + " still open"
        return "unresolved", ("housekeeping job(s) "
                              + ", ".join(n for n, v in states.items() if v == "unknown")
                              + " are in neither register")

    m = NOTE_DIR.match(name)
    if m:
        s = note_state(m.group(1), src["notes"], src["notes_resolved"])
        return ({"closed": "spent", "open": "live"}.get(s, "unresolved"),
                f"osint-notes {m.group(1)} is {s}")

    closer = closer_of(path, root)
    if not closer:
        return "unresolved", ("no `Closed by:` in a brief. Name the job, note or review line that "
                              "retires it, so a later run can tell spent from waiting")
    # The nightly maturity rebuild has no note of its own *(Bill, 2026-10-17)*: its folder is spent
    # when OSINT's pull has taken `READY`, and `study-stage.py ready` writes the brief beside it.
    if closer.lower().startswith("the pull"):
        if os.path.exists(os.path.join(path, "READY")):
            return "live", "the nightly rebuild's delivery, waiting for OSINT's pull"
        return "spent", "the nightly rebuild's delivery, pulled"
    # A folder named for what it holds rather than for a number: a maturity study's evidence,
    # `maturity-study-health/`, is retired by the note that announced it.
    nm = REF_NOTE.search(closer)
    if nm:
        s = note_state(nm.group(1), src["notes"], src["notes_resolved"])
        return ({"closed": "spent", "open": "live"}.get(s, "unresolved"),
                f"brief says closed by osint-notes {nm.group(1)}, which is {s}")
    jm, rm = REF_JOB.search(closer), REF_R.search(closer)
    if jm:
        s = job_state(jm.group(1), src["open"], src["resolved"])
        return ({"closed": "spent", "open": "live"}.get(s, "unresolved"),
                f"brief says closed by housekeeping job {jm.group(1)}, which is {s}")
    if rm:
        s = r_state(rm.group(1), src["register"])
        return ({"closed": "spent", "open": "live"}.get(s, "unresolved"),
                f"brief says closed by review line R{rm.group(1)}, which is {s}")
    return "unresolved", f"`Closed by: {closer}` names no job number, note or R-line"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Spent handovers do not sit in the share.")
    ap.add_argument("--share", default=SHARE, help="the exchange folder")
    ap.add_argument("--handover", help="holds prepared/ (default: --share if given, else C:/OSINT)")
    a = ap.parse_args(argv)

    if not os.path.isdir(a.share):
        print(f"lint-prepared: the share is not at {a.share}. Set CORPUS_OSINT_XFER or "
              f"pass --share.")
        return 2
    root = a.handover or (a.share if a.share != SHARE else HANDOVER)
    prepared = os.path.join(root, "prepared")
    if not os.path.isdir(prepared):
        print("lint-prepared: ok - no prepared/ folder, so nothing is waiting in it.")
        return 0

    src = {"open": _read(os.path.join(a.share, HOUSEKEEPING)),
           "resolved": _read(in_share(a.share, RESOLVED)),
           "register": "\n".join(_read(p) for g in REGISTERS
                                   for p in sorted(glob.glob(os.path.join(REVIEWS, g)))
                                   if "-comments-" not in os.path.basename(p)),
           "notes": _read(os.path.join(a.share, NOTES)),
           "notes_resolved": _read(in_share(a.share, NOTES_RESOLVED))}

    spent, live, unresolved = [], [], []
    for name in sorted(os.listdir(prepared)):
        if name == "BRIEF.md":
            continue
        path = os.path.join(prepared, name)
        state, why = verdict(name, path, root, src)
        {"spent": spent, "live": live, "unresolved": unresolved}[state].append((name, why))

    for name, why in unresolved:
        print(f"lint-prepared: note - {name}: {why}.")
    for name, why in live:
        print(f"lint-prepared: waiting - {name}: {why}.")
    for name, why in spent:
        print(f"lint-prepared: FAIL - {name} is spent ({why}) and is still in prepared/. "
              f"Delete it and commit in C:/OSINT - git holds it.")
    if spent:
        print(f"lint-prepared: {len(spent)} spent item(s) to prune, {len(live)} waiting, "
              f"{len(unresolved)} unresolved.")
        return 1
    print(f"lint-prepared: ok - nothing spent in prepared/; {len(live)} waiting, "
          f"{len(unresolved)} unresolved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
