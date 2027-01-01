---
type: doc
reader: cc
title: The recall test — how much of what others cite the store holds
last_reviewed: 2027-01-01
---

# The recall test

*(Strategic review 9, R224, 31 December 2026.)* Rows: `lookups/recall-test.csv`.

**`raw/` held 107 of the 405 public, in-scope African sources that ten independent reports cite: 26 %.** The claim under test is that Corpus holds everything *publicly available* on its subject *(Bill, 2027-01-01)*. The first count, 125 of 630 (20 %), tested something else: it included general law, paywalled papers, home pages and repeats.

| Class | Public, in scope | Held | Share |
|---|---|---|---|
| Policies and strategies | 59 | 43 | 73 % |
| Laws and regulations | 19 | 13 | 68 % |
| Regulators, central banks, statistics offices | 14 | 4 | 29 % |
| Organisations' own pages | 74 | 17 | 23 % |
| Research | 143 | 22 | 15 % |
| Funders and multilaterals (one evaluation with them) | 30 | 4 | 13 % |
| News | 66 | 4 | 6 % |

**The `ruling` column**, one per row: `held`; `public` (missing, in scope, free to read); `out of scope` (139); `not a document` (39: home pages, live counters, data portals); `repeat` (22); `paywalled` (21); `no longer online` (4, with no archive copy). Scope is the charter's, in doubt admitted, and applied to held and missing alike: three held rows left the count.

**The missing are being collected**: the first batch went to the 1 January 2027 sweep, the rest is housekeeping job 333. The published score stays the one from before collection.

## Lists first

1. **Research.** The largest gap, 121 sources, and a free index covers it: R225.
2. **Funder and multilateral documents.** The lowest share of any class a list can cover. The World Bank, UNCTAD, UNECA and AfDB each publish an index.
3. **Regulators' reporting.** Fourteen sources is thin evidence, but the class is finite, 54 countries by three bodies, and most of it recurs yearly.

Laws and strategies come next. More than half are held, and those missing are mostly older instruments. News is left to the sweeps: what is missing is old trade press, and it would change nothing the wiki can say.

## The reports

World Bank, *Mauritania Digital Economy Country Assessment* (2025), 39 African sources, 8 % held. UNDP, Africa digital public infrastructure report (2026), 23, 13 %. UNCTAD, *Leveraging digital technologies for MSMEs' integration* (2025), 79, 11 %. Carnegie, *Digital Public Infrastructure: A Practical Approach for Africa* (2025), 36, 19 %. ECDPM Discussion Paper 404 (2026), 133, 21 %. SAIIA Policy Insights 171 (2025), 14, 50 %. Atlantic Council, *Emerging technology policies and democracy in Africa* (2025), 180, 26 %. LINK Centre, Wits, on national identity systems (2026), 61, 28 %. *Data & Policy*, on AI policy in four countries (2025), 15, 13 %. *Digital Health*, on Uganda's data systems (2026), 50, 6 %.

## Limits

- **Scope and access were ruled in one pass by one reader**, from titles, a fetch and OpenAlex's open-access status. A site that refuses a robot counts as public. Some 40 rows with no address count as public and missing, which may understate the share.
- **Matching** was by address, then title; laws, strategies, regulators and funders were matched again by country and the doubtful ones read. Research, news and web pages had no second pass, so their shares may be slightly low.
- A different edition counts as not held.
- Sonnet extracted the reference lists and classed them; the classes were not checked row by row.

**To repeat it**: ten new reports, the same classes, new rows with the date. The same ten would measure only whether these gaps were filled.
