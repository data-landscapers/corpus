---
type: runbook
reader: cc
title: The cycle — BUILD then RENDER in one run — instruction for Claude Code
last_reviewed: 2026-10-03
---

# The cycle — BUILD then RENDER in one run — runbook for Claude Code

*(Run when the whole pipeline goes end to end: Job 1 builds `outputs/` from OSINT, Job 2 renders it into the site and deploys. **`documentation/cycle.md` is why each rule here is as it is**; this file is what to run.)*

## This file is a driver, not a third runbook

**`BUILD.md` and `RENDER.md` remain the procedures, unedited and unabridged.** This file fixes where the other jobs go; their rules stay where they live.

## A cycle ignores what the sweep changes after it has started

**The base is pinned at stage 2, and the catalogue is the pin** *(Bill, 2026-09-08)*. `report-render._assert_catalogue_current` enforces it:

- a record **deleted** from `raw/` — stop.
- a record **changed** — stop.
- a record **added** — ignored, and said out loud on the run that ignored it.

## The unit review runs at the seam, on unattended cycles only

**One country or region a cycle has all its reports reviewed whole** *(Bill, 2026-12-01; two from 2026-09-17)*: `UNIT-REVIEW.md` is the procedure and `scripts/unit-review.py` picks the units and says whether a review is owed — only on a cycle started by the poll or between 21:00 and 05:00, so a daytime hand-run cycle skips it. **It runs after the build and before the render** so the render publishes what it repaired; it skips itself if the build half did not finish, and a review that fails restores the unit to `HEAD` and never holds the render.

## The seam is a job boundary, not a joint

**The seam check is `RENDER.md` Step 0, run exactly as written.** In a cycle each of its three checks names a defect in *this* run: sentinel still present — BUILD never finished; newest build line missing or `errored` — the build half failed; `outputs/` uncommitted — BUILD's ending sequence did not complete.

**In a cycle there is no repair at the seam.** The cycle stops, does not render, and **does not re-attempt the build**. Log the render half as not run, write the message, stand down. The cycle is finished later by a plain `RENDER.md` run.

## Usage never shortens a cycle

**A cycle works every step whole: stage 4 the full work order, 3a its two hours** *(Bill, 2026-12-07)*. The nightly usage figure is a floor to reach, never a ceiling to stop under, and no run can read live usage anyway. On 6 December a cycle stopped stage 4 at 15 of 53 units and skipped 3a "to keep usage near the target", using 1 point of 6 available.

## The run

0. **`python scripts/usage.py handover`** first (`corpus-manage/usage.csv`).
1a. **Run `python scripts/traffic.py pull`**; commit `corpus-logs/site-analytics-*.csv` if changed (`Analytics: <newest day>`). A failure is a log line, never a hold.
1b. **Mend dead links**: `python scripts/dead-links-apply.py`. The poll normally ran it at 21:00, before the sweep cycle, so it usually says `none owed`; when not, it batches the links and mends the records in `raw/` itself — no note.
2. **Read the sentinel.** If `corpus-logs/.build-in-progress` is present, an earlier build died unaccounted. **In a cycle this is a note, not a stop**: the run about to start is the repair — stage 4 resumes on a set difference. Say in the build line that it resumed.
3. **Run `BUILD.md`, whole, stage 0 to the end of its ending sequence** — including the ending sequence, which is what puts the tree into the state the seam reads.
3a. **Finance upkeep** *(Bill, 2026-10-01; the rule is `documentation/finance-upkeep.md`)*. `python scripts/log-line.py --start budget-extract` first, `python scripts/stage-spend.py --mark build finance` last. `python scripts/budget-watch.py poll`, every live library. Then budget readings: `corpus-logs/budget-followups.md` and any reading a housekeeping job asks for, oldest first, each by `BUDGET-EXTRACT.md`, **until two hours by the clock are used or nothing is waiting — never stopping early on judgement** *(Bill, 2026-10-02)*. Then judge any deal the finance build printed as `NOT YET ASSESSED` into `lookups/deal-scope.csv`. Rebuild finance if anything moved, commit, and put the number of readings still waiting in the build line.
4. **Run `UNIT-REVIEW.md`** if `python scripts/unit-review.py next` (with `--poll` from the loop) names units, for each in turn. Exit 1 — go to 5. **A maturity study whose delivery the sweep has pulled** (`lint-prepared.py` calls it spent) **is named in the cycle's closing report and not completed here**: step 5 opens in a fresh session (method §0). **Then `MATURITY-UPDATE.md` → *The rebuild***, one indicator, on `study-update.py next` the same way.
4a. **Claim audit** *(R182)*: `claim-audit.py sample`, a fresh sub-agent a worksheet on its `brief`, `record`, failures repaired before step 5 (docstring). Then `lint-verbatim.py`: each sentence it lists is rewritten in our own words before step 5, and `corpus-logs/verbatim.csv` goes in the same commit, `Audit: claims <date>`.
5. **Run `RENDER.md` Step 0**, unchanged. A stop here ends the cycle.
6. **Run `RENDER.md` Steps 1 to 7**, then its *Log* and its *Mirror*. Unchanged, in order.
7. **Run `python scripts/r2-sync.py --mirror-down --weekly`** — the editions' second copy, idle within a week of its last clean pull. `python scripts/log-line.py --start copy` first; log a pull: `python scripts/log-line.py copy "<the R2 copy line>"`. Exit 1 is a message to Bill.
7a. **`python scripts/country-reference.py --quarterly`**; `DUE` lines → `documentation/country-reference.md`.
7a. **Run `inventory.py`, `lint-inventory.py` and `lint-concordance.py`** *(R166, R168, R183)*. Commit `corpus-manage/inventory/inventory-corpus.*` by path and push; a failure is a housekeeping job.
7b. **Run `python scripts/cells-to-mark.py`** *(R213)*, idle but on Mondays. Restage each cell it prints as `WRONG`, `--kind ruling`. Commit `corpus-logs/claim-audit.csv` and the share's `cells-to-mark.md`.
7c. **Missing sources** *(Bill, 2027-01-01)*: `python scripts/missing-sources.py fetch`; then `due`, and on `DUE` the monthly review in `documentation/missing-sources.md`. Commit `lookups/missing-sources.csv`. A failure is a log line.
7d. **External datasets**: `python scripts/dataset-watch.py check`. Commit `lookups/dataset-watch.csv` and any job it registers. A failure is a log line.
8. **Rebuild Research's search index, last and alone** *(Bill, 2026-10-29)* `C:\Research\handovers\index-build-for-corpus.md` is the procedure; `log-line.py --start index` first, log it as `log-line.py index`. Each failure is a new block to Bill *(message 102)*.
9. **Then usage**: `weekly-spend.py --write` (idle until a week ends), then `usage.py end`; commit, push. A failure is a log line.

