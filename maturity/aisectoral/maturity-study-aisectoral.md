---
type: task
reader: cc
title: maturity-study-aisectoral.md — AI at work in a sector's public system, in four questions
last_reviewed: 2026-12-05
status: first pass run 2026-10-16; staged, written and on the soft-launch map; ruling 170 applied 2026-11-27; ladder rewritten 2026-12-05
---

# Maturity study: aisectoral

*(Commissioned by Bill on 2026-10-16 as `tech.ai--use-of-ai-in-sectoral-management-information-systems`, a first pass under `maturity/documentation/first-pass-batch.md`, in one batch with aigovernment, aisectoral, aisystems, aiabuse, techhubs and startups: the chapter Technology.)*

## 1. What is assessed

**AI in a sector's public system**: an AI model or tool working inside a public health, education, agriculture, tax, customs, social protection, justice or climate system, giving a diagnosis, a risk score, a forecast or a decision. What uses AI in a sector's public system counts, whatever it is called.

The study redraws `tech.ai--use-of-ai-in-sectoral-management-information-systems`, which as at 2026-08-31 puts 13 countries at stage 3, 19 at 2, one at 1 and 21 unplaced. It touches no other row.

| Sub-indicator | Indicator text | Id |
|---|---|---|
| AI in sector systems | Use of AI in sectoral management information systems: AI in sector systems | `tech.ai--use-of-ai-in-sectoral-management-information-systems` |

Anything else the evidence names is `other`, noted and never staged: an AI chatbot or document tool for general administration, an AI strategy or law, a company's product with no public body using it, a training course or hackathon.

## 2. The questions

Asked in order. Each is answered with a date and a link.

| # | Question | A yes is |
|---|---|---|
| 1 | Is a sectoral AI tool under way? | A source from the last three years says a public body is piloting, testing or building an AI tool for its sector's work, or has released one whose outputs are still to come |
| 2 | Is one in service? | A source from the last three years says an AI tool is in use in a public body's work for its sector, producing outputs that work uses, such as diagnoses, risk scores, forecasts, gradings, allocations or notices |
| 3 | Is AI in service in several sectors? | Sources from the last three years show AI tools in service, as question 2 reads it, in two or more sectors; each sector may be shown by its own source |
| 4 | Are its results reported? | A source from the last three years reports a measured result of a sectoral AI tool in service, such as cases detected, revenue recovered, time saved or accuracy, and AI tools are in service, as question 2 reads it, in three or more sectors |

## 3. The ladders

**AI in sector systems**

| Stage | Answers |
|---|---|
| 1 Absent | A source from the past three years says no public sector's system uses AI. |
| 2 Under way | Yes to 1: a pilot, test or build, or a tool released with its outputs to come |
| 3 In service | Yes to 2: a public body uses the tool in its sector's work and it gives outputs |
| 4 Several sectors | Yes to 3: AI in service in two or more sectors, counted across sources |
| 5 Mature | AI tools are in routine use in three or more of the African Union's four core sectors (agriculture, education, health, climate), with a figure for the use in each. *(R210)* |

**Each step of the ladder must be met to progress** *(Bill, 2026-11-09, message 114; method §3.3)*. `study.json` holds this as three aspects: `use` (`inservice`, `underway`, `none`) for stage 1 and questions 1 and 2, `sectors` (`several`) for 3 and `results` (`reported`) for 4.

**Sectors are counted across sources** *(Bill, message 170)*: one source need not name two sectors; the in-service rows in the window are pooled, and **stage 5 also needs AI in service in three or more sectors**. `scripts/study-ladder-aisectoral.py` → `SECTOR` names each in-service row's sector. Tax and customs are two sectors, even under one authority (the reading staged before the ruling; Bill did not rule on it). One system shared by several bodies is one sector, as Togo's Digital Market Intelligence platform. A tool whose operating body is not named shows no public sector.

