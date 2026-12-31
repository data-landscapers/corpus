# The Datasets pages

Read by `scripts/datasets.py`. `/datasets/` is the index, and each dataset has a page of its own below it. **No counts belong in this file**: the page prints its own from the run that built it.

The Data Centres blocks have to make three things clear without a lecture: what counts as a row (a facility, whether operational, under construction or planned); that `control_category` is our judgement from the ownership chain and is not a legal finding; and that the table is maintained, so it changes, and every change is logged with its sources.

`data-centres-status` is the notice at the top of both pages while the dataset is being finalised (documentation/datasets.md, T1–T10). **Empty the block once the last task closes**, and the notice disappears; delete the key and the build stops.

The Institution Hosting blocks have to make two things clear: a row is an institution and its figures are shares of its working addresses on the scan date; and the scan sees the public edge only (websites, mail, name servers), not where databases or core systems run.

Every `dataset-*` block, and `all-finance-dataset`, is not shown on the page. It is the description in the `Dataset` block in the head, which is what a dataset search shows before anyone clicks. It has to stand on its own, and it must stay between 50 and 5,000 characters.

The finance pages' explanation is the ⓘ, from `info.md` → Finance (Bill, 2026-10-22). What stays here for them is their dataset descriptions and the lines a place with nothing held shows: `budget-intro`, `budget-none-counted` and `finance-all-none`. `finance-slides-intro` heads `/finance/all/slides/` (`finance-slides.py`), and `data-centres-slides-intro` heads `/datasets/data-centres/slides/` (`data-centres-slides.py`), and the four `*-charts-intro` blocks head the other datasets' charts pages (`incident-slides.py`).

## index-intro

These datasets are constructed solely from the data in the Corpus repository and are updated nightly whenever new evidence arrives. Constructing tables automatically from news reports is not without its dangers, but this is outweighed, in our view, by the freshness of the evidence.

## index-finance

[Non-state finance](../finance/) is the money committed to Africa's digital sector by donors, development finance institutions, foundations, private investors and others outside the state. [National budgets](../finance/budgets/) holds every digital line read from African states' own budget documents, from the bill tabled in parliament to the audited accounts. [All finance](../finance/all/) joins the two in one table.

## index-data-centres

The location, ownership and (where available) capacity of the growing number of data centres across Africa.

## index-institution-hosting

Where ministries, regulators, security services, banks and payment systems host their websites, email and name servers: US cloud, US online services, behind a shield, African data centres, telecoms networks or their own systems.

## index-cyber-incidents

Cyber incidents that harmed the public, governments or businesses in African countries in 2026.

## index-internet-shutdowns

Internet and phone shutdowns, social media blocks and network outages in African countries in 2026: where, when, why and who ordered them.

## index-digital-trade-protocol

How far each African country has got towards ratifying the AfCFTA Protocol on Digital Trade, which sets common rules for data transfers, digital identity and payments.

## index-sector-systems

The information systems that run public health in each African country: what each does, where it is in use, and who owns, supplies and pays for it.

## index-sector-systems-education

The information systems that run public education in each African country: which have a working education management information system (EMIS), which only a yearly school census, and who runs, supplies and pays for each system.

## index-catalogue

A searchable index of all sources stored in the repository. While the full text of these sources cannot be shared for copyright reasons, they can all be accessed using the links provided.

## data-centres-status

## dataset-data-centres

Data centres in Africa: one record per facility, whether operational, under construction or planned. Each record gives the facility's location, status, type and capacity; its operator, ownership chain and ultimate parent; and who controls it (African, US, other foreign or joint), with a confidence rating. It also records relationships with hyperscalers (AWS, Microsoft, Google), Chinese involvement, DFI finance, connectivity (subsea cable, IXP, carrier neutrality) and certifications. Every record lists its sources. The table is maintained rather than rebuilt: corrections and additions are logged with their sources, and each published file is a dated edition that is never revised.

## dataset-institution-hosting

Where strategic institutions in 54 African countries host their public internet services: one record per institution, covering the presidency, ministries, regulators, security services, the largest banks and the payment systems. Each record gives the domains scanned, the number of working addresses found, and the share of them on US cloud (Amazon, Microsoft, Google, Oracle), on those companies' African data centres, on US online services, behind a shield such as Cloudflare, on government or the institution's own systems, on African data centres and IT firms, on telecoms networks, on other foreign hosts and on Chinese cloud. It also records the email provider and any mail filter. Figures come from passive DNS lookups on the scan date and describe websites, mail and name servers, not internal systems. Each published file is a dated edition that is never revised.

## dataset-catalogue

Every document the Data Landscapers Corpus holds on digital transformation, digital public infrastructure and data governance across Africa, as a single table: title, publisher, author, publication date and its precision, the countries and regions covered, the subjects from the Corpus taxonomy, the organisations and people tagged, the date the document entered the repository, and the publisher's own link. It is a catalogue of metadata and links — it does not contain the text of the documents themselves, each of which stays with its publisher at the URL given. Every claim in the country, region and topic reports on this site rests on a record in it.

## dataset-all

Every non-state financial commitment to Africa's digital sector held by Data Landscapers, as a single table: the recipient country, the financier, the year the finance was approved and the year the activity ends, the sector and instrument, the committed amount in millions of US dollars with its basis and a quality assessment, the status, the recipient organisation, the original currency amount, the financier's own project identifier and IATI activity identifier where published, and the public source each row rests on. The amounts are commitments rather than disbursements, because disbursement data is largely unavailable, so a total of them is what was promised and not what was spent — it is not a measure of market size. A commitment that is only partly digital counts at half its amount, and its scope and the reason are given. The subjects covered are digital transformation, digital public infrastructure and data governance. Domestic budget appropriations are not in this table.

