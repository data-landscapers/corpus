---
type: design-note
reader: cc
title: sector-systems-health.md — the system types for health
last_reviewed: 2027-01-01
status: 926 rows in all 54 countries; published 31 December 2026, in the one sector systems table since 1 January 2027
---

# Sector systems: health types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. <!-- internal -->The table below is in `lookups/system-types.csv`, and health was the first sector collected.<!-- /internal -->

**What belongs**: a public system whose main job is to manage health services: counting what they do, keeping their records, or running their staff, supplies, laboratories, regulation and insurance.

## The types

| system_type | function | Includes | Excludes |
|---|---|---|---|
| Routine health statistics | Statistics | Totals reported by facilities and compiled nationally | Records of individual patients |
| Patient records | Individual records | The clinical record of an individual patient | Systems whose main job is running a hospital |
| Hospital administration | Administration | Admissions, beds, billing, appointments, stock inside a hospital | National supply chain |
| Community health | Service delivery | Tools used by community health workers, and the reporting from them | Facility reporting |
| Disease surveillance | Surveillance and alerts | Case and outbreak alerts and notifications | Routine monthly totals |
| Health workforce | Workforce | Registers, posting, training or payroll of health staff | General civil service payroll |
| Supply chain and logistics | Supplies | Ordering, stock and delivery of medicines between levels | Stock inside one hospital |
| Medicines regulation | Regulation and inspection | Product registration, licensing, inspection, safety reports | Supply chain |
| Laboratory | Service delivery | Samples, tests and results | Laboratories outside health |
| Facility registry | Registers | A maintained official list of facilities with unique codes | A PDF list |
| Health insurance and claims | Payments and finance | Membership, claims and payment | Billing inside one hospital |
| Disease programme case management | Individual records | Named patients followed by one programme, such as HIV or tuberculosis | Programme totals |

**Twelve types.** <!-- internal -->`who_code` in the lookup maps each to the World Health Organization's classification of digital health interventions, second edition. The mapping is ours.<!-- /internal -->

## The tests

**By what it does, not by product.** DHIS2 is software, not a type. It usually runs routine statistics, and the same software can run surveillance, logistics or case management. Each separately named system built on it is a row, typed by its own job.

**Patient records or hospital administration.** Many hospital systems do both.

1. Clinical record is the main job: `Patient records`.
2. Running the hospital is the main job: `Hospital administration`.
3. Both, and other facilities can open the records in practice: `Patient records|Hospital administration`.
4. Both, but records stay inside each hospital: `Hospital administration`, and `description` says it holds patient records.

**Patient records or one programme's patients.** A system that follows named patients for one disease is `Disease programme case management`, however many facilities use it.

**Statistics or surveillance.** Totals sent in on a monthly timetable are `Routine health statistics`. Alerts and notifications of cases or outbreaks as they arise are `Disease surveillance`.

## Out

- Births and deaths notification: in identity, under civil registration.
- Immunisation registries, health information exchanges, blood banks and equipment maintenance *(Bill, 2026-12-21)*.
- Telemedicine and other tools that deliver care: they are not management systems.

## Columns

- **`record_reach`**, where a patient's record can be opened, is collected for patient records only: One facility; Same network or programme; Any connected facility; Nationwide. It needs a source saying records are shared in practice; plans do not count.
- **`service_level`**: Community; Clinic; Hospital.
- **`data_held`**: Service counts; Case reports; Clinical records; Stock; Staff; Facilities; Insurance members; Payments; Licences.
- **`update_frequency`** and **`record_level`** are shared with the other sectors. At least one of these last four is filled for 729 of the 926 rows; a blank means the sources we hold do not say.

<!-- internal -->
**The four shared fields, 1 January 2027**: read from the rows' held sources only, 1,238 cells in 729 rows. Eight Sonnet readers, about 2.1M tokens, and one second reader who refused 20 of 1,261 quotes. Quotes are in `prep/sector-systems/{ISO3}-shared-evidence.csv`, the brief in `BRIEF-3.md` there.
<!-- /internal -->

## What was found

Collected by 31 December 2026: 926 systems, 657 of them in use or rolling out.

| Type | Countries with one in use or rolling out |
|---|---|
| Routine health statistics | 52 |
| Supply chain and logistics | 49 |
| Disease surveillance | 45 |
| Medicines regulation | 36 |
| Patient records | 36 |
| Disease programme case management | 36 |
| Laboratory | 34 |
| Health workforce | 33 |
| Health insurance and claims | 32 |
| Community health | 26 |
| Hospital administration | 26 |
| Facility registry | 24 |

- **DHIS2 is nearly everywhere**: 53 of the 54 countries have at least one system in use or rolling out that is built on it.
- **Sharing of patient records is rarely shown.** Of 66 patient record systems in use or rolling out, a source says how far records can be opened for nine.
- **Who is behind a system is often unstated.** Of the 657, a source names a funder for 260, a supplier for 125 and an owner for 31.
