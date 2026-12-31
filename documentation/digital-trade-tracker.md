---
type: design-note
reader: cc
title: digital-trade-tracker.md — the AfCFTA digital trade protocol tracker
last_reviewed: 2026-12-31
status: built 2026-12-31 (strategic review 9, R228); updated nightly (DATASET-UPDATE.md)
---

# The digital trade protocol tracker

**Question it answers:** which African countries are bound by the AfCFTA Protocol on Digital Trade, and how close are the others?

The fourth maintained dataset *(Bill, R203, 2026-12-31)*. Fields: `outputs/datasets/digital-trade-protocol/metadata.csv`. Page: `scripts/dataset-digital-trade.py`. Nightly gate: `scripts/digital-trade-scan.py`. What the protocol asks of each indicator is a separate matter: `digital-trade-protocol.md`.

## Rules

1. **Fifty-four rows, one a country, never added or removed.** The Sahrawi Republic is a party to the main agreement and is not among the 54.
2. **`stage` is the furthest step a source shows**: assessment, cabinet approval, parliament, deposited, domesticated. The dates of every step taken sit in their own columns.
3. **Only a deposit binds a country.** "Ratified" in the press has meant cabinet approval (Nigeria, November 2025), so open the source and record the step it shows. `Deposited` needs the African Union, the AfCFTA Secretariat, tralac or the government saying the instrument was lodged.
4. **An assessment is a review of national law against this protocol**, by government or with ministries taking part. A general e-commerce or readiness review is not one. A plan to hold one is `assessment: Planned` and leaves the stage alone.
5. **`Parliament`** covers tabled, one house and full approval; the `parliament` column says which.
6. **`Domesticated`** needs a source saying national law was aligned, after deposit. A single law that meets one article goes in `summary`.
7. **`None found` is an absence of evidence**, and the page says so.
8. Every row cites the page that dates its position. For a country with no step, that is tralac's September 2026 update, which says no country had deposited.

## First edition, 31 December 2026

No deposits. South Africa is in parliament, Nigeria has cabinet approval, nine countries have had or are having their law reviewed, and 43 show nothing. Read: the 59 catalogue records naming the protocol and eight web searches in English and French.

- **Unresolved:** the date of the South African National Assembly's vote, and whether the National Council of Provinces has voted.
- **Set aside:** a University of Cape Town newsletter of June 2025 says 15 countries had ratified. tralac, fifteen months later, says none had.
- **Watch:** Nigeria said in November 2026 that it expected a digital trade accord with Ghana, Rwanda, Kenya, South Africa and Egypt. It is a separate agreement and moves no row.
- **Watch:** the African Union Assembly's first annual report on ratification, due at its February 2027 session.

## Who else tracks it

Nobody found publishes a country-by-country status. The African Union's list covers the main agreement. tralac reports progress in prose. Nextrade Group scored readiness in October 2024, from national law and not from steps taken. AISPI's policy tracker has one entry for the whole protocol.
