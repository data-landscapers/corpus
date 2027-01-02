Governments run public services with the help of information systems: software that counts patients, registers births, records who owns land or pays out a scholarship. The [Sector systems](../../datasets/sector-systems/) dataset lists these systems country by country, and says what each does, whether it is in use, and who is behind it. This page explains how to read it.

## What is listed

Each row is one system in one country. To be listed, a system must be run by a public body, or be one that a public programme relies on in several places. Software that a single private hospital, school or company bought for itself is left out.

- **A system is not a product.** The same software can do different jobs. DHIS2, for example, may collect health statistics in one system and track disease outbreaks in another. If the two have separate names and jobs, they are two rows.
- **A system is not a project.** A donor project may pay for a system, but the row is the system. The project is mentioned with the funder.
- **A system is not a document.** An ID card or a land title is not a row; the system that issues it is.
- **Each system appears once**, under the sector it mainly serves, even if others use it too.

## How systems are classified

Every system has a **type**, which says what it does in the terms of its own sector, such as *Patient records* or *Land registration*. The types are listed by sector below. A system doing two jobs can have two types.

Every system also has a **function**, which uses the same words for all sectors, such as *Statistics*, *Registers* or *Payments and finance*. Use it to compare one sector with another.

We classify a system by what the evidence shows it doing, whatever its name or its supplier says.

## What the status means

| Status | Meaning |
|---|---|
| Planned | Announced, ordered or being built, but not yet shown working with real data |
| Pilot | On trial, however many places are taking part |
| Rolling out | Working with real data, and still being extended to more places |
| In use | Working with real data |
| Unconfirmed | It ran once, but we found nothing from 2020 or later showing that it still does |
| Discontinued | A source says it has stopped |

*Rolling out* and *In use* both need evidence from 2020 or later. When we count the countries that have a type of system, we count these two together and show pilots separately.

**Latest evidence** is the date the facts refer to, which can be earlier than the date they were published. A 2022 report using 2020 figures is dated 2020.

## Who is behind a system

These columns are filled only where a source says so. We do not guess one from another.

- **Owner**: has the legal or stated right to the system. Using it, paying for it or launching it is not owning it.
- **Manager**: runs it from day to day.
- **Supplier**: was contracted to provide or build it.
- **Developer**: makes the software product it is built on, and may have had no part in the country's system.
- **Implementer**: installs it and trains the people who use it.
- **Funder**: pays for it.

## Gaps and doubts

**A blank means we found no source.** It does not mean "no". In the same way, if a country has no row for a type of system, we did not find one; it may still exist.

**Confidence** says how well each row is supported. *High* means at least two independent sources, one of them recent. *Low* means a single source, or only the supplier's word. *Medium* is anything between. Doubts and conflicting figures are explained in the row's comments.

## Where the information comes from

We search our own [catalogue](../../catalogue/) and the web for every type of system in every country, in the languages used there. We prefer audits and contracts, then government strategies and budgets, funders' project papers, the press, and last of all suppliers' own pages.

Every row lists its sources, so you can check it. Quotations taken as evidence are tested against the source, and a second reader checks that they support what the row says. Much of this work is done by AI models under written rules; [Quality assurance](../quality-assurance/) explains the checks.

## Health

Systems whose main job is managing health services. Tools that deliver care, such as telemedicine, are left out. Notification of births and deaths is under identity.

| Type | What it covers |
|---|---|
| Routine health statistics | Regular totals reported by clinics and hospitals and added up nationally |
| Patient records | The medical records of individual patients |
| Hospital administration | Admissions, beds, appointments, billing and stock inside a hospital |
| Community health | Tools used by community health workers, and their reports |
| Disease surveillance | Alerts and notifications of cases and outbreaks as they happen |
| Health workforce | Registers, posting, training and pay of health staff |
| Supply chain and logistics | Ordering, storing and delivering medicines and supplies |
| Medicines regulation | Approving and licensing medicines, inspections and safety reports |
| Laboratory | Samples, tests and results |
| Facility registry | The official list of health facilities, each with its own code |
| Health insurance and claims | Membership, claims and payments |
| Disease programme case management | Named patients followed by one programme, such as HIV or tuberculosis |

**Patient records or hospital administration?** Many hospital systems do both. We list one as both only where other facilities can open the patient's record. If records stay inside each hospital, it is *Hospital administration*.

## Education

Systems that manage schools, colleges and universities. Learning platforms, online teaching and library systems are left out.

| Type | What it covers |
|---|---|
| Annual education census | A yearly count of schools, pupils and staff, and the statistics made from it |
| Education management (EMIS) | A system updated through the school year and covering several sides of school life |
| Learner and school records | A separate register of pupils, attendance tool or school administration system that does only part of an EMIS's work |
| Examinations and assessment | Registering candidates, marking, results and national learning assessments |
| Admissions and placement | Applying for and allocating places in schools, colleges and universities |
| Teacher management | Registration, posting, training and pay of teachers |
| Student finance | Scholarships, loans, grants and school fees paid through a public platform |
| Qualifications and certificates | Registers of qualifications, and checks that a certificate is genuine |
| School registry and mapping | The official list of schools, with codes or map positions, and tracking of school buildings |
| Inspection and licensing | Inspecting, registering and licensing schools |
| School supplies and meals | Textbooks, equipment and school feeding |

**When is an EMIS an EMIS?** Many systems called an education management information system, or EMIS, are really a school census held once a year. We use the type *Education management (EMIS)* only where sources show both of these:

