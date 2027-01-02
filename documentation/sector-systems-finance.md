---
type: design-note
reader: cc
title: sector-systems-finance.md — the system types for public finance
last_reviewed: 2027-01-02
status: published in the Sector systems table, 2 January 2027
---

# Sector systems: public finance types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. Sector value: `finance`, label "Public finance". It covers treasury, tax and customs.

**What belongs**: a public system whose main job is to plan, raise, spend, pay, account for or audit government money.

**One sector for public money, another for the financial system.** Treasury, tax and customs share ministries, revenue authorities, funders and suppliers, and their systems connect to one another. Central bank, payment and credit systems have other owners and users, and with them the list passes twenty types.

## The types

| system_type | function | Includes | Excludes |
|---|---|---|---|
| Budget preparation | Administration | Medium-term frameworks, budget drafting, programme budgets | The same work inside a financial management system |
| Financial management (IFMIS) | Payments and finance | Budget execution, commitments, accounting, treasury payments, the single account, reporting | One agency's own accounts package |
| Public investment and projects | Administration | Project banks, appraisal, tracking of public projects | One donor's own monitoring tool |
| Debt and aid management | Administration | Debt recording (DMFAS, Meridian), grants and aid databases | A published debt bulletin |
| Payroll and civil service | Workforce | Payroll, staff records, biometric staff checks, public service pensions | Teachers' and health workers' own systems, already in those sectors |
| Public procurement | Supplies | E-procurement, supplier registers, contract publication | A page that only posts tender notices |
| State assets and enterprises | Registers | Registers of state property, vehicles and holdings; oversight of state companies | Land registers |
| Audit and inspection | Regulation and inspection | Systems of supreme audit bodies, internal audit and finance inspectors | Audit reports; a module inside an IFMIS |
| Tax administration | Payments and finance | Taxpayer registration, filing, assessment, payment, arrears, taxpayer portals | Customs; local taxes |
| E-invoicing and fiscal devices | Regulation and inspection | Electronic invoices, fiscal tills, electronic tax stamps and excise marking | A private vendor's invoicing product |
| Customs | Regulation and inspection | Declarations, duty, risk, valuation, transit between customs bodies | Passenger border control |
| Trade single window and cargo tracking | Service delivery | One entry point for trade permits; electronic cargo seals and tracking notes | Port operators' own systems |
| Government receipts and payments | Payments and finance | Shared platforms for fees, fines and non-tax revenue; gateways serving many agencies | Cash transfers; commercial payment firms |
| Local government finance and revenue | Payments and finance | Council accounts, property tax, rates, market fees, permits as revenue | A national system that councils only use |

**Fourteen types.** No new shared function is needed.

## The tests

**An IFMIS absorbs its modules.** Budget, payroll, procurement and debt modules inside it are not rows. The IFMIS row lists a second type only where a source shows that module in use. A separately named system beside it is its own row.

**Taxpayer registration is a feature before it is a system.** The tax number normally lives in the tax system. A separately named register is its own row, typed `Tax administration`.

**Tax and customs on one platform** is one row with both types. Two systems under one revenue authority are two rows.

**ASYCUDA is a product.** The row is the country's system; `product` carries ASYCUDA. The same holds for SIGTAS, DMFAS and FreeBalance.

**A single window is what it does.** One for trade is here. One for starting a business or for citizens' services is not, unless its main job is collecting government money.

**States and counties.** A named state or county system is a row where that government has its own budget and taxes: Nigeria, Kenya, South Africa, Ethiopia, Somalia, Sudan. One row each, with a source.

## Out

- **The financial system, a later sector**: large-value and instant payments, national switches, securities depositories, stock exchanges, credit and collateral registers, bank and insurance supervision, financial intelligence units. About eight types.
- Social security and cash transfers: social protection.
- Business registers and licences: a business sector.
- Mining, oil and gas licences and their cadastres: a mining sector.
- Citizen service portals: general government.
- Open budget portals that only publish documents.

## Columns

No new column. Values to add:

