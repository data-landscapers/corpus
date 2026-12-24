---
type: task
reader: cc
title: maturity-study-metsatellite.md — satellite data in the national weather service, in four questions
last_reviewed: 2026-11-11
status: first pass run 2026-10-16; staged, written and on the soft-launch map; waits for Bill's acceptance
---

# Maturity study: metsatellite

*(Commissioned by Bill on 2026-10-16 as `data.geospatial--meteorological-use-of-satellite-data`, a first pass under `maturity/documentation/first-pass-batch.md`, in one batch with agrisatellite, metsatellite, digitalsovereignty, healthmis, educationmis, egovservices and ruralelectrification: the chapter the last seven indicators.)*

## 1. What is assessed

**Satellite data in the national weather service**: the national meteorological service's reception of satellite data and its use in forecasts and warnings. What brings satellite data into national weather forecasting counts, whatever it is called.

The study redraws `data.geospatial--meteorological-use-of-satellite-data`, which as at 2026-08-31 puts four countries at stage 3, three at 2 and 47 unplaced. It touches no other row.

| Sub-indicator | Indicator text | Id |
|---|---|---|
| Satellite data in weather services | Meteorological use of satellite data: satellite data in weather services | `data.geospatial--meteorological-use-of-satellite-data` |

Anything else the evidence names is `other`, noted and never staged: a ground weather station or radar with no satellite data, a farming service using satellite maps, a satellite launch or a space agency, a mobile operator's weather app, a regional centre's product with no national use on record.

## 2. The questions

Asked in order. Each is answered with a date and a link.

| # | Question | A yes is |
|---|---|---|
| 1 | Does the weather service receive satellite data? | A source from the last three years says the national meteorological service gets satellite data by any route: its own receiving station installed, contracted or being upgraded, a PUMA station the African Union Commission lists as installed or contracted for the country, EUMETCast, or satellite products taken from the internet |
| 2 | Does it use it in forecasts? | A source from the last three years says the national meteorological service uses satellite data or products in its forecasts or nowcasting, or shows them on its own site or lists them among its operational tools |
| 3 | Does it issue warnings from it? | A source from the last three years says the national meteorological service issues early warnings or impact-based forecasts that draw on satellite data |
| 4 | Is the service ISO 9001-certified? | A source from the last three years says the national meteorological service holds ISO 9001 certification, and a source shows that certificate's scope takes in public forecasts, warnings, climate services or all the service's branches |

## 3. The ladders

**Satellite data in weather services**

| Stage | Answers |
|---|---|
| 1 Absent | A source from the past three years says the national weather service receives no satellite data. |
| 2 Receiving | Yes to 1: by its own station or any other route |
| 3 Used in forecasts | Yes to 2: the service is said to use the data in its forecasts |
| 4 Warnings issued | Yes to 3 |
| 5 Certified | Yes to 4: the certificate's stated scope takes in public forecasts, warnings, climate services or every branch; aviation only, or no stated scope, does not count |

**Each step of the ladder must be met to progress** *(Bill, 2026-11-09, message 114; method §3.3)*. `study.json` holds this as three aspects: `stream` (`inservice`, `underway`, `none`) for stage 1 and questions 1 and 2, `warnings` (`issued`) for 3 and `certified` (`certified`) for 4.

**Displaying satellite products is using them; a pilot is not established use; a 2023 project with nothing since is not in service** *(Bill, 2026-11-11, message 125)*. Niger's live Meteosat imagery page answers question 2, NER 2→3; South Sudan's forecasting pilot is under way, SSD 3→2; Lesotho's 2023 consultancy nowcasting system has no later source, LSO 3→unplaced. Djibouti and Somalia stay at 3.

**Questions 1 and 2, rewritten 2026-12-04** (the agreement check scored 13 of 20, and three of its seven splits were readings, not new facts: Djibouti and Niger, whose satellite imagery comes over the internet, were unplaced by one reading and 3 by the other, and Somalia's receiver launched for forecasting 2 and 3; the other four followed facts added after the draw). Ruling 125 is kept and now stands in the rung's wording:

- **Any route counts for question 1**: the service's own station, EUMETCast, a PUMA station the African Union Commission lists as installed or contracted for the country, or satellite products taken from the internet (EUMETView, web imagery). A station not named as the service's, such as ASECNA's at an airport or a regional relay, does not.
- **Question 2 is use by the service, stated**: the service or a reviewer says satellite data or products go into its forecasts or nowcasts; a receiver it put into service is said to supply its forecasting; it shows satellite products on its own site or lists them among its operational tools; or it runs a forecasting tool built on satellite estimates, such as flash flood guidance. A station installed and receiving with nothing said of forecasts stays at 2, and so do a pilot, training, and a ministry tool being piloted.

**Certification must cover public forecasts or warnings** *(Bill, 2026-12-14, message 226)*. A certificate for aeronautical services alone does not answer question 4, and nor does one whose scope no source states. Burkina Faso, Egypt, Morocco and Rwanda, scope unstated, fall 5→4; Seychelles falls 5→4, its November 2026 audit keeping certification for aeronautical services only.

**A satellite warning product shown on the service's site is use (question 2), not a warning issued** (2026-12-24): question 3 needs an alert or forecast the service puts out.

**Question 4, rewritten 2026-12-24** (five rulings under message 226 turned on scope). Read the certificate's scope from what a source states, never from the standard's name or the agency's role:

- **Counts**: a scope naming public forecasts, warnings or climate services, or all the service's branches or departments.
- **Does not count**: aeronautical or aviation services only; a certificate or renewal with no stated scope, including "meteorological assistance"; an audit, tender or order that names no scope; a certificate past the validity a source gives, with no later renewal; a plan to widen it.
- **The `certified` column** holds `certified` only where the answer is yes.

## 4. The norm

The Integrated African Strategy on Meteorology asks for sustained access to geostationary and polar-orbiting satellites, WMO's observing standards and ISO 9001 certification for every national weather service. This study asks the four questions above; it does not measure a country against the norm.

## 5. What the run reads

- **Carried**: nothing; no earlier study holds facts on these questions.
- **Read**: **73 story readings about the subject**, published since October 2023, in at most 20 stories a country: 13 in the batch's shared calls (8 calls over 36 stories), read once for every study that lists them, and 60 in 25 calls of its own. A story published before the three-year window can set no stage, and the twenty are each country's best ranked across the batch (`study-calls.py --batch … --cap 20`).
- **Not read**: the rest of the 279 documents this study lists, instruments, long reports, passing mentions and the documents the row's current cells cite. A question nothing answers is printed as *Not held*.

## 6. Token ceiling

**12 million** for this study; **75 million** for the batch, checked with `study-tokens.py` after every fan-out.

## 7. Tasks, in order

- [x] **D0. Prepared**: this file, `study.json` and the reading lists, 2026-10-16.
- [x] **D1. Read**, 2026-10-16: Sonnet drafters, self-contained calls; corrections in `corrections.csv`.
- [x] **D2. Staged** as at 2026-09-30: 5 at 4, 2 at 3, 10 at 2; unplaced 0, no evidence 37. Every cell is a first pass; no second drafter.
- [x] **D3. Written, rendered and linted**; on the soft-launch map. Reported to Bill.

**Decided in the run**: Nothing removed.

## Boundary

Nothing here writes to `C:\OSINT` or to `raw/`.
