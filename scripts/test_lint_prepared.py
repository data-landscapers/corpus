#!/usr/bin/env python3
r"""test_lint_prepared.py — spent, waiting and unresolved are three answers, not two.

    python scripts/test_lint_prepared.py

The failure that matters is a false clear: a handover this passes over stays for ever, which
is how `prepared/` reached 5.3 MB across 33 spent items. So every route to *spent* is
exercised, and every route that must **not** reach it — an open job, a delivery not yet
pulled, and an item naming no closer, which this refuses to guess at.
"""
from __future__ import annotations

import importlib.util
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("lp", HERE / "lint-prepared.py")
lp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lp)

fails: list[str] = []


def check(label, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'}  {label}")
    if not ok:
        print(f"          got {got!r}\n          want {want!r}")
        fails.append(label)


def job(n, body="still owed"):
    return f"## {n} · a job\n\n**Cause.** {body}\n\n"


def build(root: Path, *, open_jobs=(), closed_jobs=(), open_r=(), closed_r=()):
    root.mkdir(parents=True, exist_ok=True)
    (root / "prepared").mkdir(exist_ok=True)
    io.open(root / lp.HOUSEKEEPING, "w", encoding="utf-8").write(
        "# register\n\n## NEXT JOB NUMBER: 999\n\n" + "".join(job(n) for n in open_jobs))
    io.open(root / lp.RESOLVED, "w", encoding="utf-8").write(
        "# resolved\n\n## Done — oldest first\n\n" + "".join(job(n, "done") for n in closed_jobs))
    lines = [f"- [ ] **R{r} [OSINT]** - owed" for r in open_r]
    lines += [f"- [x] **R{r} [OSINT]** - done" for r in closed_r]
    io.open(root / "register.md", "w", encoding="utf-8").write(
        "# register\n\n" + "\n".join(lines) + "\n")


def item(root: Path, name: str, closer: str | None = None, folder=True):
    p = root / "prepared" / name
    if folder:
        p.mkdir(parents=True, exist_ok=True)
        body = "# brief\n\nWhat it does.\n"
        if closer:
            body += f"\n**Closed by:** {closer}\n"
        io.open(p / "BRIEF.md", "w", encoding="utf-8").write(body)
    else:
        io.open(p, "w", encoding="utf-8").write("payload\n")
    return p


def states(root: Path) -> dict:
    src = {"open": lp._read(root / lp.HOUSEKEEPING),
           "resolved": lp._read(root / lp.RESOLVED),
           "register": lp._read(root / "register.md")}
    out = {}
    for name in sorted(os.listdir(root / "prepared")):
        if name == "BRIEF.md":
            continue
        out[name] = lp.verdict(name, str(root / "prepared" / name), str(root), src)[0]
    return out


tmp = Path(tempfile.mkdtemp(prefix="lint-prepared-test-"))
try:
    print("\na job folder resolves itself")
    r = tmp / "jobs"
    build(r, open_jobs=(77,), closed_jobs=(88, 89, 117))
    for n in ("job-88", "job-89-117", "job-77", "job-88-77", "job-999"):
        item(r, n)
    s = states(r)
    check("a closed job is spent", s["job-88"], "spent")
    check("every number in the name has to be closed", s["job-89-117"], "spent")
    check("an open job is waiting", s["job-77"], "live")
    check("one open number keeps the whole folder", s["job-88-77"], "live")
    check("a number in neither register is unresolved", s["job-999"], "unresolved")

    print("\na closed name is not enough on its own")
    r = tmp / "still-needed"
    build(r, closed_jobs=(96, 105, 107, 116))
    for n in ("job-96-116", "job-105", "job-107"):
        item(r, n)
    with io.open(r / lp.HOUSEKEEPING, "a", encoding="utf-8") as fh:
        fh.write(job(121, "its input is `prepared\\job-105\\entity-fragments.csv` and "
                          "`prepared/job-96-116/entity-variants.csv`"))
        fh.write(job(122, "nothing of the others"))
    s = states(r)
    check("a folder an open job still names is waiting", s["job-96-116"], "live")
    check("with a backslash path too", s["job-105"], "live")
    check("and a folder nobody names stays spent", s["job-107"], "spent")

    r = tmp / "closed-mention"
    build(r, open_jobs=(5,))
    item(r, "job-107")
    with io.open(r / lp.RESOLVED, "a", encoding="utf-8") as fh:
        fh.write(job(107, "its input was `prepared/job-107/x.csv`"))
    check("a closed job naming it does not save it", states(r)["job-107"], "spent")

    print("\nthe drop lists, which carry their own answer")
    r = tmp / "drops"
    build(r)
    item(r, "status-acquire-TUN-drops-absorbed-2026-09-19.csv", folder=False)
    item(r, "status-acquire-KEN-drops.csv", folder=False)
    s = states(r)
    check("absorbed is spent", s["status-acquire-TUN-drops-absorbed-2026-09-19.csv"], "spent")
    check("not yet absorbed is waiting", s["status-acquire-KEN-drops.csv"], "live")

    print("\nanything else says who closes it")
    r = tmp / "briefs"
    build(r, open_jobs=(50,), closed_jobs=(60,), open_r=("49",), closed_r=("31", "35"))
    item(r, "hero-batch", closer="review 4 register R31")
    item(r, "lens", closer="R35")
    item(r, "owed-r", closer="R49")
    item(r, "owed-job", closer="housekeeping job 50")
    item(r, "done-job", closer="job 60")
    item(r, "silent")
    item(r, "vague", closer="Bill says so")
    item(r, "unknown-r", closer="R404")
    s = states(r)
    check("a closed review line is spent", s["hero-batch"], "spent")
    check("a bare R-number works too", s["lens"], "spent")
    check("an open review line is waiting", s["owed-r"], "live")
    check("an open job named in a brief is waiting", s["owed-job"], "live")
    check("a closed job named in a brief is spent", s["done-job"], "spent")
    check("no Closed by line is unresolved, not spent", s["silent"], "unresolved")
    check("a closer naming nothing citable is unresolved", s["vague"], "unresolved")
    check("an R-line in no register is unresolved", s["unknown-r"], "unresolved")

    print("\na bare file takes the folder's brief")
    r = tmp / "bare"
    build(r, closed_r=("31",))
    io.open(r / "prepared" / "BRIEF.md", "w", encoding="utf-8").write(
        "# the hero series\n\n**Closed by:** R31\n")
    item(r, "hero-00.jsonl", folder=False)
    check("resolved from the sibling brief", states(r)["hero-00.jsonl"], "spent")
    check("and the shared brief is not itself an item", "BRIEF.md" in states(r), False)

    print("\nthe nightly rebuild's folder is closed by the pull")
    r = tmp / "pull"
    build(r)
    item(r, "maturity-study-rebuilt", closer="the pull. Delivered under the standing osint-notes 237.")
    waiting = item(r, "maturity-study-waiting", closer="the pull.")
    io.open(waiting / "READY", "w", encoding="utf-8").write("")
    s = states(r)
    check("READY still there, it waits for the pull", s["maturity-study-waiting"], "live")
    check("READY gone, it is spent", s["maturity-study-rebuilt"], "spent")

    print("\nexit codes")
    r = tmp / "exit-clean"
    build(r, open_jobs=(1,))
    item(r, "job-1")
    check("nothing spent exits 0", lp.main(["--share", str(r)]), 0)
    r = tmp / "exit-dirty"
    build(r, closed_jobs=(1,))
    item(r, "job-1")
    check("something spent exits 1", lp.main(["--share", str(r)]), 1)
    r = tmp / "exit-empty"
    build(r)
    check("an empty prepared/ exits 0", lp.main(["--share", str(r)]), 0)
    r = tmp / "exit-none"
    r.mkdir()
    io.open(r / lp.HOUSEKEEPING, "w", encoding="utf-8").write("# x\n")
    check("no prepared/ at all exits 0", lp.main(["--share", str(r)]), 0)
    check("no register exits 2", lp.main(["--share", str(tmp / "nope")]), 2)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# An open entry ends at the next entry of any state: a closed line below an open one is not part of it.
_reg = ("- [ ] **R80 [X]** open thing\n- [x] **R87 [C]** deliver prepared/R87 here\n"
        "- [ ] **R90 [X]** uses prepared/R99/x\n")
check("a closed line is not folded into the open entry above it",
      lp.cited_by_open("R87", {"open": "", "register": _reg}), "")
check("an open line naming the folder still holds it",
      lp.cited_by_open("R99", {"open": "", "register": _reg}), "review line R90")

print()
print("all cases pass" if not fails else f"{len(fails)} of the cases FAILED")
sys.exit(1 if fails else 0)
