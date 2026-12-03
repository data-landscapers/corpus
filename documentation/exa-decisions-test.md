---
reader: cc
type: reference
title: Exa Decisions tested against staged maturity cells
opened: 2026-12-03
status: tested once; not adopted
---

# Exa Decisions against data protection legislation

**Verdict: not adopted.** It could order reading or flag cells to recheck. It cannot set a stage: its answers carry no source, date or quote.

**Method.** One `/search` call a country (type auto, 10 results, highlights, four questions), 54 countries, $0.38. A stage was derived from the answers at a 0.5 threshold and compared with the published stage of *Data protection legislation*.

**Result.**

- Stage exact 42 of 54, within one stage 52.
- Standing of the law agreed with the study's ladder run on 50.
- `Mature` is where it errs: it gave stage 5 to six cells published at 4 and one at 3, largely on the published-counts question. None of these was checked at source.
- 33 of the 54 result sets included our own site, so the test is not independent. Without those: 14 of 21 exact, all within one.
- Any rerun must pass `excludeDomains: ["corpus.data-landscapers.io"]`.

**Found on the way.** A contradiction on Côte d'Ivoire's page (housekeeping 119).

**Rerun.** The script was session scratch and is not kept.