## dataset-budgets

Every digital line Data Landscapers has read from African states' own budget documents, as a single table: the country, the fiscal year, what the money is for, the ministry, spending body, programme and line, and the figure at each stage of the budget cycle held, from the bill tabled in parliament through the enacted law and in-year revisions to the outturn and audited accounts. Each line gives its currency, a US dollar figure for its latest stage, and the document, table and page the figure is printed on. Only the state's own money is included: lines financed by donors or lenders are in the non-state finance table. A line is included when its stated purpose is digital, so the totals are what budgets say about digital transformation, digital public infrastructure and data governance, not the whole of a state's ICT spending.

## dataset-place

Every non-state financial commitment to the digital sector in {name} held by Data Landscapers, as a single table: the financier, the year the finance was approved and the year the activity ends, the sector and instrument, the committed amount in millions of US dollars with its basis and a quality assessment, the status, the recipient organisation, the original currency amount, the financier's own project identifier and IATI activity identifier where published, and the public source each row rests on. The amounts are commitments rather than disbursements, because disbursement data is largely unavailable, so a total of them is what was promised to {name} and not what was spent there — it is not a measure of market size. A commitment that is only partly digital counts at half its amount, and its scope and the reason are given. The subjects covered are digital transformation, digital public infrastructure and data governance. Domestic budget appropriations are not in this table. This is the {name} cut of the full Data Landscapers non-state finance table.

## dataset-budgets-place

Every digital line Data Landscapers has read from the budget documents of {name}, as a single table: the fiscal year, what the money is for, the ministry, spending body, programme and line, and the figure at each stage of the budget cycle held, from the bill tabled in parliament through the enacted law and in-year revisions to the outturn and audited accounts. Each line gives its currency, a US dollar figure for its latest stage, and the document, table and page the figure is printed on. Only the state's own money is included: lines financed by donors or lenders are in the non-state finance table. A line is included when its stated purpose is digital, so the totals are what the budget says about digital transformation, digital public infrastructure and data governance, not the whole of the state's ICT spending. This is the {name} cut of the full Data Landscapers national budgets table.

## dataset-all-finance

Every non-state financial commitment to Africa's digital sector made since 2024 and every digital line read from African states' own budget documents, joined in one table by Data Landscapers: the country or region, the year, what the money is for, whether the row is aid, other finance from an African or a non-African financier, or a state budget line, the financier, the recipient, a title and description, the amount in US dollars and a key to the full record. Non-state rows are commitments, not disbursements, and sit in the year they were made; budget rows are one fiscal year's figure at the latest stage held. A row that is only partly digital counts at half its amount, and its scope and the reason are given. The subjects covered are digital transformation, digital public infrastructure and data governance.

## all-finance-dataset

Every digital budget line and non-state finance commitment counted for {name} by Data Landscapers, in one table: side, year, topic, US dollar amount, payer, recipient, stage and scope.

## budget-intro

Work is ongoing to compile information on national budgets, expenditures and audits. See [National budgets](../../finance/budgets/).

## budget-none-counted

No line read so far has a US dollar figure, so no totals are shown. The lines are in the full table.

## finance-all-none

No budget line or non-state commitment is yet held for {name}.

## dataset-cyber-incidents

Cyber incidents in African countries in 2026 that did harm to the public, government or a business: the organisation affected, what happened, who confirmed it, the effect, any official response, and the sources.

## dataset-internet-shutdowns

Internet and phone shutdowns, social media blocks and network outages in force in African countries at any time since January 2026: where and when service was lost, for how long, the cause or occasion, who ordered it where that is known, the effect, what officials said or did, and the sources.

## dataset-digital-trade-protocol

The position of all 54 African countries on the AfCFTA Protocol on Digital Trade: the furthest step each has taken, from a review of national law through cabinet and parliament to deposit of the instrument, with dates and sources.

## dataset-sector-systems

The management information systems that run public health in 54 African countries, one row per system: what it does, whether it is in use, how widely, the software it is built on, where the data is held, and who owns, runs, supplies and funds it, with sources.

## dataset-sector-systems-education

The management information systems that run public education in 54 African countries, one row per system: what it does, whether it is in use, how often it is updated, what data it holds, the software it is built on, and who owns, runs, supplies and funds it, with sources.

## finance-slides-intro

Charts of the [all finance table](../), redrawn whenever it changes. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## data-centres-slides-intro

Charts of the [data centres table](../), redrawn whenever it changes. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## cyber-incidents-charts-intro

Charts of the [cyber incidents table](../), redrawn whenever it changes. They count what was disclosed and found, not every incident. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## internet-shutdowns-charts-intro

Charts of the [shutdowns and outages table](../), redrawn whenever it changes. They count what our sources reported, not every loss of service. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## sector-systems-charts-intro

Charts of the [health systems table](../), redrawn whenever it changes. They count the systems our sources name, not every system there is, and some countries publish far more than others. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## sector-systems-education-charts-intro

Charts of the [education systems table](../), redrawn whenever it changes. They count the systems our sources name, not every system there is, and some countries publish far more than others. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.

## digital-trade-protocol-charts-intro

Charts of the [digital trade protocol table](../), redrawn whenever it changes. They show the steps our sources report, so a country may have gone further than its colour says. Each image keeps its address, so a link to one always shows the latest data, and its footer gives the date. Reuse them freely under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crediting Data Landscapers.
