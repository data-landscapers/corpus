---
type: design-note
reader: cc
title: sector-systems-education.md — the system types for education
last_reviewed: 2027-01-01
status: published 31 December 2026; in the one sector systems table since 1 January 2027
---

# Sector systems: education types

Extends `sector-systems.md`, whose rules on rows, status, owner, pieces and collecting stand. This note settles what is different about education.<!-- internal --> Its rows sit in the one master with health's (`sector-systems.md` → *One table*).<!-- /internal -->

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

**Out**: learning platforms and digital content, online teaching, library systems, research data portals, dashboards that only display another system's data, exchanges between systems<!-- internal --> (the `educationexchange` study)<!-- /internal -->, national ID, and paper systems.

**Higher and technical education are levels, not types.** A higher education management system passes or fails the same test as a school one, and an annual university count is a census. `education_level` tells them apart.

## Four columns that are evidence for the type

Collected for education first; shared by every sector since the tables joined. Each is evidence for the type, so a reader can apply a stricter or looser test than ours.

| Column | Values |
|---|---|
| service_level | Pre-primary; Primary; Secondary; Technical and vocational; Higher |
| update_frequency | Once a year; Twice a year; Each term or quarter; Monthly or more often |
| data_held | Administration; Attendance; Learning outcomes; Pupil movement |
| record_level | Site totals; Named individuals |

A check then enforces the test: a running system typed EMIS needs `update_frequency` of Each term or quarter, or more often, and two values in `data_held`, each with a quote in the evidence file. `record_reach` stays for patient records only.

## What was found

**26 countries have an EMIS in use or rolling out; in 27 only a census was found, often one called an EMIS.** Kenya has neither: it keeps a register of pupils. Of the 26, 13 cover most or all of the schools the system is meant for.

- **Closest calls**: Eswatini (termly returns are shown, what they contain is not), South Sudan's SAMS (no sign of reports arriving after March 2026), Tunisia's Madrassati (few primary schools upload absences) and Tanzania's PReM (a pupil register that also holds results). Each row's `comments` give the doubt.
- **State systems**: Nigeria's EMIS rows are states'; the federal system is a census.
- **StatEduc is a census product**: it is in nine countries, and none of them passes on the strength of it.

<!-- internal -->
## Keeping it up

`system-pieces.py --sector education --nightly` reads new `dpi.mis` records about education, as for health (`DATASET-UPDATE.md` → *Sector systems*). It offers pieces and fills nothing until a session confirms them. Country drafts, evidence quotes and second readers' verdicts are in `prep/sector-systems-education/`, which is not in git.
<!-- /internal -->

## What this leaves alone

The maturity assessment's education indicator<!-- internal --> (`educationmis`)<!-- /internal --> places a country at stage 3 when the census is run through the ministry's information system. That ladder stands: it already separates a census (3) from learner records (4). The dataset will show which stage 3 countries have only a census.
