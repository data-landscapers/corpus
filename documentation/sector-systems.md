---
type: design-note
reader: cc
title: sector-systems.md — the sector management information systems dataset
last_reviewed: 2026-12-31
status: design; three countries collected (Ghana, Kenya, Zambia), not published
---

# Sector systems

**Question it answers:** which management information systems run public sectors in Africa, where is each in use, and who owns, supplies, runs and pays for them? Health first; other sectors follow in the same structure.

**One sector at a time, published only when all 54 countries are collected** *(Bill, 2026-12-31, R204)*. Once health is live, the next sector is built in files of its own beside the published ones, and moves in when its 54 are complete: the nightly update and the page read the published files alone.

Fields: `outputs/datasets/sector-systems/metadata.csv`. Types: `lookups/system-types.csv`. Products: `lookups/system-products.csv`. Rows are checked and applied by `scripts/dataset-systems.py`. The preparatory work, and its unread first-pass country lists, are in `C:\Research\projects\sector-mis`.

## Rows

- One row per named system in a country, classified by what it does there, not by product. DHIS2 doing routine statistics and a separately named DHIS2 surveillance system are two rows; one platform with modules is one row, unless a module has its own name and a different programme runs it.
- National or public-sector systems, or ones a public programme relies on across several facilities. A single private hospital's own software is out, and so is a commercial product sold to facilities one by one, unless a public body chose it for several.
- Blank means no source found, never "no". A missing row does not mean the country has no such system.
- Out: births and deaths notification, immunisation registries, health information exchanges, blood banks, equipment maintenance, telemedicine and other tools that deliver care *(Bill, 2026-12-21)*.

## Status

- **In use** and **Rolling out** need evidence from 2020 or later that the system is working with real data. An order to begin is still **Planned**.
- **Pilot**: a trial, whatever the number of sites.
- **Unconfirmed**: it once ran, but nothing since 2020 shows it running.
- **Discontinued**: a source says it stopped. Silence is not evidence.
- Country counts are In use plus Rolling out, with pilots beside them. A country counts for every type a row lists, so a second type goes in only at the same status.

`latest_evidence` is the date the facts refer to. A strategy published in 2022 using 2020 data is 2020.

`sites_connected` counts sites on the system itself, not a wider programme it belongs to.

## Owner

Only where a source names the owner, as a "system owner" column does. Governing, funding, using or launching a system, or a copyright line, is not owning it.

## Patient records or hospital administration

1. Clinical record is the main job: `Patient records`.
2. Running the hospital is the main job: `Hospital administration`.
3. Both, and other facilities can open the records in practice: `Patient records|Hospital administration`.
4. Both, but records stay inside each hospital: `Hospital administration`, and `description` says it holds patient records.

## Products

A lookup, not a dataset: a product joins it when a second country uses it, is corrected when a source contradicts it, and is not checked on a schedule. Its developer, country and licence are copied into each row by script.

## Collecting a country

1. All types together: one strategy or audit often covers several. Search the catalogue by function and by local system name, in the country's languages, then the web.
2. Best sources, in order: audits and contracts; ministry strategies and budgets; funder project papers; press; supplier pages.
3. For each system, search again for its successor, supplier, funder and latest news.
4. Read the record before using it, not only the matching passage. A claim goes in only if a cited source says it.
5. Never infer the owner from the user, nor the supplier from the product's developer.
6. Keep `prep/sector-systems/{ISO3}-checklist.md`: each of the 12 types, what was searched, what was found or not.
7. `scripts/dataset-systems-quotes.py {ISO3}` tests every quote in the evidence file against its source. A second reader opens the pages it cannot, and settles whether the words support the claim, before `--apply`.
