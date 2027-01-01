---
type: doc
reader: cc
title: Missing sources — found, fetched or written off
last_reviewed: 2027-01-01
---

# Missing sources

**The claim is that Corpus holds everything publicly available on its subject. A source known to be missing is fetched; one that cannot be fetched is not publicly available and does not count** *(Bill, 2027-01-01)*. So there is no published score: a completeness table on the Statistics page was built and withdrawn the same day.

The list is `lookups/missing-sources.csv`, and `scripts/missing-sources.py` works it.

## Every night

`CYCLE.md` step 7c runs `fetch`. Each open row with an address is tried there, then at the Internet Archive. What answers is staged for the next sweep's ingest; after two failures on different days a row gone from both places is `not available`, and any other is `by hand`.

## Once a month

`due` says `DUE` 28 days after the last review. Then:

1. Pick five independent reports on African digital transformation from the past twelve months, from different publishers, none already named in `found_in` or in the `report` column of `lookups/recall-test.csv`.
2. A `reader` agent lists every African source each cites: `found_in, class, country, year, publisher, title, url`. Classes: `law`, `strategy`, `regulator`, `research`, `funder`, `news`, `web`. It leaves out general law and economics, home pages, live counters and anything behind a paywall. In doubt, it is kept.
3. `python scripts/missing-sources.py add FILE.csv` drops what is held or listed. Read a sample of what it added against the catalogue: a law or strategy is often held under another title.
4. One search for each new row with no address. The night's `fetch` does the rest.
   **Then the `by hand` rows**: Exa fetch for a site that refuses the script, `tesseract` for a scanned PDF, a reading for a page that failed the title test. What opens is staged like the rest; what does not is `not available`.
5. A class or publisher missing again and again is a sweep fault: add it to the sweep's source lists, or open a housekeeping job.

## The first review, 31 December 2026

Ten reports, 630 citations. Of 405 public, in-scope documents 107 were held: policies 73 %, laws 68 %, regulators 29 %, organisations' pages 23 %, research 15 %, funders 13 %, news 6 %. Rows and rulings: `lookups/recall-test.csv`. These figures choose what to collect first and are not published.

**Longer lists exist** for research, funders and regulators: `lookups/holdings-*.csv`, kept by `scripts/holdings.py`, some 6,200 documents not held. They join the nightly fetch if housekeeping job 320 clears the backfill (R226).
