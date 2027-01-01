---
type: design-note
reader: cc
title: sector-systems-agriculture.md — the system types for agriculture and land
last_reviewed: 2027-01-01
status: design — types proposed 1 January 2027; nothing collected
---

# Sector systems: agriculture and land types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. It takes in fisheries and irrigation.<!-- internal --> Sector value: `agriculture`, label "Agriculture and land". It spans two spending sectors in `lookups/finance-sectors.csv`: `agriculture` (04.2) and the lands part of `housing` (06).<!-- /internal -->

**What belongs**: a public system whose main job is to record land and the rights to it, or to support, count, trace or regulate farming, livestock and fishing.

**One sector, not two.** One ministry often holds both, and farmer registers increasingly carry plots. `system_type` keeps them apart, and the charts page can show the land types and the farming types as two groups.

## The types

| system_type | function | Includes | Excludes |
|---|---|---|---|
| Land registration | Registers | Titles, deeds, leases, customary and occupancy certificates, mortgages on land; urban and rural | A mass titling campaign with no system behind it |
| Cadastre and parcel mapping | Registers | Parcel boundaries, parcel numbers, survey plans | Mining cadastres; general base maps and geoportals |
| State land and allocation | Administration | Applying for, allocating and leasing public land; ground rent | Property tax |
| Land use and soil | Statistics | Maintained national land use plans, soil and land cover information | Building permits; a one-off map |
| Farmer registry | Individual records | Farmers, holdings, herders and producer groups; farmer cards | One project's list of beneficiaries; a census |
| Input subsidies and distribution | Supplies | Electronic vouchers, subsidised seed and fertiliser, state machinery hire | General cash transfers |
| Agricultural statistics | Statistics | Routine production and food stock reporting, maintained agricultural databases | A census or survey as an event |
| Markets and warehouse receipts | Service delivery | Price information, commodity exchanges, warehouse receipts run or chosen by a public body | Private marketplaces |
| Crop and food security monitoring | Surveillance and alerts | Crop condition, drought, pest, locust and food security alerts | A global product nobody in government is shown to use; general weather forecasting |
| Animal health | Surveillance and alerts | Disease reports, veterinary laboratories, vaccination | One Health platforms run by health, already in that sector |
| Livestock identification | Registers | Tags, brands, animal passports, movement permits | A private herd tool |
| Produce traceability | Regulation and inspection | Tracing cocoa, coffee, cotton, food and the like from plot to export, including for the EU deforestation rule | One exporter's own system; timber |
| Plant health and farm inputs control | Regulation and inspection | Plant health certificates (ePhyto), seed certification, pesticide and fertiliser licensing, licensing of crop traders and exporters by an agricultural regulator | A trade single window that only passes the certificate on |
| Extension and advice | Service delivery | Advice to farmers and tools for extension officers, run or chosen by a public body | Start-ups' and NGOs' own apps |
| Farm credit and insurance | Payments and finance | Public credit and insurance schemes' own systems | A bank's or insurer's product |
| Fisheries | Regulation and inspection | Vessel registers and licences, vessel monitoring, catch and landing records | Ship registers in general |
| Irrigation | Administration | Scheme management, water allocation and water users' fees | Water supply; national hydrology |

**Seventeen types**, against thirteen for identity: land has four. No new shared function is needed.

## The tests

**An agricultural MIS is not a type.** KIAMIS, ZIAMIS and NAMIS are named as management information systems and do two or three of these jobs. Type each by what a source shows in use: usually `Farmer registry|Input subsidies and distribution`. Same lesson as the EMIS. A system called an MIS that only compiles figures is `Agricultural statistics`.

**Registry or list.** A farmer registry is meant to last beyond one season or project and to serve more than one programme. Otherwise it is a list inside the project's own system: no row, or `Input subsidies and distribution` if the project runs the public subsidy.

**Registration or cadastre.** Registration holds who has the right; the cadastre holds where the parcel is. One system doing both is one row, `Land registration|Cadastre and parcel mapping`, and a source must show both in use. Two agencies with two systems are two rows, linked or not.

**Scanning is not a system.** Digitised paper is a row only if staff register or search land in the result. A scanning project under way is `Planned` or `Rolling out`, by the usual status rule.

**A project is not a system.** Land and agriculture come as large donor projects. The row is the system the project pays for; the project goes in `funder` and `comments`.

**Satellite work.** Research maps, prototypes and training workshops are out. A monitoring system needs a ministry or agency shown to be issuing something from it regularly.

**States and provinces.** Where land is a state power, a state's system is a row: Nigeria's states above all, and Ethiopia's regions. One row for each named state system with a source, with the state in `system_name`. A city's own land system is a row only where the city is the land authority.

