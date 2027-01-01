---
type: design-note
reader: cc
title: sector-systems-identity.md — the system types for identity and civil registration
last_reviewed: 2027-01-01
status: design, proposed to Bill 1 January 2027; nothing collected, system-types.csv not yet changed
---

# Sector systems: identity and civil registration types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. Sector value: `identity`. On agreement the table below goes into `lookups/system-types.csv`.

**What belongs**: a public system whose main job is to record who a person is, prove it, or issue a document that depends on it.

## The types

| system_type | function | Includes | Excludes |
|---|---|---|---|
| Civil registration | Registers | Births, deaths, marriages, divorces; notification of births and deaths from health facilities; digitised registers and certificates | Health statistics on births and deaths |
| Population register | Individual records | One record for each resident of any age, kept current from births, deaths and moves | A register of adult card holders; a census; a social registry |
| National ID | Individual records | Enrolment, unique number, the ID database, card production and issue; residents' ID from the same system | A sector's own number |
| Biometric matching | Identity checks | A separately named fingerprint, face or iris matching system that serves more than one register or agency | Matching inside one system; police fingerprint systems |
| Authentication and digital ID | Identity checks | Online or offline identity checks for other bodies, eKYC, single sign-on, mobile ID, ID wallets | A service portal's own login; a bank's or start-up's product |
| Electronic signatures and certificates | Identity checks | National public key infrastructure, certification authorities, public signature services | Website certificates; the signing feature of one system |
| Passports and travel documents | Service delivery | Passport application, production and issue; consular cards; refugee travel documents | Checking passports at a border |
| Visas and residence permits | Service delivery | E-visas, travel authorisations, residence and work permits, foreigners' ID | Citizens' ID |
| Border control | Regulation and inspection | Entry and exit records, watch lists, e-gates, advance passenger data | Customs and cargo |
| Refugee and asylum registration | Individual records | Registration, status and ID of refugees, asylum seekers and stateless people, by a state or UNHCR | Aid distribution; lists of displaced people held for aid alone |
| Voter registration | Individual records | The electoral register, its biometric enrolment, and voter checks at polling stations | Vote counting and results |
| Driving licences and vehicles | Service delivery | Driving licences, vehicle registration, number plates | Traffic fines, road tolls and vehicle tax standing alone |
| SIM and bank customer registration | Individual records | A national or industry-wide register tying SIM cards or bank accounts to identified people | One operator's or bank's own customer records |

**Thirteen types.** `Identity checks` is a new shared function: proving that a person is who they claim to be. `Registers` widens from sites and qualifications to take civil registration.

## The tests

**Biometrics is a feature before it is a type.** Most ID, passport and voter systems match fingerprints. Inside one of them it is `Biometrics` in `data_held`, not a row or a second type, as learner registers are inside an EMIS. Only a matching system that stands apart and serves several is `Biometric matching`.

**National ID or population register.** Typed by what it does, never by its name.

1. It records people of all ages, children included.
2. It is updated from births and deaths as routine.

Both: `Population register`. Otherwise `National ID`. A single system that passes both and issues the ID takes `National ID|Population register`. In doubt, `National ID`, with `confidence` Low and the gap in `comments`.

**"Digital ID" names three things.** A chip card or an enrolment database is `National ID`; a means of proving identity to another body is `Authentication and digital ID`; an app that shows a picture of the card is neither, and goes in the card system's `description`.

**A card is not a system.** The row is the system that issues it; the card's name goes in `other_names`. One system issuing both ID cards and passports is one row with both types.

**Two systems or one.** Civil registration and ID run by one agency are two rows unless a source says they share one system. A link between them is not a merger.

## Out

- Tax numbers, social registries, pupil numbers, health insurance membership, payroll biometrics: each belongs to its own sector.
- Business registers and business, trade or professional licences: a business sector later. Health's and education's are already in theirs.
- Criminal records, police fingerprint systems, firearms licences, prisoner records: a justice and policing sector later.
- Land and address registers, data exchange platforms, general service portals.
- Private identity companies' products, unless a public body runs its service on one.

## Columns

No new column is needed for the types. Values to add:

- **`service_level`**: Local office; Health facility; National office; Abroad. Where people are registered or served.
- **`data_held`**: Personal details; Biometrics; Vital events; Documents issued; Crossings; Identity checks; Vehicles.
- **`record_level`**: Named individuals, nearly always.
- **`update_frequency`**: worth having for voter registers, which are often revised once an election; the present values lack `Less than once a year`.

**One shared pair is proposed: `people_registered` and `people_date`.** The fact readers will want is how many people a register holds, and `sites_connected` cannot say it. It suits learner registers and health insurance too, so it belongs to no one sector.

## What is already held

Distinct countries and names in the `systems.csv` files of 13 maturity studies, sorted by words in the name. Names repeat under different spellings and some are laws or cards, so these show where evidence is, not how many systems exist.

| Type | Countries | Names |
|---|---|---|
| National ID | 54 | 642 |
| Civil registration | 51 | 315 |
| Voter registration | 48 | 179 |
| Authentication and digital ID | 48 | 428 |
| Refugee and asylum registration | 38 | 91 |
| Electronic signatures and certificates | 33 | 132 |
| SIM and bank customer registration | 31 | 83 |
| Population register | 23 | 99 |
| Passports and travel documents | 16 | 26 |
| Visas and residence permits | 10 | 15 |
| Border control | 9 | 19 |
| Driving licences and vehicles | 4 | 4 |

Biometric matching is left out: nearly all the names matched were ID cards. No study has asked about the last four, so they need web searching in every country. The evidence store holds 6,587 records filed under `dpi.id`; by title or summary about 186 mention passports, 161 borders, 38 visas and permits, 38 driving licences and 62 vehicle registration.

**The nightly reader needs a different feed.** It takes `dpi.mis` records only, and ID records are filed under `dpi.id`: of 985 that mention national ID, 12 carry `dpi.mis`. `system-pieces.py` must take `dpi.id` for this sector.

## Order of work

1. Types agreed; the lookup, metadata values and function definition changed.
2. Five countries of differing kinds: Nigeria, Morocco, Rwanda, Benin, Angola. Types and cost reviewed on those.
3. The other 49, each with a second read; joined to the one table when all 54 are complete.