1. It is updated during the school year, at least once a term.
2. It holds at least two of these: administration (enrolment, staff, buildings, money); attendance; learning outcomes, such as marks and examination results; and pupils' movement, such as transfers and dropping out.

If a running system does not meet both, we classify it by what it does, usually as a census. A planned system is classified by what its plans say it will do.

## Identity and civil registration

Systems that record who a person is, prove it, or issue a document that depends on it. Tax numbers, pupil numbers and insurance membership belong to their own sectors. Police and criminal records are left out.

| Type | What it covers |
|---|---|
| Civil registration | Births, deaths, marriages and divorces |
| Population register | One record for every resident of any age, kept up to date from births and deaths |
| National ID | Enrolling people, giving them a number and issuing ID cards |
| Biometric matching | A separate system matching fingerprints, faces or irises for several registers or agencies |
| Authentication and digital ID | Ways for other organisations to check who someone is, including mobile ID and single sign-on |
| Electronic signatures and certificates | National services that let people sign documents electronically |
| Passports and travel documents | Applying for, producing and issuing passports and other travel documents |
| Visas and residence permits | Electronic visas, residence and work permits, and ID for foreigners |
| Border control | Records of entry and exit, watch lists, electronic gates and advance passenger data |
| Refugee and asylum registration | Registration, status and ID of refugees, asylum seekers and stateless people |
| Voter registration | The electoral register, and checks on voters at polling stations |
| Driving licences and vehicles | Driving licences, vehicle registration and number plates |
| SIM and bank customer registration | National or industry-wide registers linking SIM cards or bank accounts to identified people |

**National ID or population register?** A population register includes children and is routinely updated from births and deaths. If a source does not show both, we use *National ID*.

**What about biometrics?** Most ID, passport and voter systems match fingerprints or faces. We record that under the data the system holds. *Biometric matching* is only for a separate system that serves several others.

## Agriculture and land

Systems that record land and the rights to it, or that support, count, trace or regulate farming, livestock and fishing. Forestry, mining, building permits and property tax are left out. So are private farming apps, unless a public body runs its service on one.

| Type | What it covers |
|---|---|
| Land registration | Who holds the rights to land: titles, deeds, leases and customary certificates |
| Cadastre and parcel mapping | Where each piece of land is: boundaries, parcel numbers and survey plans |
| State land and allocation | Applying for, allocating and leasing public land |
| Land use and soil | National land use plans, and soil and land cover information |
| Farmer registry | Lasting registers of farmers, farms, herders and producer groups |
| Input subsidies and distribution | Vouchers, subsidised seed and fertiliser, and state machinery hire |
| Agricultural statistics | Regular reporting of production and food stocks |
| Markets and warehouse receipts | Prices, commodity exchanges, and receipts for crops held in store |
| Crop and food security monitoring | Warnings of drought, pests, crop failure and food shortage |
| Animal health | Disease reports, veterinary laboratories and vaccination |
| Livestock identification | Tags, brands, animal passports and movement permits |
| Produce traceability | Following products such as cocoa, coffee and cotton from farm to export |
| Plant health and farm inputs control | Plant health certificates, and control of seed, pesticides and fertiliser |
| Extension and advice | Advice to farmers, and tools for the officers who give it |
| Farm credit and insurance | Public credit and insurance schemes for farmers |
| Fisheries | Fishing vessels, licences, vessel tracking and catches |
| Irrigation | Managing irrigation schemes, sharing out water and collecting users' fees |

**Farmer registry or list?** A registry is meant to outlast a single season or project and to serve more than one programme. One project's list of the people it helps is not a registry.

**Scanned land records** count only once staff register or search for land in the system that holds them.

**States and provinces.** Where a state or region controls its own land, as in Nigeria and Ethiopia, its land system has its own row.

## Public finance

Systems that plan, raise, spend, pay, account for or audit government money: the treasury, tax and customs. Banking and payment systems, social security, cash transfers, business registers and mining licences are left out.

| Type | What it covers |
|---|---|
| Budget preparation | Drafting the budget and multi-year spending plans |
| Financial management (IFMIS) | Spending the budget, paying bills, keeping the accounts and reporting on them |
| Public investment and projects | Choosing and tracking public projects |
| Debt and aid management | Government loans, grants and aid |
| Payroll and civil service | Pay, staff records, staff checks and pensions of public servants |
| Public procurement | Tenders, suppliers and contracts |
| State assets and enterprises | State property, vehicles and companies |
| Audit and inspection | The working systems of audit offices and inspectors |
| Tax administration | Registering taxpayers, tax returns, assessment and payment |
| E-invoicing and fiscal devices | Electronic invoices, fiscal tills and electronic tax stamps |
| Customs | Declarations, duty, checks and goods in transit |
| Trade single window and cargo tracking | One place to apply for trade permits, and electronic tracking of cargo |
| Government receipts and payments | Shared platforms for paying fees and fines to government |
| Local government finance and revenue | Councils' accounts, property tax, rates, market fees and permits |

**What is an IFMIS?** An integrated financial management information system, or IFMIS, is the main system a government uses to spend and account for its budget. It often has parts for budgeting, payroll, procurement or debt. Those parts are not listed separately. A system with its own name that runs beside the IFMIS is.

**Shared software.** Many countries run customs on ASYCUDA, and record their debt in DMFAS or Meridian. Each country's use is a row, and the software is named under *Product*.

**States and counties.** Where a state or county has its own budget and taxes, as in Nigeria and Kenya, its system has its own row.