- **`service_level`**: Ministry or agency; Revenue office; Border or port; Local government; Business or taxpayer.
- **`data_held`**: Budgets; Transactions and accounts; Staff and pay; Contracts and suppliers; Debt; Assets; Taxpayers; Invoices; Declarations and cargo; Audit findings.
- **`people_registered`**: taxpayers or staff on payroll. **`items_unit`**: Invoices; Customs declarations; Contracts; Devices.
- `sites_connected` counts ministries, agencies, councils or customs posts on the system.

## What is already held

Counted on 2 January 2027 by words in the title and summary of records that also suggest a system. The word lists are rough and the types overlap; places include regional codes, so a count can pass 54. They show where evidence is, not how many systems exist.

| Type | Records | Places |
|---|---|---|
| Customs | 671 | 60 |
| Financial management (IFMIS) | 593 | 59 |
| Public procurement | 388 | 56 |
| Tax administration | 358 | 53 |
| of which the taxpayer register, counted separately | 119 | 43 |
| E-invoicing and fiscal devices | 190 | 41 |
| Payroll and civil service | 179 | 49 |
| Trade single window and cargo tracking | 169 | 53 |
| Audit and inspection, with budget portals | 96 | 45 |
| Government receipts and payments | 89 | 21 |
| Local government finance and revenue | 71 | 31 |
| Budget preparation | 53 | 26 |
| Debt and aid management | 9 | 6 |
| State assets and enterprises | 4 | 4 |
| Public investment and projects | 2 | 2 |

About 2,600 distinct records, against 862 for agriculture. The financial system adds about 490, and only 31 fall in both, which supports the split.

Six maturity studies name systems: `customs` (54 countries), `taxadmin` (53), `revenuecollection` (51), `businesspayments` for procurement (50), `taxregister` (46), `coresystems` (45 in its core class). Names repeat under different spellings. **No study has asked about debt, assets, public investment or audit**: these need web searching in every country, and may prove thin.

## Before collecting

- **Seed**: the World Bank GovTech dataset names finance, tax, payroll, customs and procurement systems by country (`sector-systems.md`, *Public registers*). Take the names as leads, never the scores.
- **Build**: add `finance` to `system-types.csv`, the piece brief, `system-pieces.py` (its own word pattern, any record class) and the metadata values.
- **Pilot three countries**, one English, one French, one Portuguese or Arabic speaking: does each of the four thin types find a system? One that finds none in all three is folded: debt and public investment into `Financial management (IFMIS)`, assets and audit dropped.
- **Cost**: health ran at about US$3.20 a country at list price. Expect more here, with more types and far more held evidence.

## What was found

Collected and read a second time on 2 January 2027: 1,454 systems, 1,043 in use or rolling out. In use or rolling out: customs in 54 countries, an IFMIS in 53, payroll and tax in 52 each, debt in 51, procurement and single windows in 44 each, audit in 29, state assets in 27. Nigeria has 86 rows, most of them one state's. Of the 1,043, a source names the manager for 470, the supplier for 252, the product for 182 and the funder for 165; the World Bank is the funder named most.

**All fourteen types stay.** The fold test passed: debt, public investment, state assets and audit each had systems in the four test countries.

**No audit system was found in 13 countries**, most of them French-speaking, after a search of their own. Customs runs on ASYCUDA in two thirds of countries.

**What second readers took out.** Most often a manager inferred from a launch, a law or a user. Then a start year taken from a launch or contract, a publication date given as latest evidence, and high confidence resting on one source. Several systems called running were only launched or planned.

**What the held records added.** Haiku's pieces could fill 956 blank cells; 121 offers a second reader had already struck were dropped first. Six readers opened the records for the rest and 351 cells were filled. Filling before the join, from the final lists, kept struck values out.

**Left as it stands.** `In use` needs evidence from 2020, so a few Sudanese systems last seen before the war read `In use`, and their comments say so.

**For the next sector.** Give systems added late the same second read: 23 of 40 checks on the first twenty were wrong. Copy the sector's allowed values into the main table before any reader's trial run, or every check fails.

`prep/sector-systems-finance/` holds the briefs, each country's evidence, the readers' verdicts and the scripts.
