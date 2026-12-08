#!/usr/bin/env python3
r"""lint-prepared.py — a handover leaves `prepared/` when what it was for has closed.

    python scripts/lint-prepared.py
    python scripts/lint-prepared.py --share some/other/dir   # for tests

`C:\OSINT\prepared\` holds what the sweep cycle pulls or absorbs: since housekeeping 112
(2026-12-04) a maturity study's evidence and status-acquire's drop lists, nothing else, because a change the
evidence store needs is now made there by the run that finds it, not handed over. **Nothing
had ever been deleted from it** before this lint (5.3 MB across 33 spent items by 2026-09-20),
so it names what is spent; the run that sees it deletes it and commits in `C:\OSINT`.

**A closed name is necessary and not sufficient** *(2026-09-20)*: the first prune deleted two
folders named for struck jobs whose files were the only copy of an open job's input. So every
item is first tested against the **open** entries of the register and the review registers;
one that still names it is waiting, whatever it is called. Paths are matched with either
separator.

What it resolves:

- **`job-NN`, `job-NN-MM`** — every number against `corpus-housekeeping.md` (open, a `## NN ·`
  heading) and `corpus-housekeeping-resolved.md` (closed). Spent when all are closed.
- **`status-acquire-{ISO3}-drops-absorbed-*.csv`** — spent by its name: the close renames a
  drop list so when it absorbs it (`C:/OSINT/STATUS-ACQUIRE.md`). Un-renamed, it is waiting.
- **Anything else** — the `Closed by:` line of its `BRIEF.md` (its own, or one beside a bare
  file): **the pull** is spent once `READY` is gone; `job NN` and `RNN` resolve as above and
  against the strategic review registers. **An item naming no closer is reported, not
  failed**: guessing spent deletes work, guessing waiting is how silt accumulated.

Exit: 0 nothing spent is sitting there, 1 something spent is (the prune is owed), 2 no register.
"""
from __future__ import annotations

import argparse
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.environ.get("CORPUS_OSINT_XFER", os.path.join(ROOT, "corpus-manage"))
HANDOVER = os.environ.get("CORPUS_HANDOVER", r"C:\OSINT")  # holds `prepared/`

HOUSEKEEPING = "corpus-housekeeping.md"
RESOLVED = "corpus-housekeeping-resolved.md"
# The review registers, read together: numbering continues across reviews, so an R-line names
# one line in whichever file holds it. Local only, in Corpus, since 2026-12-02.
REVIEWS = os.path.join(ROOT, "documentation", "strategic-reviews")
REGISTERS = ("strategic-review-register*.md",)

DROPS_ABSORBED = re.compile(r"^status-acquire-[A-Z]{3}-drops-absorbed-\d{4}-\d{2}-\d{2}\.csv$")
DROPS_LIVE = re.compile(r"^status-acquire-[A-Z]{3}-drops\.csv$")
JOB_DIR = re.compile(r"^job-(\d+(?:-\d+)*)$")
CLOSED_BY = re.compile(r"^\s*(?:\*\*)?Closed by:(?:\*\*)?\s*(.+?)\s*$", re.M | re.I)
REF_JOB = re.compile(r"\bjob\s*#?\s*(\d+)\b", re.I)
REF_R = re.compile(r"\bR(\d+[a-zA-Z]?)\b")
JOB_HEAD = re.compile(r"^## (\d+) ·", re.M)
OPEN_R = re.compile(r"^- \[ \] \*\*(R\d+[a-zA-Z]?)\b", re.M)
R_END = re.compile(r"^(?:- \[|#)", re.M)


def _read(path) -> str:
    try:
        return io.open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def job_state(num: str, open_src: str, resolved_src: str) -> str:
    """`open`, `closed` or `unknown` for one housekeeping job number. A finished job moves
    whole to the resolved file under the same `## NN ·` heading."""
    head = rf"^## {num} ·"
    if re.search(head, open_src, re.M):
        return "open"
    return "closed" if re.search(head, resolved_src, re.M) else "unknown"


def r_state(ref: str, register_src: str) -> str:
    """`open`, `closed` or `unknown` for one review-register R-line."""
    if re.search(rf"^- \[x\] \*\*R{ref}\b", register_src, re.M | re.I):
        return "closed"
    if re.search(rf"^- \[ \] \*\*R{ref}\b", register_src, re.M | re.I):
        return "open"
    return "unknown"