**One product in many countries.** FAO, AU-IBAR, and the plant health secretariat (IPPC) supply the same tools to many: ARIS, IDEA, the generic ePhyto system. Each national use is a row, `product` carries the tool, and being on a supplier's list shows registration, not use.

## Out

- **Forestry and timber**: a later environment sector.
- **Mining cadastres**: a mining sector later.
- **Building permits, property tax, addresses, water supply**: housing, tax and local government later.
- **National spatial data platforms and geoportals**: general infrastructure, not a sector's.
- **Private agritech**, unless a public body runs its service on it.

## Columns

No column belongs to one sector, so these are values added and one shared set.

- **`service_level`**: Farm or community; Local office; National office; Border or port; Market or warehouse.
- **`data_held`**: Land rights; Parcels; Farmers; Animals; Vessels; Crops and production; Inputs; Prices; Disease and pest reports; Certificates and licences; Payments.
- **`record_level`** gains `Individual items`: parcels, animals, vessels. Identity's vehicle registers fit it too.
- **`people_registered`**: farmers, for farmer registries. Never a count of parcels.
- **One shared set added: `items_registered`, `items_unit`, `items_date`.** How many titles, parcels, animals or vessels a system holds is the fact readers will want, and no present column can say it. It suits vehicles and school or clinic registers later, so it belongs to no one sector.<!-- internal --> The page shows it in the row's detail, so page weight is little affected.<!-- /internal -->

## What is already held

Counted on 1 January 2027 by words in the title and summary of the records we hold, kept only where the text also suggests a system. The word lists are rough, so these show where evidence is, not how many systems exist.

| Type | Records | Countries |
|---|---|---|
| Land registration, and cadastre | 564 | 54 |
| Livestock and animal health | 48 | 26 |
| Crop and food security monitoring | 46 | 30 |
| Farmer registry | 41 | 25 |
| Fisheries | 38 | 21 |
| State land and allocation | 35 | 23 |
| Input subsidies and distribution | 26 | 15 |
| Agricultural statistics | 23 | 15 |
| Irrigation | 21 | 9 |
| Extension and advice | 16 | 11 |
| Produce traceability | 14 | 8 |
| Markets and warehouse receipts | 12 | 9 |
| Plant health and farm inputs control | 12 | 9 |
| Farm credit and insurance | 11 | 11 |
| Land use and soil | 11 | 9 |

862 records in all. **Land is two thirds of it.** Two maturity studies on land<!-- internal --> (`landregister`, `landadmin`)<!-- /internal --> also hold 335 system names across all 54 countries, with repeats, and some are mining or permit systems. The study of satellite data in farming<!-- internal --> (`agrisatellite`)<!-- /internal --> holds 362 names, mostly satellites and research products that fail the test above.

**No study has asked about farmers, subsidies, livestock, fisheries or plant health**, so every country needs web searching for each.

<!-- internal -->
**The nightly reader needs its own feed.** Only 142 of the 862 carry `dpi.mis`; land is filed under `dpi.registry`. `system-pieces.py --sector agriculture` should take any record whose title or summary is about the sector, whatever its class, with a word list stricter than identity's on "land" and "food".
<!-- /internal -->

## Outside lists to start from

Found by search on 1 January 2027; none yet read in full.

- **ePhyto**: the IPPC publishes who is exchanging certificates. Its updates name Angola, Somalia and Ethiopia as live, and Liberia, Sierra Leone, Botswana, Malawi, Mauritius, Namibia and Zimbabwe as preparing (September 2026).
- **Land**: World Bank working paper 11100 (April 2025), a survey of registries with 25 African answers. It finds five African countries with a digital registry of national scope.
- **Farming**: FAO and ITU, *Status of digital agriculture in 47 sub-Saharan African countries* (2022); FAO on farmer registries in North Africa (2025).

<!-- internal -->
## Order of work

1. Add the types to `lookups/system-types.csv`, and a copy of the metadata with the new values to `outputs/datasets/sector-systems-agriculture/`.
2. Add the sector to `system-pieces.py` with its brief; read the held records with Haiku.
3. Write the collector's brief from identity's, naming the errors its second readers found most: an owner or manager inferred from a launch or law, a contract year given as a start year, a publication date given as latest evidence.
4. **Collect four countries first**: Kenya, Nigeria, Senegal and Lesotho. They test a full set, state systems, a French civil law land register and a small country. Settle the types on what they show.
5. Collect the other 50, each with a second read, every agent in its own folder.
6. Join, by `sector-systems.md` → *One table*. Then open the offers.
<!-- /internal -->
