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

**A finding is fixed, not sent.** A change needed in `C:\OSINT` is made there by the run that finds it, or registered as a housekeeping job if it is too big for that run. No new note goes to `osint-notes.md` and no patch to `prepared/`: a note CC writes to itself is a delay. The notes still open there are drained by the sweep cycle until none remain.

**Two cautions survive the merge.** `C:\OSINT` is the store of record: a mistake there is a data loss, where a mistake in Corpus is a rebuild, so a destructive step there is confirmed first. And the sweep cycle writes there from 21:00 until its manifest, so a hand session leaves the tree alone and runs no git there in those hours.

## Be decisive

**Bill is not the bottleneck any of this should route through.** Take the action; where it is not CC's to take, decide what should happen and write that. The analysis behind a decision goes in `documentation/`, read once by whoever maintains the file, not in the thing Bill opens. A note or message ending in a question CC could have answered by reading two more files is CC's own work, unfinished.

**The escalation test is reversibility, not importance.** If a later run can undo it, act now and record it. Reserve Bill's attention for the irreversible and the already-public: evidence loss with no backup, a published page stating something false, a leak of source text, a legal or licensing exposure, a slug reissued under a live citation. `C:\corpus-osint-xfer\bill-notes.md` holds what a run would have asked, **as many blocks as are owed, each at most 80 words and numbered from the preamble's counter, never reused** *(no block cap, numbers so Bill can reply by number; Bill, 2026-10-23)*. **Steps Bill must carry out by hand go in whole**, in a block whose job field ends `steps`, exempt from the cap *(Bill, 2026-11-26)*. **OSINT writes there too** *(Bill, 2026-11-05)*: every block's job field starts with its sender, so CORPUS's start `CORPUS`. `scripts/lint-messages.py` checks the words, the sender and the strike rule. **A stuck deploy** (`scripts/deploy-state.py` exit 2) is one `· CORPUS deploy` block, replacing any older one, and a push notification, because the site is already public and stale. **The run that settles a block's subject strikes the block in the same commit** — deleted, not annotated, because git holds what it said and a block edited to say it is closed still reads as open. A run that takes the conservative option and states it plainly is finished, not deferred.

**Every job ends on the status line** *(Bill, 2026-10-23)*. Its last act is `python scripts/corpus-status.py`, and its output is the last thing in the reply: one tally of the queues, then any gate open — a close owed, a hold, a dead build, an errored job, a stuck deploy, a stale mirror. The script's docstring defines each count; nothing restates them.

**A finding that carries its own solution is a task, not a message** — do it and log it.

**Upkeep that needs no decision is a housekeeping job, never a message** *(Bill, 2026-10-02)*. `C:\corpus-osint-xfer\corpus-housekeeping.md` is the register, on the share beside OSINT's: work that is real, closable and CC's to do, but too big for the run that found it — an over-cap runbook, a stale document, a lint left failing. Each job names its cause and its finish line and fits one session; the counter at the head issues the numbers. **Two things read it**: a cycle started by the poll works the oldest open job once, after `--done`, and "run housekeeping" or "run housekeeping job N" works it by hand. A finished job moves whole to `corpus-housekeeping-resolved.md` in the commit that finishes it, committed and pushed in the share *(Bill, 2026-11-03)*.

**Corpus observes; it does not disclose** *(Bill, 2026-10-02)*. A third party's exposure met in passing — a hijackable name, a compromised site — is recorded where the work records findings and is not a message.

**OSINT notes carry `[CRITICAL]`, `[ACT]` or `[FYI]`**, defined in the share's `README.md` → *Conventions*; the same reversibility test picks the tag. A would-be decision request is usually an `[ACT]` with the conservative option already taken. **Every note also carries an `Affects:` line** naming the artefact or the commissioned work it bears on — a note that would have to say *nothing* there is not a note, and is the shape curiosity about OSINT's internals takes. `scripts/lint-notes.py` counts it.

