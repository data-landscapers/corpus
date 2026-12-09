---
type: runbook
reader: cc
title: Job 1 — build outputs/ from OSINT — instruction for Claude Code
last_reviewed: 2026-09-20
---

# Job 1 — build the outputs — runbook for Claude Code

*(Job 1 turns OSINT's evidence into Corpus-owned `outputs/`. Job 2 (`RENDER.md`) renders it into the site; `CYCLE.md` orders the two and changes nothing in either. **`documentation/build.md` is why each stage is where it is and what each check catches**; this file is what to run. Stages 4, 4b and 7 are runbooks of their own: `REPORT-UPDATE.md`, `DATASET-UPDATE.md` and `BULLETIN.md`. OSINT is read-only throughout; reading is unrestricted. The workroot junctions are `raw/`, `wiki/` and `lookups/`, only what a stage reads. The boundary is the write, and it is absolute.)*

## Running unattended — a run never stops to ask

**BUILD puts no question mid-stream.** It runs back to back with RENDER with nobody watching, and ends exactly two ways: it **finishes**, or it **fails** — an error it cannot get past, never a decision it would rather Bill made.

**Where this runbook says a human rules, BUILD rules**, and every such point is named below with the path to take. **Where BUILD wants Bill's attention, it finishes the job and leaves a message** in `C:\CORPUS\corpus-manage\bill-notes.md`: what would have been asked, what the run did instead, what his options are. A run that needed nothing writes nothing there.

**No check stops a finished run but the prose gate** (*Ending the run*, R133). Every other check is a work list. A failing check is BUILD's work to do, and where it cannot be done the true statement is ***Not held*** with a `gaps.csv` line — a completed outcome, not a blocked one.

**An interrupted run is resumable**: stage 4 reads a set difference over slugs, so the next run picks up where a dead one stopped. Stage 0's sentinel catches the interruption nobody noticed.

## The two kinds of work in Job 1

The **compiles** (vocab, catalogue, finance, budgets) are pure functions of OSINT's `raw/` and `lookups/` — and, for budgets since 2026-09-20, of Corpus's own `budgets/budgets-{ISO3}.csv` as well *(R54; `BUDGET-EXTRACT.md` writes those, and a country-year in one replaces OSINT's rows for the year)*: `scripts/rebuild.py`, and they just run. The **report update** is a model stage: `report-scan.py` says *which* sources are new; a model reads them and decides what moves.

**BUILD authors this content; it does not transcribe it.** It holds editorial control over everything in `outputs/`, and where a document can be made better it makes it better. The scan is a convenience, not a work order. Questions about what is published and what it costs are Bill's.

## Prerequisites

- The OSINT mirror readable at `C:\OSINT` (`CORPUS_OSINT_MIRROR` overrides; `rebuild.py` also honours `OSINT_PATH`).
- Run from the repo root. Commit after each coherent stage.
- **The index is Corpus's own**, built into the gitignored `scripts/.workroot/index/` and rebuilt whenever `raw/` or `wiki/` moves (~5 seconds). **Stages 4 and 5 run from `scripts/.workroot/`**; `vault_lib.ForeignIndex` or `EmptyIndex` means the run started from the wrong root.

## Stage 0 — declare the run

```bash
python -c "import datetime,io; io.open('corpus-logs/.build-in-progress','w',encoding='utf-8').write('started {:%Y-%m-%d %H:%M}\n'.format(datetime.datetime.now()))"
python scripts/log-line.py --start build
python scripts/lint-osint-freshness.py    # 0 fresh · 1 stale or regressed · 2 nothing readable
python scripts/lint-prepared.py           # 0 no spent handover is still in prepared/
python scripts/lint-prose.py --open       # the prose gate's base
```

- **The freshness lint reports and never stops the run.** A `STALE` or `UNREADABLE` line goes in the run's message to Bill and the build continues.
- **The prepared lint says what `C:\OSINT\prepared\` is holding that is already spent**: a maturity delivery the sweep has pulled, or a job's input once the job is resolved. Delete what it names and commit and push in `C:\OSINT`.
- **A resumed run re-stamps the clock**, so its duration is that sitting: say in the log line that it resumed, and use `--since` where the whole-job figure is the one worth having.
- **Mark each stage as it ends** *(Bill, 2026-12-08)*: `python scripts/stage-spend.py --mark build {stage}` — `compiles`, `scope`, `reports`, `datasets`, `maturity`, `whos-who`, `monthlies`, `rerender`, `topics`, `bulletin`; none for a skipped stage. The log line gets a sub-line a stage. **A mark charges everything since the last mark to its stage**, so mark a background stage when it is collected, before the next starts: on 2026-12-08 4c's fan-out and the monthlies were marked `rerender`, which cost 2.3% when `rebuild.py` took a minute.
- **The sentinel exists for exactly as long as a run is unaccounted for.** `RENDER.md` Step 0 refuses to render while it is present. Never hand-remove it.

## Stages 1–3 — the compiles (scripted)

```bash
python scripts/rebuild.py --all        # vocab snapshot + catalogue + finance/budgets + the scan work order
```

Writes `outputs/catalogue/`, `outputs/non-state-finance/`, `outputs/budgets/`, refreshes `outputs/vocab/`, and prints the stage-4 work order. Commit `outputs/` and `outputs/vocab/`.

**Stage 2 is a precondition of stages 4 and 5.** `report-render.py` refuses a catalogue older than `raw/` (`vault_lib.StaleCatalogue`); `--all` satisfies it in the right order. It is also **the pin**: a record arriving after the catalogue was built is not listed and cannot be cited, so a build can run while OSINT works beside it. The run says how many arrived that it left out.

### Stage 2a — the scope lint

**The remit is Africa, and non-African material is admissible in exactly two cases**: a **sovereignty** issue filing under a closed `geopol.*` slug, and material treating the **global south generally** (`XGL`). A single non-African country's domestic story is out however good it is.

**Applying the rule is the sweep's job** (its LINT #32). `lint-scope.py` sorts every catalogue record three ways — **in**, **XGL unverified**, **unaccounted** — and the unaccounted bucket is a **review list, not a delete list**.

```bash
python scripts/lint-scope.py --since {last build's date}   # what the last sweep sent
python scripts/lint-scope.py                               # the whole backlog
```

`--since` reads `ingested`, not `published`. **It reports and never gates**: carry the counts in the run's log line, and where the arrivals are new, register a housekeeping job naming them: deleting from `raw/` is a destructive step in the store of record. **Clearing a deletion means checking every layer Corpus writes *and* every layer it reads** — the ledgers, the status baselines, and OSINT's `wiki/` — and saying which were searched rather than reporting a bare *nothing found*.

## Stage 4 — report update (the ledgers' move; model authoring)

**`REPORT-UPDATE.md` is the procedure: run it for each initialised unit in the work order** (from `--all`, or `rebuild.py --scan`). It holds the six steps, *Maintaining the status baseline* and *Narrative integrity*; `documentation/report-layer.md` is the spec. Commit the moved ledgers, `considered.txt`, `sections-read.txt`, `gaps.csv` and re-rendered docs.

## Stages 4b–4d — datasets, maturity studies, Who's Who (model authoring)

- **`DATASET-UPDATE.md`**: stage 4's set difference over the Data Centres dataset; a night's arrivals are one packet. Then its Cyber incidents section.
- **`MATURITY-UPDATE.md`**: the same over each finished study's reading lists; a fact bearing on a stage has its cell reassessed and logged.
- **`WHOS-WHO-UPDATE.md`**: stage 2e's batches, one Sonnet reader each, admitted to the cache and rebuilt.

## Stage 5 — re-render (mechanical, always run)

**First**: `BULLETIN.md` → *The monthlies' summaries*.

```bash
python scripts/rebuild.py --reports all      # rebuild every report's tables from its ledger, carry narrative across
```

**Run it every time.** It is idempotent and cheap: an agreeing unit prints `unchanged` and is not touched, and it issues no rendered status report for an initialised unit.

## Stage 6 — topic reports (derived from the place documents)

```bash
python scripts/topic-render.py            # every slug, two documents each -> outputs/topics/
python scripts/topic-render.py --check    # check G over what it wrote
```

**Precondition: stages 4 and 5 first, in the same run** — the ordering *is* the integrity mechanism. **Nothing is authored here**: it is a script, idempotent, and it never edits a place document. **Check G and nothing else.** Design note: `documentation/topic-reports.md`. Commit the topic tree.

## Stage 7 — the bulletin (window select; model authoring)

**`BULLETIN.md` is the procedure**: one document over the newest day or two of publication, `outputs/bulletins/corpus-bulletin.md`. Its only precondition is stage 2. Commit `outputs/bulletins/`.

## Deferred stages — not yet in this build

**Report initialisation from the wiki**, for a place with no ledger. It is not run now; `documentation/build.md` says why.

## Source bodies — the rule outlives its gate

`outputs/` carries metadata and compiled prose only, never a verbatim source body (`design.md` §8). The gate is retired, so the rule is the drafter's, at the moment of writing.

## Ending the run — message, log, commit, stand down

**1. Say what the run is leaving behind, across every unit — not only the ones it touched:**

```bash
python scripts/report-register-check.py     # no --unit: the default is all 60
python scripts/lint-prose.py --log          # corpus-logs/prose.csv
```

**This is the step that stops a finding living in a console** — every other check runs per unit, on the units the pass worked. Its counts go in the log line at step 3, anything the run did not clear gets a block at step 2, and it is **not a gate**. **`lint-prose.py --gate` is**: a block this run wrote or revised that breaks the prose sheet is rewritten before step 4.

**2. Message Bill, if anything is owed him** — one block under the marker in `C:\CORPUS\corpus-manage\bill-notes.md`, at most 80 words. Nothing owed, nothing written. After writing one:

```bash
python scripts/lint-messages.py     # 80 words a block, struck blocks deleted
python scripts/lint-preambles.py    # the preamble is still a pointer
```

**3. Log one terse line:**

```bash
python scripts/log-line.py build "catalogue N, finance N places, scan N units, K ledgers updated — ok"
```

The duration writes itself from the stage-0 stamp, then clears it. Where the stamp was never taken, state the truth with `--since` or `--took`, never a hand-written figure.

**4. Commit everything:**

```bash
git add -A && git diff --cached --quiet || git commit -m "Build run: outputs, log and messages"
```

**5. Stand down** — remove the sentinel, and only now, after the commit has landed:

```bash
rm -f corpus-logs/.build-in-progress
```

**On failure, the word is `errored`.** Log the stage and error in place of the completion line — `… errored at stage 3: <message>` — commit whatever is committable, remove the sentinel, and stop. `RENDER.md` Step 0 matches the word `errored`, so a failure line must be phrased around it. A failure writes a message only where it left something Bill has to undo.

## Boundary

Nothing in Job 1 writes to OSINT. Corpus's processes are being moved to fix the evidence store directly (housekeeping 112).
