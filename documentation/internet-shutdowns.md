---
type: design-note
reader: cc
title: internet-shutdowns.md — the internet shutdowns and outages dataset
last_reviewed: 2026-12-21
status: in the dataset navigation since 2026-12-17 as Shutdowns & Outages; updated nightly (DATASET-UPDATE.md), fed by the incidents sweep (OSINT SWEEP-INCIDENTS.md)
---

# Internet shutdowns and outages

**Question it answers:** where in Africa did people lose internet or phone service, for how long, why, and did anyone order it?

Requested by Bill on 2026-12-17: from our own evidence, from January 2026, in the format and layout of Cyber incidents (`cyber-incidents.md`). Fields: `outputs/datasets/internet-shutdowns/metadata.csv`. The external trackers are compared in `shutdown-data-sources.md`.

## Inclusion

A row needs all four.

1. **A loss of service:** internet, phone or satellite service, or named social media or messaging platforms, cut off or badly degraded.
2. **A place:** a country, region, town, or one operator's customers.
3. **In force at some point since 1 January 2026.** A cut that began earlier needs a 2026 source showing it still in force *(Bill, 2026-12-17)*. A tracker that merely lists it as open is not enough: Pulse leaves ended blocks open.
4. **A record in `raw/`** that says so and that has been opened. A page staged for the next ingest counts once opened.

**There is no minimum size.** The test is the source: **an automated notice alone never makes a row** *(2026-12-21)*. That means a fault notice on the Nigerian regulator's portal, or a GeoCables measurement page. A press, operator, government or regulator's statement, or a monitor's written report on the event (NetBlocks, Cloudflare), does; the notice may then support the row. Why: a sample of 120 portal notices puts 2026 at about 3,000, a fifth of them over several states and dozens over all states, so no size cut-off works. Nine rows of 17 and 18 December predate the rule and rest on such notices alone: AGO-002, BEN-001, COD-010, GMB-002, NGA-003 to NGA-005, STP-001, ZMB-001.

Deliberate cuts and accidental outages are both in, told apart by `incident_type` and `ordered_by`.

## Exclusions

- Earlier cuts not shown in force in 2026, checked 2026-12-17: Togo's block on Facebook and Telegram (Access Now ends it on 25 September 2025), Amhara (347 days from August 2023, Freedom House), WhatsApp calls in Sudan (July 2025), Zamfara North in Nigeria (2025), and Somalia's 2023 bans. A 2026 source would bring any of them in.
- Blocks on single websites, news outlets or types of content.
- Cable faults and maintenance where the source says users lost nothing, as on Congo's WACS link in October.
- One organisation's own connection or systems, and cloud-provider failures (Microsoft, November).
- Action against unlicensed Starlink terminals, a national switch-off included (Uganda, January).
- A mobile money service failing alone, with phone and internet working (M-PESA, October).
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
