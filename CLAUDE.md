---
type: doc
reader: cc
title: CLAUDE.md — Corpus (the public site)
last_reviewed: 2026-10-06
---

# CLAUDE.md — Corpus

This repo holds the Phase 3 public site: design record, prototypes, and whatever is built to serve `outputs/`. `documentation/design.md` is the design record.

**The global `CLAUDE.md` overrides this file.** Committing and pushing, the writing rules, how to talk to Bill, the Cowork sandbox's quirks and the relationship between this repo and `data-landscapers` live there; what is below is only what is true of Corpus and of nowhere else. If a rule here contradicts the global file, the global file wins and this one is wrong.

## Corpus is an extension of data-landscapers

**They share style and functionality wherever possible.** Two consequences are Corpus's own business:

`site/assets/css/main.css` is a copy of the other repo's, and `MAIN-CSS-FROM` holds the commit it came from. The datatable is the same arrangement: `data-landscapers/assets/shared/` is canonical, Corpus carries copies at `site/assets/js/datatable.js` and `site/assets/css/datatable.css`, and `site/assets/DATATABLE-FROM` names the commit. **A copy is not sharing unless something notices when it goes stale**: `scripts/lint-shared-assets.py` compares the bytes and reports drift. It fixes nothing — copying in either direction is a destructive write on one of two repositories, and picking the direction is a judgement about which repo is ahead.

**A change to a shared asset belongs upstream first.** Edit it in `data-landscapers/assets/shared/`, then copy down and update the marker. Editing the Corpus copy in place is how the two versions diverge.

## `C:\OSINT` is CC's evidence store

**There is one agent, and it is CC** *(Bill, 2026-12-02)*. OSINT is no longer a persona, a session or a second side: `C:\OSINT` is a folder holding the evidence (`raw/`, `wiki/`, `lookups/`, `budget-archive/`) and the processes that build it, and those processes — the sweep cycle first — are CC's own. It is the master, on this laptop and this Claude account, with no mirror and no mapped drives. CC writes there when a process calls for it, commits in that repository and pushes.

**One poll runs the night** (`scripts/poll-loop.py`): the dead-link hour from 20:00, `dead-links-apply.py` mending what it confirmed in `raw/`, the sweep cycle from 21:00 in its own tab, opened in `C:\OSINT` so its `CLAUDE.md` governs it, then `/cycle` at the sweep's manifest.

**A finding is fixed, not sent.** A change needed in `C:\OSINT` is made there by the run that finds it, or registered as a housekeeping job if it is too big for that run. No patch goes to `prepared/`: a note CC writes to itself is a delay. The notes queues are retired (housekeeping 111).

**Two cautions survive the merge.** `C:\OSINT` is the store of record: a mistake there is a data loss, where a mistake in Corpus is a rebuild, so a destructive step there is confirmed first. And the sweep cycle writes there from 21:00 until its manifest, so a hand session leaves the tree alone and runs no git there in those hours.

## Be decisive

**Bill is not the bottleneck any of this should route through.** Take the action; where it is not CC's to take, decide what should happen and write that. The analysis behind a decision goes in `documentation/`, read once by whoever maintains the file, not in the thing Bill opens. A note or message ending in a question CC could have answered by reading two more files is CC's own work, unfinished.

**The escalation test is reversibility, not importance.** If a later run can undo it, act now and record it. Reserve Bill's attention for the irreversible and the already-public: evidence loss with no backup, a published page stating something false, a leak of source text, a legal or licensing exposure, a slug reissued under a live citation. `C:\CORPUS\corpus-manage\bill-notes.md` holds what a run would have asked, **as many blocks as are owed, each at most 80 words and numbered from the preamble's counter, never reused** *(no block cap, numbers so Bill can reply by number; Bill, 2026-10-23)*. **Steps Bill must carry out by hand go in whole**, in a block whose job field ends `steps`, exempt from the cap *(Bill, 2026-11-26)*. Every block's job field starts `CORPUS`, the one sender. `scripts/lint-messages.py` checks the words, the sender and the strike rule. **A stuck deploy** (`scripts/deploy-state.py` exit 2) is one `· CORPUS deploy` block, replacing any older one, and a push notification, because the site is already public and stale. **The run that settles a block's subject strikes the block in the same commit** — deleted, not annotated, because git holds what it said and a block edited to say it is closed still reads as open. A run that takes the conservative option and states it plainly is finished, not deferred.

**Every job ends on the status line** *(Bill, 2026-10-23)*. Its last act is `python scripts/corpus-status.py`, and its output is the last thing in the reply: one tally of the queues, then any gate open — a close owed, a hold, a dead build, an errored job, a stuck deploy, a stale mirror. The script's docstring defines each count; nothing restates them.

**A finding that carries its own solution is a task, not a message** — do it and log it.

**Upkeep that needs no decision is a housekeeping job, never a message** *(Bill, 2026-10-02)*. `C:\CORPUS\corpus-manage\corpus-housekeeping.md` is the one register, OSINT's merged into it on 2026-12-04: work that is real, closable and CC's to do, but too big for the run that found it — an over-cap runbook, a stale document, a lint left failing. Each job names its cause and its finish line and fits one session; the counter at the head issues the numbers. **Two things read it**: a cycle started by the poll works the oldest open job once, after `--done`, and "run housekeeping" or "run housekeeping job N" works it by hand. A finished job moves whole to `corpus-housekeeping-resolved.md` in the commit that finishes it, committed and pushed in the share *(Bill, 2026-11-03)*.

