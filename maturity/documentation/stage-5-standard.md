---
type: doc
reader: cc
title: The stage 5 standard
last_reviewed: 2026-12-31
---

# The stage 5 standard

*(Strategic review 9, R198, R199 and R238, agreed by Bill on 31 December 2026. It replaces the rule that the top stage is any published fact.)*

**Stage 5 is the norm's end state, shown.** Its question is written from the indicator's norm in `lookups/maturity-norms.csv` and asks for a published fact that passes three tests.

1. **Scale.** The norm's own figure. Where the norm gives none, a majority of the people or bodies concerned; for a reporting or completeness rate, 90 %. Never a bare count.
2. **Use.** Working and used. Not launched, able to or planned.
3. **Source.** Official, or independent of the operator. An operator's own press release is neither.

- **One condition from the norm at most**, beside the scale. A second one moves cells on what was never searched.
- **Stage 5 may stand empty.**
- **Laws are the one exception to "never a bare count"** *(R199)*: a law indicator reaches 5 when the law has been applied repeatedly, four cases or an official count. A law used against speech or critics is never evidence *(Bill, 2026-12-03)*.
- **Measures keep their bands**: the indicators marked `measure` in `lookups/maturity-top-rungs.csv`.
- **Rung 4 is not rewritten**, except in a study whose `study.json` sets `later_yes`, which is read again.

## Adopting it in a study

**`lookups/maturity-stage-5.csv` holds every study's new question** and what it is counted against, written on 31 December 2026; 19 of the 104 rungs already met the standard. `adopted` dates the study's change.

**Search first, then restage.** In R209's trial 51 of 61 falls were for a question nobody had asked. `scripts/stage-5-search.py` asks them by country, for every cell at 4 or 5, and holds the answers in `prep/stage-5/`.

1. Once ingest has read what the search delivered, put the criterion in `study.json` and the study file, and restage every cell at 4 or 5, `--kind ladder`, from the study's rows and `answers.csv`. Until then the cells stand as published.
2. A cell that falls says in its note which test it failed.

## The gate

*(R211.)* **A stage 5 needs two sources from two addresses, one official or independent of the operator, and the second drafter's 5.** `lint-study.py` fails a cell without them once its study has adopted the standard, so every stage 5 goes into `agreement.csv`, beside the draw. An operator's press release on an official site passes the script: the stager refuses it. `top-rungs.py --gate` lists the cells that would fail: 231 of 489 on 31 December 2026.

## Age

**A stage 5 whose figure has left the window falls at the next rebuild** *(R238)*. Below stage 5, age alone moves nothing.

## Where the restaging stands

*(31 December 2026.)* The questions are searched and every "yes" was judged a second time, by Opus. `prep/stage-5/decisions.csv` holds the 1,133 verdicts: 319 cells fall from 5 to 4, 94 stay, 44 would rise. `prep/stage-5/gate/second.csv` holds the 46 cells of the eight studies whose question stood: CPV `civilregister`, NGA `digitalskills`, ZAF `domesticfinancing`, CIV `metsatellite`, SLE `taxadmin` and ETH `businesspayments` fall to 4.

- **Restage from those two files; do not judge again.** A source ingest refused takes its cell to 4.
- **The 138 at 5 still need the blind second drafter**, on `evidence.csv` once the new rows are in.
- **Seven studies with nothing at 4 or 5 took the new question on 31 December**; their ladder scripts still code the old rule for 5 until the next rebuild.
- **All studies restage together, on 1 January 2027 after the night's ingest**; a cell whose source is still unread waits. The site changes once, with R214's change-log entry and methodology paragraph.
