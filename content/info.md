
## Bulletin

The bulletin contains a list of news stories published yesterday that have been collected and classified by Corpus' automated overnight processes. Occasionally a top-up sweep is run to include news published today.

News is discovered using Exa Search and classified by Claude Code.

Each item summarises one source. Treat it as unconfirmed until a second source or an official document agrees, open the source before relying on a figure, and expect a developing story to change.

You can also access all news published since the beginning of last month by country or by topic.


## Catalogue

All the reports on this site have been built from the documents listed in this catalogue. No other sources are used. To maintain the site the full text is maintained in a private repository - private because publishing it would involve copyright infringements. The catalogue gives you access to the original, published documents. For details of how the material is classified please go to the Methodology page.

## Countries & Regions

Click on a country or region and you will be taken to a suite of available reports for your selection. 

The number in each box is a count of the number of sources held in the repository for that country.


## Country news

***News*** says what has been reported since the beginning of last month.

This report collects all sources relating to your selected country that have been published since the beginning of last month; The sources are grouped by chapter, topic and story. Each story links to the original source. 

News is discovered using Exa Search and classified by Claude Code.

(NB that the Corpus repository only publishes metadata for each source to comply with the original publisher's copyright.)

## Country status

***Status*** says what is happening in each topic.

This report is an attempt to provide a comprehensive summary of the status of digital transformation in your selected country. It is grouped by chapter and topic.

The report only uses evidence from public sources catalogued in the Corpus repository. Corpus aims to discover and index all evidence that is available from public online sources. Pay-walled, password-protected and unpublished documents are not included. This means that while there should be no 'hallucinations' there may well be gaps.

The report is written by Claude Code and updated nightly whenever new relevant evidence arrives.

Two other country reports are maintained. ***News*** says what has been reported since the beginning of last month. ***Maturity*** says where the country stands on each indicator, and what changed in the last twelve months.

## Finance

Corpus' work on building finance datasets is aimed at overcoming three challenges: 
- No one has integrated non-state finance data with national budgets, expenditure and audits.
- No one has joined up the full spectrum of cross-border and domestic, public and private investment.
- With the exception of the World Bank, no investors or governments have attempted to adopt a common modern taxonomy that classifies investments in categories compatible with digital transformation.

The ***Non-state Finance*** dataset documents funds committed to digital transformation from 2015 to the present by financiers other than the state: bilateral and multilateral donors, development finance institutions, foundations, private investors, vendors and operators. Figures are commitments, not money spent, and are recorded in the year they were made (not spread across multi-year contracts). Regions are recipients in their own right, not totals of the countries in them. Pre-commitment memorandums of understanding are also included as are companies' own investments in their facilities (classified as "Self-funded").

We parse the text accompanying each commitment to arrive at a primary topic categorisation. Some commitments are only partly digital: a rural project that pairs broadband with electrification, for example. The digital part cannot be separated, so `commitment_usd_m` counts 50% of a commitment whose scope is partial or unclear. The `scope_basis` column explains why a row was judged that way.

The ***Budgets*** dataset monitors national budgets since 2024. Where available every digital-transformation-related budget line is traced from proposed through appropriated and revised to actual and audited expenditure. These values are recorded in the local currency. The most recent of the values is converted to US dollars for cross-country comparison.

We have developed our own taxonomy of 30 topics, 174 sub-topics and 21 sectors to create a standard categorisation of all transactions.

The ***All Finance*** dataset combines the above two tables so it is restricted to transactions since 2024. As far as we are aware this is the first time this integrated approach has been attempted in Africa.

## Maturity assessment

The maturity assessment dashboard compares the progress of all 54 countries across {indicators} indicators. The indicators are grouped into {chapters} chapters and {topics} topics. The criteria for classifying each indicator is derived from a norm or target stated in one of the African Union's foundational instruments. 

Corpus provides country analysis in three reports. In addition to this report ***Status*** says what is happening in each topic. ***News*** says what has been reported since the beginning of last month.

These assessments are updated overnight whenever new relevant evidence arrives. And once every two months each indicator is rebuilt entirely.

## Maturity movement

For each country {indicators} indicators are assessed across five levels of maturity (Absent > Preparing > Establishing > Operating > Mature). Whenever new evidence arrives, through the nightly news sweeps, indicators are updated.

This table provides a useful snapshot of progress being made. Any stage change based on new evidence is recorded here. The date records when corpus made the change, not necessarily when in-country changes were implemented.


## Methodology

The methodology section explains the architecture and processes involved in maintaining the Corpus repository:

**Methodology** - provides a largely non-technical explanation for analysts.

**Document lifecycle** - explains the processes, checks and balances by tracing the journey of a single news story.

**Quality assurance** - outlines the measures put in place to avoid hallucinations and fake news, and processes for regular claim checking.

**Process inventory** - maps for developers the array of objects deployed from search through to render.

**Change log** - an audit of ongoing improvements being implemented.

**Process lookups** - taxonomies, and lists that can be configured to alter the behaviour of the repository.

**Maturity assessment** - the criteria used to 'score' each indicator in the maturity assessment.

**Table metadata** - column definitions for downloadable datasets.

**Statistics** - what the archive holds and how the site is used, month by month. 


## Topics

Select a topic for its ***News*** report: stories from all countries published since the beginning of last month.

Where each country stands on the topic's indicators is on the ***Maturity*** map.

The number in each box is a count of the number of sources held in the repository for that topic.

## Who's Who

A by-product of the Corpus repository is that it is possible to harvest the names of those involved in the digital transformation of Africa - the policy-makers and practitioners as well as those writing about it.

"Who's Who" may be a misleading title. These are not biographies. Firstly, because we don't do automated person-specific searches. Secondly, and more importantly, we have no legal right to hold personal data beyond name, position and organisation. 

Who's Who lists who held which position at which organisation, as the news and documents in the catalogue report it. Every row links to the sources that say so.

Nothing shows until you search. Search names, positions or organisations (three letters or more), or choose a country or an organisation on its own. Organisations can be found by their abbreviations too: AfDB, UEMOA, OMS. Click a row to see its sources.

*All rows* downloads the whole list; *These rows* downloads the rows on screen.

## Who's Who disclaimer

This is an index of names extracted from the Corpus repository. It makes no claim to comprehensiveness. Its accuracy is only based on the quoted sources. For legal reasons no personal data beyond that contained in this table is held on this site. The country relates to the organisation, not the person. An attempt has been made to normalise names, positions and organisation names - mistakes in this process are possible and acknowledged.


## Cyber incidents

There are a number of technical sites aimed at the security industry that build datasets using intelligence from the dark web and a range of other threat analysis sources. This dataset makes no claims to duplicate that work. As with the rest of CORPUS this set is compiled from nightly sweeps of public news sources.

One row per cyber incident in an African country in 2026 that did harm to the public, government or a business: what happened, who was affected and what officials did. **This is a first version.** Attackers' claims are left out unless someone else has confirmed them.

Click a row to see the full record and its sources. Sort on any column, filter with the dropdowns, and search across every field.


## Data centres

One row per facility, whether operational, under construction or planned. For each one the table records the operator, the ownership chain up to the ultimate parent, and who controls the facility: African, US, other foreign, or joint. **Control is our reading of the ownership chain, not a legal finding.** The table is maintained automatically. When new evidence arrives, the affected rows are corrected or added, and each change is listed below the table with its sources.

Click a row to see the full record. Sort on any column, shift-click another to sort within it, filter with the dropdowns, and search across every field.


## Internet shutdowns and outages

One row per loss of internet or phone service in an African country in 2026, including cuts that began earlier and were still in force in January: deliberate shutdowns, social media blocks, and outages from damaged cables, power cuts and faults. **This is a first version.** It rests only on the public sources CORPUS holds, so it is not a full count. Specialist trackers such as Access Now, the Internet Society's Pulse and IODA record more.

An earlier cut has a row only where a 2026 source shows it still in force. Blocks on single websites are left out. So are events known only from an automated notice, such as a fault alert on a regulator's portal or a network measurement: there are thousands a year, mostly local. Each event here has a written report behind it. "None found" does not prove that officials did nothing.

Click a row to see the full record and its sources. Sort on any column, filter with the dropdowns, and search across every field.


## Digital trade protocol

One row per country, showing how close it is to being bound by the [Protocol on Digital Trade](https://au.int/en/treaties/protocol-agreement-establishing-african-continental-free-trade-area-digital-trade) of the African Continental Free Trade Area (AfCFTA). The African Union adopted the protocol in February 2024 and its eight annexes in February 2025. They set common rules for data transfers, digital identity, payments and online safety. **It enters into force 30 days after 22 countries have deposited their instruments with the African Union Commission.** The African Union asked countries to ratify by the end of 2026.

A country may be said to have ratified when only its cabinet or parliament has approved. Here it counts only once the instrument is deposited. "None found" means no source we hold reports a step. It does not prove that none was taken.

We found no other country-by-country list of this protocol's status. The African Union publishes one for the main agreement, [tralac](https://www.tralac.org/) reports on progress, and the [Nextrade Group](https://www.nextradegroupllc.com/afcfta-digital-protocol-implementation) scored countries' readiness in 2024.

Click a row to see the full record and its sources.


## Health systems

One row per named information system in public health: what it does, whether it is in use, and who owns, runs, supplies and pays for it. It covers national systems, and others that a public programme relies on across several facilities. The software of a single private hospital is left out. So are birth and death registration, vaccination registries, blood banks and telemedicine.

**A blank means we found no source, not "no".** A missing row does not mean the country has no such system. Some countries publish far more than others, so the number of rows is a poor guide to how digital a health service is.

"In use" and "Rolling out" need evidence from 2020 or later that the system works with real data. "Planned" includes systems ordered or launched without proof of use. "Unconfirmed" means it once ran and nothing since 2020 shows that it still does. Confidence says how well the row is supported: high needs two independent sources, one of them from 2024 or later.

Click a row to see the full record and its sources. Health is the first sector; others will follow.


## Institution hosting

This dataset shows who hosts the public internet services of Africa's strategic institutions, and how much of that hosting is with US cloud companies. It covers the presidency, ministries, regulators, security services, the largest banks and the payment systems in 54 countries, one row per institution. Each row splits the institution's working addresses between US cloud (Amazon, Microsoft, Google, Oracle), US online services such as Microsoft 365, shields such as Cloudflare that hide the real host, government or the institution's own systems, African data centres, telecoms networks and other foreign hosts. **The shares add up to 100 and are as of the scan date.** The scan sees websites, mail and name servers only, not where databases, payroll or core banking systems run.

Click a row to see the full record. Sort on any column, shift-click another to sort within it, filter with the dropdowns, and search across every field. Shares are percentages.
