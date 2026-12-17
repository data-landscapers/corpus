---
type: reference
reader: cc
title: shutdown-data-sources.md — who publishes structured data on internet shutdowns and outages
last_reviewed: 2026-12-17
status: surveyed; nothing imported
---

# Structured data on shutdowns and outages

**Verdict: Access Now's STOP sheet is the base for past years, Internet Society Pulse the running check, IODA the measurement.** Files were read live on 2026-12-17; African counts are for our 54 countries.

| Source | Unit | Access | Africa | Reuse |
|---|---|---|---|---|
| Access Now, STOP (#KeepItOn) | Shutdown, one row, 46 columns: dates, place, network, who ordered it, cause, government's stated reason, services, source link | Google Sheet, a tab a year, 2016–2025 | 219 of 2,102 rows; 33 in 2025 | Site policy is CC BY 4.0 for its original material, but it is written about images and graphics and does not name the dataset. Confirm before republishing |
| Internet Society Pulse | Shutdown, 8 columns: dates, reach, verification, cause, regions, services. No source link | CSV, no login; API with a key | 140 of 978 rows since 2019; 14 in 2026 | Terms 3.2: non-commercial, no redistribution or sublicensing; credit "Provided by Internet Society" |
| IODA, Georgia Tech | Detected drop: start, duration, score, signal. No cause | Open API, no key | Any country | "All Rights Reserved" in every response |
| OONI | Blocking incident: dates, services, networks; and raw tests | Open API, no key | 23 of 67 incidents, 13 countries | Non-commercial (CC BY-NC-SA 4.0), as the AWS registry lists it |
| PrivacyAffairs | Episode, 74 rows, 2026 only, source link each | CSV, updated monthly | 14 of the rows on its page | None stated. A VPN review site, so a finding aid only |
| V-Dem, `v2smgovshut` | Expert rating, country and year | CSV, yearly | Not checked | CC BY-SA 4.0. A score, so outside our external-data rule |
| Cloudflare Radar | Outage with cause and link | API with a token | Not tested | CC BY-NC 4.0 (`cloudflare-radar-assessment.md`) |

NetBlocks and Top10VPN publish posts and report tables; no data file was found. Google's Transparency Report has a traffic-disruption page whose download was not established.

**Power.** No Africa-wide list of outages was found, only country studies (Uganda, Ghana, South Africa).

## Traps

- **They count differently.** STOP takes a run of cuts with one cause as one row and repeats a continuing block each year. Pulse counts each exam-day cut: ten of its fourteen 2026 rows are Sudan's April exams.
- **Pulse is thinner for Africa**: 9 rows starting in 2025 against STOP's 33. In 2026 it lacks the Guinea, Tunisia, Ethiopia (Tigray) and Equatorial Guinea (Facebook, TikTok) cases PrivacyAffairs lists.
- **Pulse leaves ended blocks open.** It shows Togo's June 2025 block as ongoing; STOP ends it on 25 September 2025, executive government, nationwide. That fills the gaps our Togo cell names, but falls days outside its twelve months (as at 2026-09-30), so no stage moves.
- **STOP is yearly.** 2026 arrives about March 2027.
- **STOP files North Africa under MENA**, so filter by country, not region.
- An IODA drop is not a shutdown until a source says who ordered it.

## For us

`gov.discourse--open-discussion-of-government-policy` already holds the main 2026 cuts from news. STOP adds who ordered a cut, its dates and a link. As an external source it would enter as claims (`external-datasets.md`), each citing its own link where that opens.
