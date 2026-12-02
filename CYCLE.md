---
type: runbook
reader: cc
title: The cycle — BUILD then RENDER in one run — instruction for Claude Code
last_reviewed: 2026-10-03
---

# The cycle — BUILD then RENDER in one run — runbook for Claude Code

*(Run when the whole pipeline goes end to end: Job 1 builds `outputs/` from OSINT, Job 2 renders it into the site and deploys. OSINT is read-only throughout. **`documentation/cycle.md` is why each rule here is as it is**; this file is what to run.)*

## This file is a driver, not a third runbook

**`BUILD.md` and `RENDER.md` remain the procedures, unedited and unabridged.** This file fixes where the other jobs go; their rules stay where they live.

## The notes drain runs first

**A cycle opens by clearing what OSINT has asked for** in `C:\CORPUS\manage\corpus-notes.md`, so the fix is in tonight's build.

**Its rules are in** `CLAUDE.md` → *The exchange* and the share's `README.md` → *Conventions*.

**An empty queue writes nothing** — no log line, message or commit. Where the drain did work it writes its own `· **NOTES** ·` line before the build's, naming the numbers closed.

**A note too large for the run does not hold the cycle, and neither does one that fails.** Take the conservative option and state it, never stop to ask: annotate the note with what was established, leave it open at its number, put a line in the build half's message to Bill, and go on to the build. **Never start the build over a half-written share**: commit and push before stage 0, or leave the share untouched.

## A cycle ignores what OSINT sends after it has started

**The base is pinned at stage 2, and the catalogue is the pin** *(Bill, 2026-09-08)*. `report-render._assert_catalogue_current` enforces it:

- a record **deleted** from `raw/` — stop.
- a record **changed** — stop.
- a record **added** — ignored, and said out loud on the run that ignored it.

## The unit review runs at the seam, on unattended cycles only

**One country or region a cycle has all its reports reviewed whole** *(Bill, 2026-12-01; two from 2026-09-17)*: `UNIT-REVIEW.md` is the procedure and `scripts/unit-review.py` picks the units and says whether a review is owed — only on a cycle started by the poll or between 21:00 and 05:00, so a daytime hand-run cycle skips it. **It runs after the build and before the render** so the render publishes what it repaired; it skips itself if the build half did not finish, and a review that fails restores the unit to `HEAD` and never holds the render.

## The seam is a job boundary, not a joint

**The seam check is `RENDER.md` Step 0, run exactly as written.** In a cycle each of its three checks names a defect in *this* run: sentinel still present — BUILD never finished; newest build line missing or `errored` — the build half failed; `outputs/` uncommitted — BUILD's ending sequence did not complete.

**In a cycle there is no repair at the seam.** The cycle stops, does not render, and **does not re-attempt the build**. Log the render half as not run, write the message, stand down. The cycle is finished later by a plain `RENDER.md` run.

## The run

0. **`python scripts/usage.py handover`**, before any other work: it closes the sweep's share of the night in `manage/usage.csv`.
1. **Drain `corpus-notes.md`**, as above. Nothing open — go to 2.
1a. **Run `python scripts/traffic.py pull`**; commit `logs/site-analytics-*.csv` if changed (`Analytics: <newest day>`). A failure is a log line, never a hold.
1b. **Mend dead links**: `python scripts/dead-links-apply.py`. The poll normally ran it at 21:00, before the sweep cycle, so it usually says `none owed`; when not, it batches the links and mends the records in `raw/` itself — no note.
2. **Read the sentinel.** If `logs/.build-in-progress` is present, an earlier build died unaccounted. **In a cycle this is a note, not a stop**: the run about to start is the repair — stage 4 resumes on a set difference. Say in the build line that it resumed.
3. **Run `BUILD.md`, whole, stage 0 to the end of its ending sequence** — including the ending sequence, which is what puts the tree into the state the seam reads.
3a. **Finance upkeep** *(Bill, 2026-10-01; the rule is `documentation/finance-upkeep.md`)*. `python scripts/budget-watch.py poll`, every live library. Then budget readings: `logs/budget-followups.md` and any reading a drained note asked for, oldest first, each by `BUDGET-EXTRACT.md`, **until two hours by the clock are used or nothing is waiting — never stopping early on judgement** *(Bill, 2026-10-02)*. Then judge any deal the finance build printed as `NOT YET ASSESSED` into `lookups/deal-scope.csv`. Rebuild finance if anything moved, commit, and put the number of readings still waiting in the build line.
4. **Run `UNIT-REVIEW.md`** if `python scripts/unit-review.py next` (with `--poll` from the loop) names units, for each in turn. Exit 1 — go to 5. **A maturity study whose handover note has closed** (`lint-prepared.py` names it) **is named in the cycle's closing report and not completed here**: step 5 opens in a fresh session (method §0). **Then `MATURITY-UPDATE.md` → *The rebuild***, one indicator, on `study-update.py next` the same way.
4a. **Claim audit** *(R182)*: `claim-audit.py sample`, a fresh sub-agent a worksheet on its `brief`, `record`, failures repaired before step 5 (docstring). Commit `Audit: claims <date>`.
5. **Run `RENDER.md` Step 0**, unchanged. A stop here ends the cycle.
6. **Run `RENDER.md` Steps 1 to 7**, then its *Log* and its *Mirror*. Unchanged, in order.
7. **Run `python scripts/r2-sync.py --mirror-down --weekly`** — the editions' second copy, idle within a week of its last clean pull. Log a pull: `python scripts/log-line.py copy "<the R2 copy line>"`. Exit 1 is a message to Bill.
7a. **`python scripts/country-reference.py --quarterly`**; `DUE` lines → `documentation/country-reference.md`.
7a. **Run `inventory.py`, `lint-inventory.py` and `lint-concordance.py`** *(R166, R168, R183)*. Commit `manage/inventory/inventory-corpus.*` by path and push; a failure is a housekeeping job.
8. **Rebuild Research's search index, last and alone** *(Bill, 2026-10-29)* `C:\Research\handovers\index-build-for-corpus.md` is the procedure; log it as `log-line.py index`. Each failure is a new block to Bill *(message 102)*.
9. **Then usage**: `usage.py end` (it commits itself), then `usage-log.py now`, `usage-table.py`; commit those two, push. A failure is a log line.

