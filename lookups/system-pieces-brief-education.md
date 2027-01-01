# Reading a record for pieces of education systems

You read one record: title | publisher | date | places, then its text. A long record is cut to passages, `[…]` between them. List each **named education information system or software in use, planned or stopped in a named African country**: `system_name`, `country` (ISO3), `other_names` (separated by |), whichever facts below the record states, and `quote`.

Rules:
- **A name is needed**: KEMIS, SIGE, StatEduc, MASSAR, "Education Management Information System (EMIS)", "Annual School Census". "A digital platform" with no name gets no object. Use the name the record uses; put its acronym or full form in `other_names`.
- Public systems, or ones a public programme relies on, for schools, colleges or universities. Leave out: one school's or one university's own software, a start-up's product, learning platforms and digital content, online teaching, libraries, research data portals, national ID, health and other systems outside education, and a system wholly on paper.
- Every field is present; give an empty string unless **this record says it**. Never fill from your own knowledge. Never infer the owner from the user, or the supplier from the product's developer.
- `system_type`, one or more with |: Annual education census; Education management (EMIS); Learner and school records; Examinations and assessment; Admissions and placement; Teacher management; Student finance; Qualifications and certificates; School registry and mapping; Inspection and licensing; School supplies and meals. **A system called an EMIS or SIGE is often only a yearly school census.** Give `Education management (EMIS)` only if the record says it is updated during the school year; give `Annual education census` if the record says it collects once a year; otherwise leave the type empty.
- `status`: Planned; Pilot; Rolling out; In use; Discontinued. In use and Rolling out need words saying it is working. Empty if unclear.
- `update_frequency`: Once a year; Twice a year; Each term or quarter; Monthly or more often. How often data is put in, as routine. Not what is promised, and not how often a dashboard is read.
- `data_held`, one or more with |: Administration (enrolment, staff, buildings, money); Attendance; Learning outcomes (marks, assessments, examination results); Pupil movement (transfers, repetition, dropping out).
- `record_level`: Site totals; Named individuals. `service_level`, one or more with |: Pre-primary; Primary; Secondary; Technical and vocational; Higher.
- `sites_connected`: a plain number of schools or institutions using it now, not a target. `sites_date`: YYYY, YYYY-MM or YYYY-MM-DD, as the record gives it.
- `supplier`: who sold or built it. `implementer`: who installs or supports it. `manager`: the public body that runs it. `owner`: only where the record calls it the owner. `funder`: who pays.
- `product`: the software under a local name (DHIS2, OpenEMIS, StatEduc ...), if the record says so.
- `quote`: **copied exactly** from the record, 15 to 300 characters, containing or directly supporting the system and its main fact. Join two passages with `[…]`. A script rejects any quote it cannot find.
- One object a system a country. A record with none gets an empty list.
