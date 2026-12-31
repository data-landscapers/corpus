## Introduction

Corpus is a website containing a range of reports and datasets classifying, summarising and indexing public documents covering digital transformation in Africa. It is updated daily. Behind the website is a private repository containing the text of these documents - it is private for copyright reasons. 

The aim of Corpus is to provide a fast-track information service for researchers and analysts working on the digital transformation of Africa, including digital public infrastructures and data governance.

## Scope

- **Geographical**
  All documents are tagged with one or more country or region iso-3 codes. The list is available [here](lookups/#countries).
- **Topics**
  Corpus has developed its own [two-level taxonomy](lookups/#topics) of topics. All documents are tagged with at least one level 2 topic.
- **Finance**
  Corpus is attempting to produce a single integrated view of all financing of digital transformation. The first part of this, non-state financing, is live. It includes all public and private investments sourced from the International Aid Transparency Initiative, investor portals and news articles. The second part, national budgeting, spend and auditing is still under development.
- **Time**
  Corpus' primary focus is current news with over 2,000 documents now being added each month. Older documents are collected to provide baselines to status reports and the maturity assessment.

## Infrastructure

- **Architecture**
  Corpus is built by two networked machines.
	- The first is responsible for data collection and classification. Its repository is private because it holds the full text of documents; its processes are public ([see below](#open-repositories)). 
	- The second is responsible for summarising content and keeping reports and datasets up to date. Its repository is public. 
	- Each machine reviews the work of the other and automatically exchanges and implements actionable notes 
- **Technology**
	  - Search and fetch is managed by [Exa](https://exa.ai/)
	  - Claude Code is responsible for running all other processes. It is run on Opus, with routine bulk work delegated to Sonnet.
	  - All process instructions are written in markdown and managed by Obsidian
## Data collection

The data collection machine runs a nightly sweep cycle which consists of a standard daily search and fetch and (currently) one of 2 focused searches that repeat every second day. Most of the searches are defined by lookup lists that can be altered without changing any code.

- **Daily**
  Searches for items published in at least the past 24 hours, and back to the end of the previous run where that is longer, for:
	- A fixed list of [trade journals](lookups/#daily-journals).
	- A general search for systems & infrastructure
	- A general search for policy, governance & citizen feedback
- **Day 1**
	- A fixed list of [national newspapers](lookups/#national-newspapers)
	- A fixed list of [academic journals](lookups/#academic-journals)
	- A fixed list of [NGOs and think tanks](lookups/#ngos-and-think-tanks)
	- A fixed list of [regional institutions](lookups/#regional-institutions) focusing on:
		- Policy collaboration and coordination
		- Legal harmonisation
		- Shared infrastructure
- **Day 2**
	- API extraction of newly published IATI activities
	- A fixed list of [financiers](lookups/#financiers)
	- Four separate deep searches for each country covering
		- Non-state finance
		- Governance (institutions and instruments, excluding data exchange)
		- Data exchange (content, not transport)
		- Demand and political economy

## The bulletin
<!-- Draft for Bill to edit (R170, 2026-11-26). -->

The [Bulletin](../bulletin/) lists what the archive admitted in the past two days, filterable by country and topic.

- **Each item is summarised once.** A summary is written when an item first enters the window, stored, and reused; it is never rewritten.
- **The window is yesterday and today.** The nightly sweep supplies yesterday. Some mornings a second, today-only sweep adds what has appeared since; a morning without one publishes nothing false.
- **An empty window says so.** A day with nothing admitted still publishes a bulletin stating that.

## What qualifies as a source

Corpus admits only primary or first-hand evidence: official announcements, laws and regulations, filings, court records, company statements, datasets, on-the-record reporting, primary documents, and published academic work. A source need not break news — a dated explainer or methodology note qualifies — but it must be somebody's own account, not a retelling.

- **Second-hand syntheses are leads, not sources.** AI-generated summaries and aggregator digests have already compressed and paraphrased their inputs, which launders errors into authoritative-looking text and breaks the audit trail. They are mined for the primary documents they cite; those are collected and the synthesis is discarded.
- **Promotional material is not evidence.** Paid placement, awards PR and vendor thought-leadership report no development and are discarded.
- **Origins are screened, not just content.** Domains found to fabricate, rewrite without attribution, or launder others' reporting under their own byline are placed on a drop list and never collected again, however plausible an individual item looks.
- **The full verbatim text is stored, never a paraphrase**, so every claim in every report can be traced back to the exact words of its source. This store is the private repository; what is published is metadata, classification and summaries.

## Dates, figures and currencies

Most errors in a base like this are errors of time. Corpus applies fixed rules to keep them out:

- **Every time-varying figure is written with its date** — "ranked 156th (2020)", never "ranks 156th" — so staleness stays visible on the page rather than hiding behind the present tense.
- **The event date is never the publication date.** When an outlet re-reports an older announcement, the date of the event is established from the primary source or recorded as unknown. Where a date is inferred or imprecise, that is recorded too.
- **Money is carried in the currency it was announced in.** A US-dollar figure derived from it is shown as a dated conversion — otherwise one commitment becomes three "different" numbers as exchange rates move.
- **Newer evidence supersedes older evidence, visibly.** Reports keep the current value and, where the trajectory matters, one dated prior value. An old document arriving late is treated as a baseline, never as news.
- **A genuine gap is stated, dated.** Where no law exists or no figure has been published since a known year, reports say so explicitly — a known vacuum is a finding, not a blank.

## The finance dataset

The non-state finance dataset aims at a claim nobody else supports well: an integrated, accurate view of who is financing digital transformation in Africa. Accuracy is enforced by construction, not by review:

- **The five-fact test.** No item becomes a finance record unless the source itself states all five: a named financier; an identified recipient country or region; an amount that can be treated as a commitment (or an actual disbursement — never an "up to", a target or a valuation); the date of the commitment itself; and a stated purpose specific enough to classify. An item failing any fact is kept as context but excluded from every total.
- **Double counting is prevented structurally.** Records are keyed and deduplicated across sources, re-announcements are merged into the original commitment, and amendments update a record rather than creating a second one.
- **Blanks are honest.** Where a value cannot be derived safely from the source it is left blank with the reason — never estimated, never defaulted to zero.
- **National budget data is still under development** Budget data, where available is recorded at five stages: proposed, appropriated, released, executed or audited.

## Finance sectors

Every finance row, budget line or non-state commitment, carries a *sector*: the field the money serves, such as health, education or finance. The list is built on the UN Classification of the Functions of Government (COFOG), adapted for digital finance. The [full list](lookups/#finance-sectors) gives each sector's COFOG code.

- **A row takes the sector of the body that spends the money.** COFOG classifies each item of spending by its function. Budgets name the ministry and spending entity instead, so a budget line takes the sector of its ministry, then of its spending entity. A statistics unit inside an agriculture ministry is an agriculture line. A non-state commitment takes the sector of a public recipient, then of its title, then of its description. One that names no field takes its topic's sector, usually digital. The result is an administrative classification mapped onto COFOG's headings.
- **COFOG's broad divisions are split.** Most digital spending falls in COFOG 01, general public services, and 04, economic affairs, so each is split by function. Division 01 becomes the executive and legislature, finance, foreign affairs, public service, national statistics, science and research, and local government. Division 04 becomes trade and labour, agriculture, energy and mining, transport, and digital.
- **Identity is a sector of its own.** Interior ministries, civil registration, identity and immigration form one sector, which COFOG splits between 01 and 03, because identity is a large part of digital public infrastructure.
- **Two sectors reach beyond government.** COFOG covers government only, but non-state finance often goes to firms. Finance includes banks, payment providers and fintech firms. Digital includes telecom operators, tower and data-centre companies, tech firms and the funds that invest in them.
- **Unattributed is a sector.** It holds rows whose spending body names no field, such as special accounts and cross-government votes.
- **Sector is not sub-topic.** The sub-topic says what the money buys and the sector what it serves: a tax authority's IT unit is sub-topic IT and sector finance.
- **The sector is our assessment, and still changing.** It is applied by rules on each row's own words. Where the rules misread a row, a correction is recorded for that row.

## Budget documents
<!-- Draft for Bill to edit (R170, 2026-11-26). -->

National budget figures come from the state's own documents: estimates, appropriation acts, budget statements and outturn reports.

- **Each country's budget library is polled every day.** The pages where a ministry of finance or parliament publishes its budget documents are listed, and each is checked daily for a new document. A new one is collected, then read.
- **A document is read line by line.** Every digital-transformation line is recorded with its citation and its stage: proposed, appropriated, revised, actual or audited. A year read this way replaces whatever news reports said about it.
- **Drafts are published as they are tabled.** A budget before parliament is shown at the proposed stage and updated when it is passed.

## The maturity assessment
<!-- Draft for Bill to edit (R170, 2026-11-26). -->

The [Maturity assessment](../maturity/) places each country on five stages for each of {indicators} indicators.

- **One indicator, 54 countries, one ladder.** Each indicator is studied across all 54 countries at once against five stages whose criteria come from a norm in an African Union instrument, so a stage means the same thing in every country.
- **The top stage is the norm's end state, shown.** *Mature* needs a published figure at scale, such as half or more of ministries or, for a law, four or more decisions, in working use, from two sources, one of them official or independent. A second reader who has not seen the first result must agree. The stage was redefined this way on 31 December 2026: most of the assessments that fell from it that day did so because nobody publishes the figure, not because the country went backwards.
- **Every night's arrivals are read for it.** A new document stating a dated fact that could move a country's stage has the stage reassessed.
- **Two indicators are rebuilt whole each night.** All 54 countries are reassessed and searched for what the study does not yet hold, so each indicator is rebuilt about every two months.
- **Each stage is explained in one paragraph**: what exists, dated and linked; what changed in the past twelve months; what the next stage would need. The evidence behind it sits below.

## Who's Who

[Who's Who](../whos-who/) lists who held which position at which organisation, as the documents in the catalogue report it. It is a by-product of reading those documents, not a separate search for people.

- **A row is what the sources say.** Each row is a name, a year, a position, an organisation and its country, with the sources that state it. A year is the year a source attests, not a term of office.
- **Names, positions and organisations are normalised.** One person's spellings are joined under the fullest name, one title however written is shown in one wording, and an organisation's abbreviations and translations are one body. Mistakes in this are possible; the correction link under the results reports one.
- **Authors are rows too.** A journalist or author is listed at the outlet that published the piece.
- **No personal data beyond the row.** Nothing is held about a person except name, position and organisation. The country is the organisation's, not the person's. Anyone can ask for a row about them to be removed.

## Coverage, corrections and versions

- **Coverage is deliberately uneven.** Corpus goes deep where there is active work and stays thin elsewhere; a thin country page reflects collection priorities, not necessarily a quiet country. Collection intensity should never be read as a measure of a country's actual activity.
- **A published file is never silently revised.** Reports and datasets are issued as dated editions. A correction is a new edition with its own date stating what changed and why; the record it corrects remains on the record.
- **Capture is not endorsement.** Holding a document, or profiling an organisation, implies no view of either.

## Open repositories

Everything except the text of the documents is public.

- **[data-landscapers/osint-process](https://github.com/data-landscapers/osint-process)**
  The collection side: every sweep, ingest and lint procedure, the scripts, the vocabularies and source lists, and the specifications for classification and finance records. Exported nightly from the private repository.
- **[data-landscapers/corpus](https://github.com/data-landscapers/corpus)**
  The publishing side: the scripts that build every report and dataset, the page text and the design record.
- **Not published**
  The full text of documents (copyright), the compiled evidence pages behind the reports, and operational logs.

Code is MIT-licensed. Reports and datasets are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Collaboration

Corpus gets better with people who know a country, a sector or a source.

- **Corrections**
  Every page has a feedback link. A wrong date, a misread law or a finance record that fails the five-fact test is the most useful thing to send.
- **Sources**
  Tell us about newspapers, regulators, gazettes, journals or financiers missing from the [lookup lists](lookups/), or send primary documents we lack.
- **Depth**
  Coverage follows active work. A partner on a country, sector or set of indicators deepens that part of the base.
- **Budgets**
  National budget, expenditure and audit data is the largest open piece of work.
- **Taxonomy**
  If the topics or indicators miss something that matters, say so.
- **Reuse**
  The method is not specific to Africa. Both repositories are there to build on.

Start with an email to [info@data-landscapers.io](mailto:info@data-landscapers.io), not a pull request. Both repositories are rebuilt automatically, so a direct change is overwritten.