**Questions 1 to 4, rewritten 2026-12-05** (the agreement check of 2026-11-25 scored 11 of 20, and all nine splits were question 3 read within one source or across several; ruling 170 settled that two days after the draw, and the stage-5 clause it added was not in the questions the second drafter read, so Democratic Republic of the Congo, Djibouti and Zimbabwe, with results and two sectors, were read at 5, and Egypt at 4). Ruling 170 now stands in the wording, and so do the readings `corrections.csv` has made since:

- **In service is in use, by a public body, in its sector's work.** A launch or roll-out for use counts; a pilot, trial, test or prototype is under way, and so is a tool released with its outputs promised later. A later source saying the tool has not yet entered operation reverses an earlier launch (Tunisia's customs module).
- **What counts is a tool doing the sector's own work**: diagnosing, scoring risk, forecasting, checking declarations, grading, allocating or scheduling. A learning tool for pupils or teachers, such as a tutor or AI-made lesson content, is `other` unless it is shown working inside the education ministry's own system (Mozambique 003, Senegal 007, and from this rewrite Namibia 006 and Cameroon 001). So is a tool that writes an authority's reports or answers the public's questions (Madagascar 009, and from this rewrite Côte d'Ivoire 008).
- **Sectors are counted across sources** for questions 3 and 4, as ruling 170 says.
- **A measured result comes from the tool in service**: a figure from a pilot, a validation or its authors' test before service does not count (Mauritania 003, Sierra Leone's pilot result, Cameroon 004).


## 4. The norm

The Continental AI Strategy asks for AI adopted in the core sectors, with national centres of excellence or datasets supporting it and outcomes reported. This study asks the four questions above; it does not measure a country against the norm.

## 5. What the run reads

- **Carried**: nothing; no earlier study holds facts on these questions.
- **Read**: **589 story readings about the subject**, published since October 2023, in at most 20 stories a country: 559 in the batch's shared calls (147 calls over 732 stories), read once for every study that lists them, and 30 in 24 calls of its own. A story published before the three-year window can set no stage, and the twenty are each country's best ranked across the batch (`study-calls.py --batch … --cap 20`).
- **Not read**: the rest of the 7,184 documents this study lists, instruments, long reports, passing mentions and the documents the row's current cells cite. A question nothing answers is printed as *Not held*.

## 6. Token ceiling

**14 million** for this study; **85 million** for the batch, checked with `study-tokens.py` after every fan-out.

## 7. Tasks, in order

- [x] **D0. Prepared**: this file, `study.json` and the reading lists, 2026-10-16.
- [x] **D1. Read**, 2026-10-16: the batch's shared calls and this study's own, Sonnet drafters; 49 facts after the parent's corrections (`corrections.csv`).
- [x] **D2. Staged** as at 2026-09-30: 1 at 5, 8 at 3, 15 at 2; unplaced 1, no evidence 29. Every cell is a first pass; no second drafter.
- [x] **D3. Written, rendered and linted**, by `study-first-write.py`; on the soft-launch map. Reported to Bill.
- [x] **D4. Bill's ruling 170 applied**, 2026-11-27: §2, §3. Sectors are counted across sources, and stage 5 also needs three sectors. Fifteen cells moved `--kind ruling`: Côte d'Ivoire, Cameroon, DR Congo, Djibouti, Egypt, Gambia, Namibia, Nigeria, Senegal and Zimbabwe 3 to 4; Algeria, Ghana, Malawi, Tanzania and Uganda 3 to 5. DR Congo, Djibouti and Zimbabwe have measured results but two sectors. Eleven one-sector cells reassessed, unmoved. Angola, Ethiopia, Kenya and Morocco keep 5 with three sectors or more.
- [x] **D5. Ladder rewritten**, 2026-12-05, §2 and §3, and all 54 cells restaged `--kind ladder`. Namibia 4 to 3: its tutoring labs are a learning tool, leaving TB screening as the one sector. Cameroon and Côte d'Ivoire keep 4 on their other sectors. A fresh draw of 20 for the second drafter.

**Decided in the run**: Removed: a flood model's validation results read as a system in service (Mauritania, which stays at 3).

## Boundary

Nothing here writes to `C:\OSINT` or to `raw/`.