The cycle has no stage of its own.

## What does not change

- **`· **BUILD** ·`, `· **REVIEW** ·` and `· **RENDER** ·`, exactly as each job writes them — no `· **CYCLE** ·` job name.**
- **Two message blocks, each written by the half that owes it, when it owes it.**
- **The `.build-in-progress` sentinel stays, and there is no cycle sentinel.** A cycle dying in the render half is repaired by a render or another cycle.
- **Commit discipline is unchanged**: one commit per coherent stage in both halves; the cycle adds none.

## Running unattended — a cycle ends three ways

Both halves forbid stopping to ask; the cycle and **every agent it briefs** inherit that. A cycle **finishes**; or **fails in the build half** (the render is not attempted — the seam declines it); or **fails in the render half** (the build's work is committed, logged and safe). Only the third leaves a cycle half-done, and `RENDER.md` on its own completes it.

## What starts a cycle — `scripts/osint-cycle-ready.py`

**A cycle is owed when a sweep cycle has closed and Corpus has not built since.** The discriminator is the **closed row** in `cycle-manifest.json`, not the mirror copy. `osint-cycle-ready.py` is that judgement: exit **0** ready, **1** not ready, **2** needs a human.

**`scripts/poll-loop.py` runs it** *(Bill, 2026-10-29)*: every 10 minutes in the `CORPUS-POLL` tab, 21:00 to 06:00 unless `lookups/poll-window.csv` moves a night, and every five minutes outside those hours, so a sweep closing late still gets its cycle *(Bill, 2026-12-18)*.

- **Under the poll, only a critical error stops a cycle** *(Bill, 2026-10-23)*: exit 2, a message, a push notification, the loop stopped. Uncommitted work is committed first, an open OSINT day is left to the catalogue pin, a dead claim or sentinel is resumed. The trigger's head says what counts as critical.
- **`corpus-logs/.hold-cycle` is Bill's switch, the one hold left.** It defers a close without consuming it, and `scripts/corpus-status.py` reports it as a gate.
- **A quiet tick prints one line** and any open gate.
- **Every close fires; there is no minimum interval.**
- **`--skip` passes a close over and loses nothing**: for a night not worth a cycle, or one a cycle starting now supersedes.
- **`--claim` before, `--done` after**; a hand-run cycle need not call `--done`, at the cost of one redundant cycle. `--release` clears a claim by hand.

## Handing over at the seam

**The seam is the right place to stop for context, and the only one** — after the unit review, if one ran; a review is not split across sessions. A fresh session running `RENDER.md` from Step 0 is in exactly the position the cycle would have been in. **Stopping at the seam is a completed build, not an abandoned cycle.** Anywhere else, do not stop deliberately.

## Running the halves separately, and the boundary

Each runbook stands alone exactly as written.
