---
type: design-note
reader: cc
title: sector-systems-education.md — the system types for education
last_reviewed: 2026-12-31
status: design, scoped 31 December 2026; waits for Bill's agreement to the types, nothing collected
---

# Sector systems: education types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. This note settles what is different about education. Nothing here is in `lookups/system-types.csv` yet: `system-pieces.py` accepts any type in that file, so education rows there would let health records be filed under them.

## An EMIS is not a census

**Many systems called an EMIS are an annual school census** *(Bill, 2026-12-31)*. The type records what a system does, never what it is called.

A system is `Education management (EMIS)` only if a source shows both:

1. **Regular**: schools, or offices on their behalf, update it during the school year as routine, at least once a term.
2. **Broad**: it holds at least two of these four:
   - administration: enrolment, staff, buildings, money
   - attendance, of pupils or teachers
   - learning outcomes: marks, assessments, examination results
   - pupil movement: transfers, repetition, dropping out

Anything else is typed by what it does: a yearly count is `Annual education census`, a pupil register or attendance tool standing alone is `Learner and school records`.

- **Not evidence of regular updating**: the name, being online, dashboards that are read daily, tablets for the census, or a claim of "real-time data" about a system not yet running.
- **What shows regular updating without the word "termly"**: a ministry's standing instruction to schools to update a running system during the year (say in `comments` that it is the requirement, and any source on compliance), or schools recording admissions, transfers, attendance or marks in it as they happen.
- **What it was built for does not matter, meals apart**: Cameroon's SchoolMap, built to take fees, passes. A school meals tool counts pupils to plan food and stays `School supplies and meals`.
- **Two counts a year of enrolment alone are a census.** So is a termly return of enrolment alone; `update_frequency` records the difference.
- **An EMIS that also carries the census** takes both types, EMIS first.
- **In doubt, census.** Where a running system is called an EMIS and no source shows how often it is updated, it is `Annual education census` if it produces the yearbook, with `confidence` Low and the gap stated in `comments`. If it produces no yearbook and holds named pupils, it is `Learner and school records`.
- **A planned system** is typed by what its contract or project paper says it will hold and how often. Where no source says, a planned system called an EMIS keeps that type at `confidence` Low, with the gap in `comments`: planned systems are in no country count. The census it is to replace keeps its own row.

### The test against evidence held

From facts already in the `educationmis` and `educationexchange` studies; the records were not reopened, so these show that the test divides the cases and are not rulings.

| Country | System | Fact held | Type |
|---|---|---|---|
| NAM | EMIS | Two collections a year, the Fifteenth School Day Report and the Annual Education Census | Census |
| TCD | SIGE | Yearbook produced annually | Census |
| MWI | EMIS | Statistics report is a product of the Annual School Census | Census |
| TGO | StatEduc with DHIS2 | Annual census, with dashboards on it | Census |
| SLE | EMIS | Census reports; attendance, teachers and results kept in separate systems; a hub is being built to join them | Census; the hub, by its specification |
| GMB | EMIS on DHIS2 | Daily attendance reporting, learner records, census | EMIS and census |
| RWA | SDMS | Enrolment and attendance for each pupil | EMIS |
| ZAF | LURITS | Named learners linked across years; frequency not shown | Open: EMIS if updated each term, with SA-SAMS, which feeds it |
| KEN | KEMIS | Consolidates learner records and checks them against examination databases; attendance, marks, transfers and frequency not shown | Learner and school records |
| UGA | EMIS | The ministry sets update deadlines each term; named learners, staff and transfers | EMIS and census |
| SWZ | EMIS on DHIS2 | A termly reporting tool; what it covers is not shown | Open |

## The types

