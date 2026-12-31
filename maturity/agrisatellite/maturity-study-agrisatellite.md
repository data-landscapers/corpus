---
type: task
reader: cc
title: maturity-study-agrisatellite.md — satellite data put to use in farming, in four questions
last_reviewed: 2026-12-08
status: first pass run 2026-10-16; staged, written and on the soft-launch map; ruling 162 applied 2026-11-27; ladder rewritten 2026-12-08
---

# Maturity study: agrisatellite

*(Commissioned by Bill on 2026-10-16 as `data.geospatial--agricultural-use-of-satellite-data`, a first pass under `maturity/documentation/first-pass-batch.md`, in one batch with agrisatellite, metsatellite, digitalsovereignty, healthmis, educationmis, egovservices and ruralelectrification: the chapter the last seven indicators.)*

## 1. What is assessed

**Satellite data used for farming**: a government, agricultural research or early-warning service that uses satellite or remote-sensing data to monitor crops, forecast yields, warn of drought or locusts, or map land for agriculture. What puts satellite data to work for agriculture counts, whatever it is called.

The study redraws `data.geospatial--agricultural-use-of-satellite-data`, which as at 2026-08-31 puts two countries at stage 3, nine at 2 and 43 unplaced. It touches no other row.

| Sub-indicator | Indicator text | Id |
|---|---|---|
| Satellite data in agriculture | Agricultural use of satellite data: satellite data in agriculture | `data.geospatial--agricultural-use-of-satellite-data` |

Anything else the evidence names is `other`, noted and never staged: weather forecasting with no farming product, mapping for a census or for cities, a satellite launch or a space agency with no farming use on record, an insurance or agritech product sold by a company with no government part, a donor study of the region.

## 2. The questions

Asked in order. Each is answered with a date and a link, from the last three years.

| # | Question | A yes is |
|---|---|---|
| 1 | Is satellite data being put to use in farming? | A ministry, agency or research institute used satellite or remote-sensing data in a farming study or pilot, or is preparing a service that will. A partner's own work on the country's farming also answers it |
| 2 | Is a government service in use? | A source says a crop-monitoring, drought or locust early-warning, or land-use service using satellite data is in service now, in government hands, for part of the country or for one purpose |
| 3 | Are its outputs issued regularly? | A source says that service issued bulletins, maps or forecasts on a schedule (weekly, monthly or each season) |
| 4 | Do they reach farmers? | A source counts the farmers, extension workers or districts receiving advice, alerts or insurance based on that service's satellite data |

## 3. The ladders

**Satellite data in agriculture**

| Stage | Answers |
|---|---|
| 1 Absent | A source from the past three years says no farming service or institution uses satellite or remote-sensing data. |
| 2 Under way | Yes to 1: satellite data is studied, piloted, planned or used by a partner |
| 3 In service | Yes to 2: a government body runs the service, or receives and uses what a partner built |
| 4 Published | Yes to 3: that service issues bulletins, maps or forecasts on a schedule |
| 5 Mature | Half or more of farmers, or of farming districts, receive advice, alerts or insurance based on the service's satellite data. *(R210)* |

