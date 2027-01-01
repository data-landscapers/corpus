---
type: design-note
reader: cc
title: sector-systems.md — the sector management information systems dataset
last_reviewed: 2027-01-01
status: health, education, identity and agriculture published in one table since 1 January 2027, at /datasets/sector-systems/
---

# Sector systems

**Question it answers:** which management information systems run public sectors in Africa, where is each in use, and who owns, supplies, runs and pays for them? Health, education, identity, and agriculture and land; other sectors follow in the same structure.

**One sector at a time, published only when all 54 countries are collected** *(Bill, 2026-12-31, R204)*.<!-- internal --> The next sector is built in `outputs/datasets/sector-systems-{sector}/`, with a copy of the metadata, and joins when its 54 are complete (*One table*, below).<!-- /internal -->

<!-- internal -->
Fields: `outputs/datasets/sector-systems/metadata.csv`. Types: `lookups/system-types.csv`. Each sector's own types and tests: `sector-systems-{sector}.md`. Products: `lookups/system-products.csv`. Rows are checked and applied by `scripts/dataset-systems.py`. The preparatory work, and its unread first-pass country lists, are in `C:\Research\projects\sector-mis`.

**What the public page leaves out**: `scripts/methodology.py` publishes these notes at `/methodology/sector-systems/`. Text between an `internal` comment and its closing one is not published: paths, scripts, model names, costs and how a run is organised.
<!-- /internal -->

## One table

*(Bill, 2027-01-01.)* One master, one page and one charts page for every published sector, with a `sector` column.

- **No column belongs to one sector.** Only the values may differ by sector, as in `service_level` and `data_held`.<!-- internal --> Metadata lists them as `Health: A; B. Education: C`, which the scripts read. A new sector adds its values there, never a column.<!-- /internal -->
- **Not yet collected is not blank.** A field nobody has looked for in a sector says so in its definition. Record reach is health's only.
- **`function`** is what a system does in terms every sector shares. It follows from `system_type`.<!-- internal --> `lookups/system-types.csv` holds the match; `--refill` fills it.<!-- /internal -->
- **`last_updated`, `update_reason`, `revision_details`** are read from the change log at publication.<!-- internal --> They are not in the master.<!-- /internal -->
- **One system, one row**, even where two sectors use it: it goes to the sector it serves.<!-- internal --> The check fails on a name two sectors share with a source in common.<!-- /internal -->
<!-- internal -->
- **Joining a sector**: append its rows; move its pieces and considered files in, named for the sector; re-key its log rows; add it to `PUBLISHED` (`dataset-systems.py`), `SECTORS` (`dataset-sector-systems.py`, `incident-charts-pptx.py`) and the sections in `incident-slides.py`, whose anchor must be the sector's id.
<!-- /internal -->

## Rows

- One row per named system in a country, classified by what it does there, not by product. DHIS2 doing routine statistics and a separately named DHIS2 surveillance system are two rows; one platform with modules is one row, unless a module has its own name and a different programme runs it.
- National or public-sector systems, or ones a public programme relies on across several facilities. A single private hospital's own software is out, and so is a commercial product sold to facilities one by one, unless a public body chose it for several.
- Blank means no source found, never "no". A missing row does not mean the country has no such system.
- What each sector leaves out is in its own section.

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

## Products

A lookup, not a dataset: a product joins it when a second country uses it, is corrected when a source contradicts it, and is not checked on a schedule. Its developer, country and licence are copied into each row by script.

## Collecting a country

1. All types together: one strategy or audit often covers several. Search the catalogue by function and by local system name, in the country's languages, then the web.
2. Best sources, in order: audits and contracts; ministry strategies and budgets; funder project papers; press; supplier pages.
3. For each system, search again for its successor, supplier, funder and latest news.
4. Read the record before using it, not only the matching passage. A claim goes in only if a cited source says it.
5. Never infer the owner from the user, nor the supplier from the product's developer.
6. Keep a checklist of every type: what was searched, what was found or not.<!-- internal --> It is `prep/sector-systems/{ISO3}-checklist.md`.<!-- /internal -->
7. Every quote taken as evidence is tested against its source by a script. A second reader opens the pages the script cannot, and settles whether the words support the claim.<!-- internal --> The script is `scripts/dataset-systems-quotes.py {ISO3}`; the second read comes before `--apply`.<!-- /internal -->

## Pieces

A **piece** is one system named in one held record, with whatever else that record says of it. A model finds them, and a script tests each quote against the record. A piece joins a row by country and name, and fills only blank cells, once the record has been opened again and the piece confirmed.<!-- internal --> The script is `scripts/system-pieces.py`; `lookups/system-aliases.csv` adds names a row does not carry. All pieces stay in `outputs/datasets/sector-systems/pieces-{sector}.csv`, so each filled cell keeps its own source. The quotes stay in `prep/`, since this repository is public.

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
<!-- /internal -->

## Public registers

*(R232, 31 December 2026.)* We checked what public registers of systems say, by country. **They add little.**<!-- internal --> The results are in `lookups/system-registers.csv`.<!-- /internal --> DHIS2's list names 47 of the 54 and OpenMRS's 35, without saying which system or sector. OpenMRS's list of version 3 sites names four national systems.<!-- internal --> GovTech asks for the names of finance, tax, payroll, customs and procurement systems, none in health: it is the seed for those sectors.<!-- /internal --> DPI Map covers identity, payments and data exchange only. OpenMRS's Atlas needs a login, and WHO's Digital Health Atlas did not answer.

<!-- internal -->
**Three countries cost US$9.70 at list price, US$3.20 each**: about US$1.75 for the collector, US$0.60 for the second reader and the rest for the session that ran them. The other 51 followed on 31 December 2026, each with a second read.
<!-- /internal -->

## A new row from pieces

Pieces do not make a row by themselves. Whoever collects the country groups its pieces by system, reads the records, and writes the row under the rules above. **A partial row is allowed**: name, country, type, status and one source, the rest blank.
