---
type: design-note
reader: cc
title: sector-systems.md — the sector management information systems dataset
last_reviewed: 2027-01-01
status: health, education and identity published in one table since 1 January 2027, at /datasets/sector-systems/
---

# Sector systems

**Question it answers:** which management information systems run public sectors in Africa, where is each in use, and who owns, supplies, runs and pays for them? Health, education and identity; other sectors follow in the same structure.

**One sector at a time, published only when all 54 countries are collected** *(Bill, 2026-12-31, R204)*. The next sector is built in `outputs/datasets/sector-systems-{sector}/`, with a copy of the metadata, and joins when its 54 are complete (*One table*, below).

Fields: `outputs/datasets/sector-systems/metadata.csv`. Types: `lookups/system-types.csv`. Education's types and EMIS test: `sector-systems-education.md`. Identity's: `sector-systems-identity.md`. Products: `lookups/system-products.csv`. Rows are checked and applied by `scripts/dataset-systems.py`. The preparatory work, and its unread first-pass country lists, are in `C:\Research\projects\sector-mis`.

## One table

*(Bill, 2027-01-01.)* One master, one page and one charts page for every published sector, with a `sector` column.

- **No column belongs to one sector.** Where values differ by sector (`service_level`, `data_held`), metadata lists them as `Health: A; B. Education: C`, which the scripts read. A new sector adds its values there, never a column.
- **Not yet collected is not blank.** A field nobody has looked for in a sector says so in its definition. Record reach is health's only.
- **`function`** is what a system does in terms every sector shares. It follows from `system_type` through `lookups/system-types.csv`; `--refill` fills it.
- **`last_updated`, `update_reason`, `revision_details`** are read from the change log at publication and are not in the master.
- **One system, one row**, even where two sectors use it: it goes to the sector it serves. The check fails on a name two sectors share with a source in common.
- **Joining a sector**: append its rows; move its pieces and considered files in, named for the sector; re-key its log rows; add it to `PUBLISHED` (`dataset-systems.py`), `SECTORS` (`dataset-sector-systems.py`, `incident-charts-pptx.py`) and the sections in `incident-slides.py`, whose anchor must be the sector's id.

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

## Pieces

A **piece** is one system named in one held record, with whatever else that record says of it. `scripts/system-pieces.py` finds them, tests each quote against the record, and joins a piece to a row by country and name; `lookups/system-aliases.csv` adds names a row does not carry. A joined piece fills only blank cells. All pieces stay in `outputs/datasets/sector-systems/pieces-{sector}.csv`, so each filled cell keeps its own source. The quotes stay in `prep/`, since this repository is public.

**Haiku reads, a session confirms.** What a Haiku piece could fill waits in `offered` until a session has opened the record and set `reader` to `confirmed` or `refused`.

**The pilot and the backlog, 31 December 2026** *(R236)*. The candidates are the 1,836 `dpi.mis` records whose title or summary is about health; the class holds 5,265, the rest other sectors.

| | Records | Pieces kept | Cost |
|---|---|---|---|
| Sonnet, a random 300 | 300 | 301 | about 1M session tokens |
| Haiku, the same 300, blind | 300 | 316 | $0.11 |
| Haiku, all the others | 1,536 | 1,543 | $0.55 |

Haiku found 84% of Sonnet's pieces and 71 that Sonnet had not; some of those are not health systems. That is good enough to extract, not to fill.

- **The three collected countries gained five cells**: searching had already found nearly everything. Of 17 first offers, 10 were refused and 4 confirmed: a strategy's start year read as the system's, "the Agency" as a manager.
- Collection starts from the pieces: read a country's pieces before searching.
- **Join before the second read, never after.** On 31 December a join run last put back five values the second reader had just removed; they were taken out by hand.
- A name two rows share joins neither. A generic name, "HMIS", is left unjoined.

## Registers and cost

*(R232, 31 December 2026.)* `lookups/system-registers.csv` holds what the public registers say, by country. **They add little.** DHIS2's list names 47 of the 54 and OpenMRS's 35, without saying which system or sector. OpenMRS's list of version 3 sites names four national systems. GovTech asks for the names of finance, tax, payroll, customs and procurement systems, none in health: it is the seed for those sectors. DPI Map covers identity, payments and data exchange only. OpenMRS's Atlas needs a login, and WHO's Digital Health Atlas did not answer.

**Three countries cost US$9.70 at list price, US$3.20 each**: about US$1.75 for the collector, US$0.60 for the second reader and the rest for the session that ran them. The other 51 followed on 31 December 2026, each with a second read.

## A new row from pieces

Pieces do not make a row by themselves. Whoever collects the country groups its pieces by system, reads the records, and writes the row under the rules above. **A partial row is allowed**: name, country, type, status and one source, the rest blank.

**The four shared fields for health, 1 January 2027**: 926 rows read from their held sources only, 729 gained at least one of service level, update frequency, data held and record level, 1,238 cells. Eight Sonnet readers, about 2.1M tokens, and one second reader who refused 20 of 1,261 quotes. Quotes are in `prep/sector-systems/{ISO3}-shared-evidence.csv`, the brief in `BRIEF-3.md` there.
