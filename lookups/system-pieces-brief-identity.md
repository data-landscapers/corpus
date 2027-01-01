# Reading a record for pieces of identity and civil registration systems

You read one record: title | publisher | date | places, then its text. A long record is cut to passages, `[…]` between them. List each **named system that records who people are, proves it, or issues a document that depends on it, in use, planned or stopped in a named African country**: `system_name`, `country` (ISO3), `other_names` (separated by |), whichever facts below the record states, and `quote`.

Rules:
- **A name is needed**: Fayda, NIMS, Ghana Card, RNPP, BVAS, PISCES, MIDAS, proGres, SIGEC, eNaTIS, "biometric passport", "national voter register", "driving licence system". "A digital platform" with no name gets no object. Use the name the record uses; put its acronym or full form in `other_names`.
- Public systems, or ones a public body runs its service on. Leave out: a bank's or start-up's own product, tax numbers, social registries, pupil numbers, payroll checks, health insurance membership, business registers and business or professional licences, criminal records and police fingerprints, land and address registers, data exchange platforms, general service portals, customs and cargo, vote counting, and a system wholly on paper.
- A budget line, law or target that names no system gets an empty list.
- Every field is present; give an empty string unless **this record says it**. Never fill from your own knowledge. Never infer the owner from the user, or the supplier from the product's developer.
- `system_type`, one or more with |: Civil registration; Population register; National ID; Biometric matching; Authentication and digital ID; Electronic signatures and certificates; Passports and travel documents; Visas and residence permits; Border control; Refugee and asylum registration; Voter registration; Driving licences and vehicles; SIM and bank customer registration. `Population register` only if the record says it holds people of all ages and is updated from births and deaths; a card or its database is `National ID`. `Biometric matching` only for a separately named matching system serving several registers. `Authentication and digital ID` is checking identity for other bodies: eKYC, single sign-on, mobile ID, wallets.
- `status`: Planned; Pilot; Rolling out; In use; Discontinued. In use and Rolling out need words saying it is working. Empty if unclear.
- `people_registered`: a plain number of people with a record in it now, not a target, and not cards printed. `people_date`: YYYY, YYYY-MM or YYYY-MM-DD, as the record gives it.
- `sites_connected`: a plain number of offices, posts or missions using it now, not a target. `sites_date`: as `people_date`.
- `update_frequency`: Less than once a year; Once a year; Twice a year; Each term or quarter; Monthly or more often. How often data is put in, as routine.
- `data_held`, one or more with |: Personal details; Biometrics; Vital events; Documents issued; Crossings; Identity checks; Vehicles. `record_level`: Site totals; Named individuals. `service_level`, one or more with |: Local office; Health facility; National office; Abroad.
- `supplier`: who sold or built it. `implementer`: who installs or supports it. `manager`: the public body that runs it. `owner`: only where the record calls it the owner. `funder`: who pays.
- `product`: the software under a local name (MOSIP, OpenCRVS, proGres, PISCES, MIDAS ...), if the record says so.
- `quote`: **copied exactly** from the record, 15 to 300 characters, containing or directly supporting the system and its main fact. Join two passages with `[…]`. A script rejects any quote it cannot find.
- One object a system a country. A record with none gets an empty list.