| system_type | Includes | Excludes |
|---|---|---|
| Annual education census | A yearly count of schools, pupils and staff, and the statistics compiled from it, whatever it is called. StatEduc is usually this | Anything updated through the year that passes the EMIS test |
| Education management (EMIS) | Regular and broad, by the test above, at any level of education | A census called an EMIS; one school's own software |
| Learner and school records | A separately named system that does part of an EMIS's work and fails its test: a register giving pupils permanent numbers, an attendance tool, software a public body chose for many schools to run themselves, tracking of graduates | The same functions inside an EMIS, which get no row; a product sold to schools one by one |
| Examinations and assessment | Candidate registration, marking, results, national learning assessments | A page that only displays results |
| Admissions and placement | Applying for and allocating places in schools, colleges and universities | One university's own admissions |
| Teacher management | Registration, posting, training or payroll of teachers | General civil service payroll |
| Student finance | Scholarships, bursaries, loans, grants paid by pupil numbers, and school fees paid through a public platform | General treasury systems |
| Qualifications and certificates | Registers of qualifications; checking a certificate is genuine | Examination results before a certificate is issued |
| School registry and mapping | Maintained official list of schools with codes or map positions; tracking of school buildings and their construction | A PDF list; a one-off survey |
| Inspection and licensing | Inspection, quality checks, registering and licensing schools | Teacher licensing: Teacher management |
| School supplies and meals | Textbooks, equipment, school feeding | One donor's own stock system |

**Eleven types, against twelve in health.** Learner registers, school administration and attendance were three types in the first draft. They are regular features of an EMIS *(Bill, 2026-12-31)*, so inside one they are recorded in `data_held` and `record_level`, not as rows or second types. The one type kept for them is for countries where such a system stands alone, as a pupil number can without any EMIS behind it. If it later grows to pass the test, its type changes to EMIS.

**Out**: learning platforms and digital content, online teaching, library systems, research data portals, dashboards that only display another system's data, exchanges between systems (the `educationexchange` study), national ID, and paper systems.

**Higher and technical education are levels, not types.** A higher education management system passes or fails the same test as a school one, and an annual university count is a census. `education_level` tells them apart.

## Four new columns

Blank for health. Each is evidence for the type, so a reader can apply a stricter or looser test than ours.

| Column | Values |
|---|---|
| education_level | Pre-primary; Primary; Secondary; Technical and vocational; Higher |
| update_frequency | Once a year; Twice a year; Each term; Monthly or more often |
| data_held | Administration; Attendance; Learning outcomes; Pupil movement |
| record_level | School totals; Named individuals |

`dataset-systems.py` then enforces the test: a running system typed EMIS needs `update_frequency` of Each term or more often and two values in `data_held`, each with a quote in the evidence file. `record_reach` stays for patient records only.

## Size

Held `dpi.mis` records whose title or summary is about education: **854**, against 1,836 for health. Of these, 557 name an EMIS or SIGE, and every one of the 54 countries has at least three. Words suggesting regular updating appear in 371, attendance in 240, a school census in 233. These are word counts, not readings: a record saying "real-time" may be announcing a plan.

**Cost, scaled from health**: about US$0.30 for Haiku to read the 854, and about US$3.20 a country at list price to collect and second-read, so about US$175 for the 54. Education has fewer held records, so more may fall to web search.

## Order of work

1. Bill agrees the types and the test.
2. `system-pieces.py` takes a sector: its own candidate pattern, brief, types and holding file. Education types join `lookups/system-types.csv` in the same commit.
3. Columns and the EMIS check go into the metadata and `dataset-systems.py`. The published health file does not gain blank columns until education joins it.
4. `lookups/system-products.csv` gains StatEduc and OpenEMIS. DHIS2 is there already.
5. Haiku reads the 854 for pieces.
6. **Five countries first**: GMB, KEN, NAM, SLE and UGA, which between them test every edge above. Then the types are fixed.
7. The other 49, then publish all 54 (R204).

## What this leaves alone

The `educationmis` maturity study places a country at stage 3 when the census is run through the ministry's information system. That ladder stands: it already separates a census (3) from learner records (4). The dataset will show which stage 3 countries have only a census.