**Question 2, in government hands** *(rewritten 2026-12-08; carries Bill's ruling, message 162)*. Either of these counts:

- a ministry, public agency or public research institute runs the service;
- a donor, research partner or firm built or runs it, and a source shows a ministry or agency receiving and using what it produces.

A government index insurance scheme that settles payouts on satellite data counts as a drought service, unless it is still a pilot.

These answer question 1 only:

- a service a partner runs for itself, such as FAO's GIEWS briefs, the FEWS NET monitor, WFP's bulletins, a World Bank-led monitor or FAO-managed SWALIM and FSNAU;
- a study, pilot, test, beta, design specification, training course, agreement, plan, satellite or receiving station;
- a system still being handed over to national ownership;
- a statement of what a body's mapping is for, or of what it pioneered, with no service named as running now;
- a bulletin whose satellite content is a partner's maps reprinted;
- a bulletin that quotes a vegetation index such as NDVI, where nothing on file shows the body works with satellite data. Burkina Faso's ANAM bulletin counts, because other rows show that work; Liberia's does not.
- a met office bulletin whose only satellite content is rainfall estimates (Bill's ruling 216, 2026-12-09).

**Question 3**: monitoring often, or being able to access maps, is not issuing them on a schedule. Outputs sent to the bodies that use them count as well as public ones.

**Question 4**: the count is of the service that answers questions 2 and 3, not of another scheme in the same country.

**Each step of the ladder must be met to progress** *(Bill, message 114; method §3.3)*. `study.json` holds this as three aspects: `service` (`inservice`, `underway`, `none`) for stage 1 and questions 1 and 2, `published` (`scheduled`) for 3 and `reach` (`counted`) for 4. **Dated by the source** *(housekeeping 69)*: `service` and `published` are standing states (`source_dated`), so a month-only fact of the as-at's month counts once its source is published.

## 4. The norm

The African Space Strategy asks that space-derived products be used for decision-making; the AU Digital Agriculture Strategy asks for remote sensing in monitoring and forecasting. This study asks the four questions above; it does not measure a country against the norm.

## 5. What the run reads

- **Carried**: nothing; no earlier study holds facts on these questions.
- **Read**: **166 story readings about the subject**, published since October 2023, in at most 20 stories a country: 13 in the batch's shared calls (8 calls over 36 stories), read once for every study that lists them, and 153 in 53 calls of its own. A story published before the three-year window can set no stage, and the twenty are each country's best ranked across the batch (`study-calls.py --batch … --cap 20`).
- **Not read**: the rest of the 1,308 documents this study lists, instruments, long reports, passing mentions and the documents the row's current cells cite. A question nothing answers is printed as *Not held*.

## 6. Token ceiling

**12 million** for this study; **75 million** for the batch, checked with `study-tokens.py` after every fan-out.

## 7. Tasks, in order

- [x] **D0. Prepared**: this file, `study.json` and the reading lists, 2026-10-16.
- [x] **D1. Read**, 2026-10-16: Sonnet drafters, self-contained calls; corrections in `corrections.csv`.
- [x] **D2. Staged** as at 2026-09-30: 1 at 4, 8 at 3, 27 at 2; unplaced 1, no evidence 17. Every cell is a first pass; no second drafter.
- [x] **D3. Written, rendered and linted**; on the soft-launch map. Reported to Bill.
- [x] **D4. Bill's ruling 162 applied**, 2026-11-27: §2 and §3. A partner-built tool a ministry receives and uses is a service in use. Six cells restaged `--kind ruling`: Côte d'Ivoire, Gambia, Namibia and Zimbabwe 2 to 3; Malawi and Madagascar 2 to 4, their monthly forecasts and bulletins restored. Eswatini and Togo, whose bulletins reproduce FAO imagery without saying it is satellite data, and Burkina Faso's GARBAL, a partner's own service, are unmoved.
- [x] **D5. Ladder rewritten**, 2026-12-08 (R185): §2 and §3 now carry what the rulings and `corrections.csv` settled. All 54 cells restaged `--kind ladder`.
- [x] **D6. Bill's ruling 216**, 2026-12-09: a met office bulletin whose only satellite content is rainfall estimates is not a service. It confirms the cells as staged (Zambia, Ghana, Guinea-Bissau), so nothing is restaged.

**Decided in the run**: Removed at the top-stage check: COM-002, FAO's GIEWS maps, not a government service; GNB-003, WFP's bulletin, not a government service; MWI-002, GEOCIF forecasts from an international project, not a government service; SOM-003, FSNAU is managed by FAO, not a government service; SSD-002, a World Bank-led monitor, not a government service; SSD-004, a World Bank-led monitor, not a government service.

## Boundary

Nothing here writes to `C:\OSINT` or to `raw/`.
