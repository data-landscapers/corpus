---
type: design-note
reader: cc
title: internet-shutdowns.md — the internet shutdowns and outages dataset
last_reviewed: 2026-12-17
status: first version built 2026-12-17, unlinked and noindex; updated nightly (DATASET-UPDATE.md)
---

# Internet shutdowns and outages

**Question it answers:** where in Africa did people lose internet or phone service, for how long, why, and did anyone order it?

Requested by Bill on 2026-12-17: from our own evidence, from January 2026, in the format and layout of Cyber incidents (`cyber-incidents.md`). Fields: `outputs/datasets/internet-shutdowns/metadata.csv`. The external trackers are compared in `shutdown-data-sources.md`.

## Inclusion

A row needs all four.

1. **A loss of service:** internet, phone or satellite service, or named social media or messaging platforms, cut off or badly degraded.
2. **A place:** a country, region, town, or one operator's customers.
3. **A start from 1 January 2026,** known, estimated or reported.
4. **A record in `raw/`** that says so and that has been opened.

Deliberate cuts and accidental outages are both in, told apart by `incident_type` and `ordered_by`.

## Exclusions

- Cuts that began before 2026, even if still in force: Facebook in Uganda, X in Tanzania, Annobón in Equatorial Guinea, Lac province in Chad. The info panel tells readers.
- Blocks on single websites, news outlets or types of content.
- Cable faults and maintenance where the source says users lost nothing, as on Congo's WACS link in October.
- One organisation's own connection or systems, and cloud-provider failures (Microsoft, November).
- Action against unlicensed Starlink terminals.
- Electricity blackouts with no reported effect on networks.
- Weak or recurring poor service with no dated event, yearly counts of fibre cuts, and events whose only source is an opinion piece.

## Counting

- One row per event per country. One cable fault felt in two countries is two rows.
- A run of cuts with one occasion is one row: Sudan's ten exam cuts.
- A full shutdown that narrows to a platform block is two rows, because different services were lost: Uganda in January.
- An outage that is also a cyber incident appears in both datasets: Unitel.

## Judgement

- **Who ordered it is never inferred.** "Government, reported" needs a source that attributes it. Where sources conflict, or no source gives the cause of an outage, it is "Disputed or not known".
- **`cause` is an occasion for a deliberate cut, not a motive.**
- No end date is guessed. "End not reported" means no record held says service returned.

## What readers must be told

It counts what our sources reported, not every loss. Outages are covered least evenly: countries whose press reports network faults have more rows.