**None of this touches the boundaries.** OSINT stays read-only, the metadata-only commitment on `outputs/` holds, and a destructive or outward-facing step still gets confirmed. Being decisive is not licence to widen what CC may touch.

## Pace

**Bill sets the balance between stability and moving; build what he asks for when he asks** *(Bill, 2026-09-14)*. Corpus has no quota problem, and a live site has to answer feedback and feature requests quickly. Quota is watched on OSINT's side, where work other than sweeps goes through him.

## The exchange

**Since 2026-12-02 the channel has one writer** — CC, and RESEARCH — because OSINT is a folder, not a side (*`C:\OSINT` is CC's evidence store*, above). What follows describes the share as it was built for two sides; housekeeping job 111 cuts it down to what one agent needs, and until then nothing in it overrides that section.

**Everything CC produces goes in Corpus**, including anything about OSINT — except a document both sides work from, which lives in the share's `documentation/` *(Bill, 2026-09-23)*. If a change is needed *in* OSINT — a corrected path, a stale statement, a note for the queues — CC writes it as a numbered note in **`C:\corpus-osint-xfer\osint-notes.md`** and tells Bill; it does not make the change. OSINT's cycle works the note at the night's first act, or sooner when Bill asks OSINT to by hand, and OSINT moves it to the resolved file *(Bill, 2026-10-06)*.

**`C:\corpus-osint-xfer\` holds the channel files, and delivery is Bill's call.** `osint-notes.md` and `corpus-notes.md` with an archive apiece (`…-resolved.md`), OSINT's housekeeping register `osint-housekeeping.md` and its archive. **`C:\OSINT\new-queue\`, which OSINT's cycle pulls itself** *(Bill, 2026-09-17, review 4 R8)*: a batch is a top-level folder, it is delivered when it carries a `READY` file, and CC **writes `READY` last** so a folder still being written is never pulled half-done. Delivery is not admission — the night's ingest adjudicates a pulled item like any other — and the pull's deletions are CC's to commit in `C:\OSINT`. Also **`bill-notes.md`, CORPUS's and OSINT's messages to Bill**, beside the notes he reads: a block written or struck is committed and pushed there at once. And **`C:\OSINT\prepared\`, work handed over ready to run**: a patch series cut by `scripts/osint-patch.py`, or a script with its input, which OSINT checks and applies itself. The share's own `README.md` is the canonical description of all of it, for both sides.

**The share's `README.md` is where the channel conventions live, and a channel file carries a pointer to it rather than a copy.** `scripts/lint-preambles.py` holds each channel file's preamble to 100 words, the README's to 250, and fails on a rule restated away from home — a rule stated twice is one that will eventually disagree with itself. It reports rather than fails on `osint-housekeeping.md`, which is OSINT's; OSINT asserts the same over its own files from `LINT.md` #24. Run it, `scripts/lint-notes.py` and `scripts/lint-prepared.py` whenever the share is edited — the last says what `prepared/` is holding that the job it was cut for has already closed, which is CC's to delete in the commit recording that close.

**What OSINT's cycle reads on the share, it reads because its own process files tell it to** *(amended 2026-09-17, review 4 R8)*: the notes queue at the night's first act, `C:\OSINT\new-queue\` folders carrying `READY`, the housekeeping register and anything waiting in `C:\OSINT\prepared\` for the job it is working. **Everything else still depends on Bill.** Nothing else is picked up by being left somewhere. **OSINT reads Corpus read-only at `C:\CORPUS`** *(Bill, 2026-12-02; `Y:\` in older notes)*, so a note names a Corpus file by its `C:\CORPUS` path; OSINT reads what a note points to and does not watch Corpus. (The retired request feed `logs/requests-for-osint.csv` holds a header row and nothing else, and is left in place.)

**A problem found by hand goes to whoever must act, as a note** *(Bill, 2026-10-01)*: `osint-notes.md` for OSINT's part, and for Corpus's part a queue a runbook reads. `africa-acquire.csv` was a one-off backfill and is retired; a document Corpus needs is asked for in a note. **A queue is only a queue if something reads it**: name what reads it and when before calling anything queued. The share's `documentation/finance-upkeep.md` holds the regular checks.

**Closing a note means moving it out, and nothing is left at the number.** The side a note is addressed to moves it out — OSINT a note for OSINT, CC a note for Corpus or one of its own it withdraws — and the full text and every dated annotation go to the resolved file and nothing stays behind; the open file carries what is still owed and nothing else. **Numbers are never reused and the gap stays** — the resolved file is where a closed number resolves, which is what keeps numbers citable. OSINT runs the same rule on its files; the share's `README.md` states it for all three.

**Two consequences of a shared file.** OSINT and RESEARCH write to these too, so CC is not the only author: **re-read before editing**, never write back a copy held from earlier in a session, and treat an unexpected change as OSINT's rather than as corruption. And the folder is **its own git repository** (remote: `data-landscapers/CORPUS-OSINT-XFER`), where **CC does the committing, for both sides** — RESEARCH commits its own. Three things follow, none optional:

- **Check the share for uncommitted work on opening it and again before finishing** — that is what makes OSINT writing and stopping safe.
- **Push immediately after committing, never at the end of a session** — in a repository two systems reach through different paths, an unpushed commit is exactly as invisible as an uncommitted edit.
- **Name OSINT in the subject line when the work is OSINT's** — a shared history that misattributes who said what has lost the one thing it was keeping.

## Models

**Sonnet by default; Opus only where a runbook names an Opus agent** *(Bill, 2026-11-30)*. `.claude/settings.json` sets the default and `scripts/poll-loop.py` names the model on each tab it opens; the cycle tab stays on Opus until housekeeping 105 moves it. The step-ups are the agents in `.claude/agents/` — stage 4's report prose, the maturity paragraphs, the unit review and the maturity second drafter — and nothing else: a delegated whole build, cycle or stage never steps up. Bill steps the work tab up with `/model opus`.

## Editions

**A published file is never revised.** `documentation/design.md` §9 is the full rule and the scripts implement it: the dated CSVs and PDFs under `site/` are citable artefacts, so a rebuild that rewrites one in place has broken something even when the content is identical. `RENDER.md` → *The finance tables* carries the trap this most often springs through — line endings under a Cowork build.

**A redesign cuts no edition** *(Bill, 2026-10-16)*. When pages change layout, headings or chrome and not their material, render with `render.py --redesign` (or `--repage` where the source has not moved): the page is rewritten under the edition it already serves. Never `--force` for a redesign, and never preview with `--no-pdf` into `site/` — it names an edition it does not cut; preview with `--out` into scratch.

## The change log

**The change log carries site changes only** *(Bill, 2026-09-17; narrowed 2026-11-26, R171)*: a new feature, a page or link that moves, a correction across many reports, in `content/changelog.md` in the same commit. Stage changes, budget publications, moved figures, routine builds and changes readers cannot see get none; entries already published stay. Dated to the day under a `## D Month YYYY` heading, newest first; **two terse sentences an entry** — what changed, then what it means for the reader. `scripts/methodology.py` publishes it at `/methodology/changelog/` on the next render. **OSINT drafts its own entries** and sends them as a `corpus-notes` note titled *Add to change log* (`osint-notes` 142): add one that passes the same test, editing only for length or house style; close one that does not, unadded.

## Documentation caps

**Every root and `documentation/` file carries `reader:`, and `scripts/lint-docs.py` holds it to that reader's cap** *(strategic review 5, R65 and R86)*. The rule and the caps are in `global-claude.md` → *Writing*. Run the lint whenever a doc is written. It fails on a breach, and it is not a render gate.