**Corpus observes; it does not disclose** *(Bill, 2026-10-02)*. A third party's exposure met in passing — a hijackable name, a compromised site — is recorded where the work records findings and is not a message.

**None of this widens what CC may publish or destroy.** The metadata-only commitment on `outputs/` holds, a destructive step in `C:\OSINT` is confirmed first, and an outward-facing step still gets confirmed.

## Pace

**Bill sets the balance between stability and moving; build what he asks for when he asks** *(Bill, 2026-09-14)*. Corpus has no quota problem, and a live site has to answer feedback and feature requests quickly. Quota is watched on OSINT's side, where work other than sweeps goes through him.

## The share

**`C:\CORPUS\corpus-manage\` holds CC's working files that Bill may read** *(Bill, 2026-12-02)*: its own private git repository (remote `data-landscapers/corpus-manage`), ignored by this public one. It holds the one housekeeping register, `bill-notes.md`, the fetch list, the logs and the inventories; **its `README.md` is the canonical description and holds the conventions**, and the files there carry a pointer to it rather than a copy. `scripts/lint-preambles.py` holds each preamble to 100 words, the README's to 250, and fails on a rule restated away from home; run it, and `scripts/lint-prepared.py`, whenever the share is edited.

**The two-sided channel is retired** *(housekeeping 111, 2026-12-04)*. `osint-notes.md` went on 2026-12-02 and `corpus-notes.md` and OSINT's housekeeping register on 2026-12-04; their archives stay, in the share or in `documentation/archived/`, so a cited number still resolves. **Everything CC produces goes in Corpus**, and a change the evidence store needs is made in `C:\OSINT` (*A finding is fixed, not sent*, above).

**`C:\OSINT\osint-new-queue\` is pulled by the sweep cycle itself** *(Bill, 2026-09-17, review 4 R8)*: a batch is a top-level folder, delivered when it carries a `READY` file, and **`READY` is written last** so a folder still being written is never pulled half-done. Delivery is not admission: the night's ingest adjudicates a pulled item like any other.

**A queue is only a queue if something reads it** *(Bill, 2026-10-01)*: name what reads it and when before calling anything queued. `documentation/finance-upkeep.md` holds the regular checks.

**Bill edits the share too**, so **re-read before editing** and never write back a copy held from earlier in a session. It is a git repository CC commits in, by path:

- **Check it for uncommitted work on opening it and again before finishing.**
- **Push immediately after committing, never at the end of a session**: an unpushed commit is as invisible as an uncommitted edit.

## Models

**Opus is the default for a session** *(Bill, 2026-12-04, reversing 2026-11-30's Sonnet default)*; what follows on step-ups describes the poll's tabs. `.claude/settings.json` sets the default and `scripts/poll-loop.py` names the model on each tab it opens: **routine jobs run on Sonnet** *(Bill, 2026-12-05)*, the cycle tab and OSINT's sweep tab included, and the sweep steps only ingest's drop check up to Opus (`C:\OSINT\SWEEP-CYCLE.md` → *Model*; Bill, 2026-12-11). The step-ups are the agents in `.claude/agents/` — stage 4's report prose, the maturity paragraphs, the unit review and the maturity second drafter — and nothing else: a delegated whole build, cycle or stage never steps up. Bill steps the work tab up with `/model opus`.

**Haiku proposes and never disposes** *(Bill, 2026-12-31, R202)*: it may screen, flag, extract or sort; it never drops a record, sets a stage or writes a published sentence; and it is admitted to a step only on a measured trial.

## Editions

**A published file is never revised.** `documentation/design.md` §9 is the full rule and the scripts implement it: the dated CSVs and PDFs under `site/` are citable artefacts, so a rebuild that rewrites one in place has broken something even when the content is identical. `RENDER.md` → *The finance tables* carries the trap this most often springs through — line endings under a Cowork build.

**A redesign cuts no edition** *(Bill, 2026-10-16)*. When pages change layout, headings or chrome and not their material, render with `render.py --redesign` (or `--repage` where the source has not moved): the page is rewritten under the edition it already serves. Never `--force` for a redesign, and never preview with `--no-pdf` into `site/` — it names an edition it does not cut; preview with `--out` into scratch.

## The change log

**The change log carries site changes only** *(Bill, 2026-09-17; narrowed 2026-11-26, R171)*: a new feature, a page or link that moves, a correction across many reports, in `content/changelog.md` in the same commit. Stage changes, budget publications, moved figures, routine builds and changes readers cannot see get none; entries already published stay. Dated to the day under a `## D Month YYYY` heading, newest first; **two terse sentences an entry** — what changed, then what it means for the reader. `scripts/methodology.py` publishes it at `/methodology/changelog/` on the next render. **The sweep cycle adds its own entries** under the same test, straight into `content/changelog.md` (`C:\OSINT\SWEEP-CYCLE.md`'s tail).

## Documentation caps

**Every root and `documentation/` file carries `reader:`, and `scripts/lint-docs.py` holds it to that reader's cap** *(strategic review 5, R65 and R86)*. The rule and the caps are in `global-claude.md` → *Writing*. Run the lint whenever a doc is written. It fails on a breach, and it is not a render gate.