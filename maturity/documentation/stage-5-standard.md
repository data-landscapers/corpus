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

**Payments, identity and data transfers take their questions from** `documentation/digital-trade-protocol.md`.

**Search first, then restage.** In R209's trial 51 of 61 falls were for a question nobody had asked.

1. On the study's rebuild night, reword rung 5 in the study file, and put its question and its denominator to every searcher: how many banks, ministries, facilities or services there are.
2. Three nights later at the earliest, once ingest has read what came back, restage every cell at 4 or 5, `--kind ladder`. Until then the cells stand as published.
3. A cell that falls says in its note which test it failed.

## Age

**A stage 5 whose figure has left the window falls at the next rebuild** *(R238)*. Below stage 5, age alone moves nothing.
