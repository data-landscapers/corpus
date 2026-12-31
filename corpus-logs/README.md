# Logs — what each file is

One line a file or folder, read by `scripts/inventory.py` as its purpose (R168). A new log gets its line here in the commit that adds it.

- `budget-extract.csv`: one row per budget document read by `BUDGET-EXTRACT.md`, with its lines, scope, stages and cost.
- `budget-followups.md`: budget readings still owed, worked oldest first by the cycle's finance upkeep.
- `budget-functions.csv`: check B of the budget data review, each country's core functions found or missing in its budget.
- `budget-holes.csv`: gaps in each country-year's budget coverage, by signal.
- `budget-names.csv`: check C of the budget data review, each country's hosting and digital bodies by name.
- `budget-poll/`: the budget libraries' poll, every link seen and every run.
- `cite-reread-progress.csv`: per unit, how far the citation reread has gone and what it repaired.
- `claim-audit/`: each night's claim-audit sample, its worksheet and its verdicts.
- `claim-audit.csv`: one row per audited claim, with its verdict, cause and repair.
- `claim-audit-sections.csv`: the same for whole-section checks, kept apart so they do not bend the nightly rate.
- `concordance.csv`: linked sentences with a figure or date not found in the cited source (R183), rewritten each cycle.
- `dataset-updates.csv`: every change to a curated dataset, record by record.
- `deleted-editions.csv`: every edition pruned, with what superseded it.
- `external-disagreements.csv`: cells where an external register and Corpus's evidence disagree (R186).
- `external-tally-unegov.csv`: the UN E-Government Survey claims counted from extraction to their effect on the maturity cells, written by `external-tally.py`.
- `fy2027-discovery.csv`: whether each country's 2027 budget has been published, and where.
- `link-check.csv`: every outbound source link, its state and its archive copy.
- `link-dead/`: each day's newly dead links, for repair.
- `manifests/`: the OSINT cycle manifests Corpus has read, kept for the cost and freshness history.
- `maturity-review.csv`: per maturity study, its last review, cost, second-drafter agreement and rulings; and of its last search, countries searched, documents admitted and searches that moved a cell (R220).
- `mirror-ffs/`: FreeFileSync's reports from the nightly mirror.
- `mirror_log.md`: one line per nightly mirror run.
- `osint-backup.json`: the state of the second copy of OSINT's git-ignored files.
- `page-weight.csv`: each heavy page's rows, size and element count, by date.
- `prose.csv`: the prose lint's counts per unit, by date.
- `site-analytics-access.csv`: daily users and pages from the site's access log.
- `site-analytics-countries.csv`: monthly visitors by country.
- `site-analytics-linkedin.csv`: daily people arriving on a `?ref=li` link from Bill's LinkedIn posts, and their page views.
- `site-analytics-pages.csv`: monthly views by page.
- `site-analytics-referrers.csv`: daily page loads by referring site, from Cloudflare's Web Analytics (R194).
- `site-analytics-subscribers.csv`: the alert list's confirmed subscribers, a reading a day (R194).
- `status-init-progress.csv`: per country, the status initialisation's state and sizes.
- `unit-review.csv`: one row per country and region, with the date each was last reviewed.
- `verbatim.csv`: published sentences that repeat twenty or more words of their cited source outside a quotation, rewritten each cycle.