def closer_of(path: str, root: str) -> str:
    """The `Closed by:` line of an item's brief, its own or the one beside a bare file."""
    for candidate in (os.path.join(path, "BRIEF.md"),
                      os.path.join(root, "prepared", "BRIEF.md")):
        m = CLOSED_BY.search(_read(candidate))
        if m:
            return m.group(1).strip()
    return ""


def _entries(text: str, head: re.Pattern, end: re.Pattern):
    """`(label, body)` for each entry `head` starts; an entry ends at the next entry of any
    state or a heading, so a closed line is never folded into the open one above it."""
    for m in head.finditer(text):
        nxt = end.search(text, m.end())
        yield m.group(1), text[m.start(): nxt.start() if nxt else len(text)]


def cited_by_open(name: str, src: dict) -> str:
    """What open register entry names this item, or an empty string."""
    pat = r"prepared[\\/]%s\b" % re.escape(name)
    for label, body in _entries(src["open"], JOB_HEAD, re.compile(r"^#{1,2} ", re.M)):
        if re.search(pat, body):
            return f"housekeeping job {label}"
    for label, body in _entries(src["register"], OPEN_R, R_END):
        if re.search(pat, body):
            return f"review line {label}"
    return ""


def _as(state: str) -> str:
    return {"closed": "spent", "open": "live"}.get(state, "unresolved")


def verdict(name: str, path: str, root: str, src: dict) -> tuple[str, str]:
    """`(state, why)` for one entry in `prepared/`. State is spent, live or unresolved."""
    if DROPS_ABSORBED.match(name):
        return "spent", "renamed `-drops-absorbed-`, which is what the close does to it"
    if DROPS_LIVE.match(name):
        return "live", "an acquisition drop list not yet absorbed"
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

    closer = closer_of(path, root)
    if not closer:
        return "unresolved", ("no `Closed by:` in a brief. Name the job or review line that "
                              "retires it, so a later run can tell spent from waiting")
    if closer.lower().startswith("the pull"):
        if os.path.exists(os.path.join(path, "READY")):
            return "live", "the nightly rebuild's delivery, waiting for the sweep's pull"
        return "spent", "the nightly rebuild's delivery, pulled"
    jm, rm = REF_JOB.search(closer), REF_R.search(closer)
    if jm:
        s = job_state(jm.group(1), src["open"], src["resolved"])
        return _as(s), f"brief says closed by housekeeping job {jm.group(1)}, which is {s}"
    if rm:
        s = r_state(rm.group(1), src["register"])
        return _as(s), f"brief says closed by review line R{rm.group(1)}, which is {s}"
    return "unresolved", f"`Closed by: {closer}` names no job number or R-line"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Spent handovers do not sit in prepared/.")
    ap.add_argument("--share", default=SHARE, help="the folder holding the register")
    ap.add_argument("--handover", help="holds prepared/ (default: --share if given, else C:/OSINT)")
    a = ap.parse_args(argv)

    if not os.path.isfile(os.path.join(a.share, HOUSEKEEPING)):
        print(f"lint-prepared: no {HOUSEKEEPING} in {a.share}. Set CORPUS_OSINT_XFER or "
              f"pass --share.")
        return 2
    root = a.handover or (a.share if a.share != SHARE else HANDOVER)
    prepared = os.path.join(root, "prepared")
    if not os.path.isdir(prepared):
        print("lint-prepared: ok - no prepared/ folder, so nothing is waiting in it.")
        return 0

    src = {"open": _read(os.path.join(a.share, HOUSEKEEPING)),
           "resolved": _read(os.path.join(a.share, RESOLVED)),
           "register": "\n".join(_read(p) for g in REGISTERS
                                 for p in sorted(glob.glob(os.path.join(REVIEWS, g)))
                                 if "-comments-" not in os.path.basename(p))}

    spent, live, unresolved = [], [], []
    for name in sorted(os.listdir(prepared)):
        if name == "BRIEF.md":
            continue
        state, why = verdict(name, os.path.join(prepared, name), root, src)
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
