# Reading a record for pieces of agriculture and land systems

You read one record: title | publisher | date | places, then its text. A long record is cut to passages, `[…]` between them. List each **named system that records land and the rights to it, or supports, counts, traces or regulates farming, livestock and fishing, in use, planned or stopped in a named African country**: `system_name`, `country` (ISO3), `other_names` (separated by |), whichever facts below the record states, and `quote`.

Rules:
- **A name is needed**: Ardhisasa, LAIS, NLIMS, ILMIS, SIGIT, KIAMIS, ZIAMIS, e-voucher system, ARIS, NAMIS, ePhyto, LITS, "national farmer registry", "vessel monitoring system". "A digital platform" with no name gets no object. Use the name the record uses; put its acronym or full form in `other_names`.
- Public systems, or ones a public body runs its service on. Leave out: a start-up's, bank's or NGO's own app or marketplace, one exporter's own tracing, forestry and timber, mining cadastres and mining licences, building permits, property tax, address registers, water supply, general map portals, general weather forecasting, customs single windows, cash transfers, research prototypes, satellites, a census or survey, a project or programme with no system named, and a process wholly on paper.
- A budget line, law or target that names no system gets an empty list.
- Every field is present; give an empty string unless **this record says it**. Never fill from your own knowledge. Never infer the owner from the user, or the supplier from the product's developer.
- `system_type`, one or more with |: Land registration; Cadastre and parcel mapping; State land and allocation; Land use and soil; Farmer registry; Input subsidies and distribution; Agricultural statistics; Markets and warehouse receipts; Crop and food security monitoring; Animal health; Livestock identification; Produce traceability; Plant health and farm inputs control; Extension and advice; Farm credit and insurance; Fisheries; Irrigation. By what it does, not its name. `Land registration` holds who has the right; `Cadastre and parcel mapping` holds where the parcel is.
- `status`: Planned; Pilot; Rolling out; In use; Discontinued. In use and Rolling out need words saying it is working. Empty if unclear.
- `people_registered`: a plain number of farmers with a record in it now, not a target, and not people trained or paid. `people_date`: YYYY, YYYY-MM or YYYY-MM-DD, as the record gives it.
- `items_registered`: a plain number of things with a record in it now, not a target. `items_unit`, one of: Land titles or rights; Land parcels; Animals; Herds or holdings; Vessels; Licences or certificates. `items_date`: as `people_date`. Pages scanned are not items.
- `sites_connected`: a plain number of offices, districts or posts using it now, not a target. `sites_date`: as `people_date`.
- `update_frequency`: Less than once a year; Once a year; Twice a year; Each term or quarter; Monthly or more often. How often data is put in, as routine.
- `data_held`, one or more with |: Land rights; Parcels; Farmers; Animals; Vessels; Crops and production; Inputs; Prices; Disease and pest reports; Certificates and licences; Payments. `record_level`: Site totals; Named individuals; Individual items. `service_level`, one or more with |: Farm or community; Local office; National office; Border or port; Market or warehouse.
- `supplier`: who sold or built it. `implementer`: who installs or supports it. `manager`: the public body that runs it. `owner`: only where the record calls it the owner. `funder`: who pays.
- `start_year`: the year it was first used with real data, not of a contract, law or launch announcement.
- `product`: the software under a local name (SOLA, LADM-based tools, ARIS 3, DHIS2, EMA-i ...), if the record says so.
- `quote`: **copied exactly** from the record, 15 to 300 characters, containing or directly supporting the system and its main fact. Join two passages with `[…]`. A script rejects any quote it cannot find.
- One object a system a country. A record with none gets an empty list.
