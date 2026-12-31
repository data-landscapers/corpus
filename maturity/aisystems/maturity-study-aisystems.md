---
type: task
reader: cc
title: maturity-study-aisystems.md — AI models, datasets and computing built or hosted in the country, in four questions
last_reviewed: 2026-11-30
status: first pass run 2026-10-16; staged, written and on the soft-launch map; waits for Bill's acceptance
---

# Maturity study: aisystems

*(Commissioned by Bill on 2026-10-16 as `tech.ai--development-of-national-regional-ai-systems`, a first pass under `maturity/documentation/first-pass-batch.md`, in one batch with aigovernment, aisectoral, aisystems, aiabuse, techhubs and startups: the chapter Technology.)*

## 1. What is assessed

**AI capacity built in the country**: an AI model, a dataset made for AI, or computing for AI (GPUs, an AI supercomputer or an AI factory) developed or hosted in the country, by government, universities or companies. What builds or hosts AI in the country counts, whatever it is called.

The study redraws `tech.ai--development-of-national-regional-ai-systems`, which as at 2026-08-31 puts eight countries at stage 3, 31 at 2 and 15 unplaced. It touches no other row.

| Sub-indicator | Indicator text | Id |
|---|---|---|
| AI built at home | Development of national / regional AI systems: AI built at home | `tech.ai--development-of-national-regional-ai-systems` |

Anything else the evidence names is `other`, noted and never staged: a foreign AI product used with no local development, an AI strategy or law, a data centre with no AI computing named, a training course, hackathon or skills programme.

## 2. The questions

Asked in order. Each is answered with a date and a link.

| # | Question | A yes is |
|---|---|---|
| 1 | Is a national AI model, dataset or AI computing facility under way? | A source from the last three years says one is being built, piloted, or planned with a named builder, funder or site |
| 2 | Is one built or hosted in the country in service? | A source from the last three years shows an AI model built in the country released or in use, a dataset built in the country for AI published, or AI computing in service in the country |
| 3 | Is AI computing in service in the country? | A source from the last three years shows GPU servers or other AI accelerators in service at a site in the country. One server counts. These do not: a desktop AI computer or workstation; a supercomputer or "AI computing" with no accelerator named; a service whose hardware site is not stated; hardware planned, bought or delivered but not yet in service |
| 4 | Is it shared with users? | A source from the last three years says national AI computing, models or datasets are open to researchers, startups or other countries, with users from outside the body that runs them named or counted |

## 3. The ladders

**AI built at home**

| Stage | Answers |
|---|---|
| 1 Absent | A source from the past three years says no AI model, dataset or AI computing is developed or hosted in the country. |
| 2 Under way | Yes to 1 |
| 3 Model or dataset | Yes to 2 |
| 4 AI computing | Yes to 3 |
| 5 Mature | Half or more of the country's public universities or research institutes use its national AI computing, models or datasets. *(R210)* |

**Users, settled as worded** *(Bill, 2026-10-23)*: users of the whole machine count, whether or not they ran on its AI hardware; downloads of a model are not users.

**Each step of the ladder must be met to progress** *(Bill, 2026-11-09, message 114; method §3.3)*. `study.json` holds this as three aspects: `build` (`inservice`, `underway`, `none`) for stage 1 and questions 1 and 2, `compute` (`compute`) for 3 and `shared` (`shared`) for 4.

- **Use by government bodies or by the builder is not sharing** *(Bill, 2026-11-09, message 80)*: question 4 needs the system open to researchers, startups or other countries. Togo's UNDP GPU server, used by two government bodies and the lab that runs it, stays at 4.

- **Built in the country** *(Bill, message 175; question 2 rewritten under R185, 2026-12-09)*: a source shows it by naming a maker based there (a body, company, university, startup or team that the source places there or calls the country's own) or by saying the work was done there. A foreign partner does not disqualify where such a maker is named. An organisation of the country counts though its founder studies abroad. A model of a national language, a launch or use in the country, an individual placed abroad, or a record naming no maker or place shows nothing.
- **Computing is in the country only where a source places the hardware there.** A service sold in the country on hardware whose site is not stated is under way, not in service.
- **In service means released or in use.** A pilot or an unreleased prototype is under way.
- **A maker's name does not place it** *(Bill, 2026-12-14, message 219)*: a maker called after the country, such as "AI Eswatini", with no source stating its base, does not show the work was done there. Eswatini falls 3→2.
- **A facility means GPU servers, not desktops** *(Bill, 2026-12-14, message 218)*: desktop AI computers, such as NVIDIA DGX Spark units, and a single GPU workstation do not answer question 3. Madagascar and Mauritania fall 4→3; Tanzania stays at 4 on the University of Dodoma's NVIDIA A30 and A6000 GPU servers.

- **Question 3 rewritten under R185** *(2026-12-25)*: three of the four rulings since the last rewrite turned on what counts as AI computing (messages 218, 219). The row now states the test the cells already follow.

## 4. The norm

The Continental AI Strategy asks that a country can manage its own data and AI, Local First: sovereign or regional computing, open national datasets and talent, taking part in continental AI infrastructure. This study asks the four questions above; it does not measure a country against the norm.

## 5. What the run reads

- **Carried**: nothing; no earlier study holds facts on these questions.
- **Read**: **595 story readings about the subject**, published since October 2023, in at most 20 stories a country: 554 in the batch's shared calls (147 calls over 732 stories), read once for every study that lists them, and 41 in 27 calls of its own. A story published before the three-year window can set no stage, and the twenty are each country's best ranked across the batch (`study-calls.py --batch … --cap 20`).
- **Not read**: the rest of the 7,217 documents this study lists, instruments, long reports, passing mentions and the documents the row's current cells cite. A question nothing answers is printed as *Not held*.

## 6. Token ceiling

**14 million** for this study; **85 million** for the batch, checked with `study-tokens.py` after every fan-out.

## 7. Tasks, in order

- [x] **D0. Prepared**: this file, `study.json` and the reading lists, 2026-10-16.
- [x] **D1. Read**, 2026-10-16: the batch's shared calls and this study's own, Sonnet drafters; 104 facts after the parent's corrections (`corrections.csv`).
- [x] **D2. Staged** as at 2026-09-30: 8 at 4, 14 at 3, 14 at 2; unplaced 0, no evidence 18. Every cell is a first pass; no second drafter.
- [x] **D3. Written, rendered and linted**, by `study-first-write.py`; on the soft-launch map. Reported to Bill.

**Decided in the run**: Removed: funding for computing centres read as computing in service (Namibia, now 2).
- [x] **Ruling 175 applied**, 2026-11-30, `--kind ruling`: Mauritania and Lesotho 3 to 2, Guinea-Bissau 3 to no evidence.

## Boundary

Nothing here writes to `C:\OSINT` or to `raw/`.