The cycle has no stage of its own; steps 1, 4 and 8 are jobs run where they count.

## What does not change

- **`· **BUILD** ·`, `· **REVIEW** ·` and `· **RENDER** ·`, exactly as each job writes them — no `· **CYCLE** ·` job name.** A `· **NOTES** ·` line precedes them when something was drained.
- **Two message blocks, each written by the half that owes it, when it owes it.**
- **The `.build-in-progress` sentinel stays, and there is no cycle sentinel.** A cycle dying in the render half is repaired by a render or another cycle.
- **Commit discipline is unchanged**: one commit per coherent stage in both halves; the cycle adds none.

## Running unattended — a cycle ends three ways

Both halves forbid stopping to ask; the cycle and **every agent it briefs** inherit that. A cycle **finishes**; or **fails in the build half** (the render is not attempted — the seam declines it); or **fails in the render half** (the build's work is committed, logged and safe). The drain sits ahead of all three and ends none of them. Only the third leaves a cycle half-done, and `RENDER.md` on its own completes it.

## What starts a cycle — `scripts/osint-cycle-ready.py`

**A cycle is owed when a sweep cycle has closed and Corpus has not built since.** The discriminator is the **closed row** in `cycle-manifest.json`, not the mirror copy. `osint-cycle-ready.py` is that judgement: exit **0** ready, **1** not ready, **2** needs a human.

**`scripts/poll-loop.py` runs it** *(Bill, 2026-10-29)*: every 10 minutes in the `CORPUS-POLL` tab, 21:00 to 06:00 unless `lookups/poll-window.csv` moves a night.

- **Under the poll, only a critical error stops a cycle** *(Bill, 2026-10-23)*: exit 2, a message, a push notification, the loop stopped. Uncommitted work is committed first, an open OSINT day is left to the catalogue pin, a dead claim or sentinel is resumed. The trigger's head says what counts as critical.
- **`logs/.hold-cycle` is Bill's switch, the one hold left.** It defers a close without consuming it, and `scripts/corpus-status.py` reports it as a gate.
- **A quiet tick prints one line** and any open gate.
- **Every close fires; there is no minimum interval.**
- **`--skip` passes a close over and loses nothing**: for a night not worth a cycle, or one a cycle starting now supersedes.
- **`--claim` before, `--done` after**; a hand-run cycle need not call `--done`, at the cost of one redundant cycle. `--release` clears a claim by hand.

## Handing over at the seam

**The seam is the right place to stop for context, and the only one** — after the unit review, if one ran; a review is not split across sessions. A fresh session running `RENDER.md` from Step 0 is in exactly the position the cycle would have been in. **Stopping at the seam is a completed build, not an abandoned cycle.** Anywhere else, do not stop deliberately.

## Running the halves separately, and the boundary

Each runbook stands alone exactly as written. Nothing in either half, or here, writes to OSINT — `CLAUDE.md` has the rule.
