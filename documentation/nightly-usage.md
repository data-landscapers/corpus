---
reader: cc
type: reference
title: Where a night's usage goes
opened: 2026-12-11
---

# Where a night's usage goes

**The target is 11 points of the week a night, both sides together** *(Bill, 2026-12-05)*. The week of 7 to 10 December averaged 15.7. `python scripts/night-spend.py` prices both projects' transcripts at list rates. It reads $20–22 a point against `corpus-manage/usage.csv` on every night from 5 to 10 December, so its split can be trusted to about a point.

## The four nights, in points

| Kind of work | 7 Dec | 8 Dec | 9 Dec | 10 Dec | Mean |
|---|---|---|---|---|---|
| OSINT ingest slices (Opus) | 6.2 | 7.3 | 3.8 | 7.1 | 6.1 |
| Corpus stage 4 report writers (Opus) | 3.1 | 5.0 | 2.7 | 3.9 | 3.7 |
| Corpus maturity rebuild, one study | 2.0 | 1.7 | 1.6 | 1.5 | 1.7 |
| Corpus maturity 4c and paragraphs | 0.4 | 0.9 | 0.5 | 2.1 | 1.0 |
| OSINT sweeps | 0.2 | 2.5 | 0.1 | 0.2 | 0.8 |
| Everything else | 2.1 | 2.8 | 1.7 | 1.6 | 2.1 |
| **Night** | 14.0 | 20.2 | 10.4 | 18.2 | 15.7 |

**Ingest volume drives the night.** The sweep alternates Day 1 and Day 2. Day 2 nights ingested 784 and 550 items and cost 19–20 points, while Day 1 nights ingested 225–345 and cost 10–14. Stage 4 follows ingest, because a unit is rewritten when its sources move: on 10 December all 58 units were rewritten at about $1.40 each on Opus.

**The log lines could not show this.** Each reading was one whole percent, written at the end of a run, and nested runs (BUDGET-EXTRACT inside BUILD) overlapped. So the BUDGET-EXTRACT line read as 7 points when it cost under 0.1. Since 2026-12-11 every line carries `(start→end%)`. The BUILD sub-lines were also misfiled that night: `scope` took stage 4's 1h18m because its mark came late, and BUILD.md now says to mark in order.

**By the week, with Exa** *(R216, 2026-12-31)*: `python scripts/weekly-spend.py` prints points, Exa calls and records admitted by process, and the cycle's close adds each finished week to `corpus-manage/weekly-spend.csv`. From 7 to 27 December Exa cost about $70 a week at list: country-deep $18, the maturity rebuild $17, regional $15, financiers $11. An admitted record cost 5 cents by country-deep, 13 by regional and 22 by financiers, so fifteen quiet funders moved to a weekly brief. Until 2026-12-31 `night-spend.py` had no price for the 5.6 models and left their work out without saying so; it now names any model it cannot price.

## The holiday offer: 21 December to 3 January

**`usage.csv` reads about half its true weight on these nights** *(Bill, 2027-01-01)*. Anthropic [counts usage at half](https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion) against the plan from 21 December, 11:00 Pacific, to 3 January, 16:00 Pacific, which is midnight UTC on the 4th, mid-poll.

| Nights | Logged points | List-price dollars | Dollars a point |
|---|---|---|---|
| 12–20 December | 11.0 | $216 | $19.6 |
| 21–31 December | 5.7 | $207 | $36.2 |

**The work barely fell.** At the usual weight the later nights cost about 10.6 points, on target and with nothing to spare. `night-spend.py` and `weekly-spend.csv` price from dollars, so their points need no correction. **Never recalibrate `POINT_USD` on these nights.** The first whole week at the usual weight opens on 7 January.

## The levers

**Tune by model choice and efficiency, never by skipping work; stage 4 stays on Opus** *(Bill, 2026-12-05 and 2026-12-07)*. So the rebuild study and stage 4's model are not levers.

| Lever | Saves a night | Whose call |
|---|---|---|
| Ingest Phase A on Sonnet, with Opus re-judging its drops | ~2 | **Done** *(Bill, 2026-12-11)*: the trial failed on false drops, so they are checked |
| Fewer calls per Opus agent: batched paragraph packets, three small units a report call, few-call briefs | ~1.5–2.5 | **Done**; measured by housekeeping 261 |
| Agents that carry only their own tools *(R221, 2026-12-31)* | ~1, to be measured | **Done**: `reader` for general-purpose, a `tools:` line on the four writers |
| Even the Day 1 / Day 2 sweep lists | 0 on average, ±4 a night | CC: it flattens the peaks only |

The input side of the bill is context, not writing. Input took 74% of ingest's cost, 79% of stage 4's and 72% of the paragraph writers'. Together they bring the 15.7 mean to about 11–12. Calls matter more than reading: a stage 4 writer started on 39k of context and re-read all of it on every one of a median 33 turns.

**Turns have fallen and starting context had not** *(R221, 2026-12-31)*. `python scripts/agent-context.py [from to]` reads both from the transcripts. A stage 4 writer went from 31 turns (8–12 December) to 13 (24–31 December), a paragraph writer from 7 to 6; both still started on 40k. The unused tools were 12–18k of that. Measured on a one-word task, a paragraph writer now starts on 16k against 34k, and `reader` on 21k against 33k. About 1,650 general-purpose agents ran in those eight days. Housekeeping 322 measures the nights that follow.
