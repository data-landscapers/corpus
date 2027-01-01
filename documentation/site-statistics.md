---
type: spec
reader: cc
title: The statistics page, /methodology/statistics/
---

## Monthly additions

A bar chart covering the past 12 months (rolling) with the number of monthly acquisitions. 
x-axis = months; y-axis = number of acquisitions

## Holdings by source and year, by country, by language *(review 9, R222)*

Three tables over the whole catalogue: source kind by year; all 54 countries by source kind; language. A zero prints as a dash. The full cells are `outputs/catalogue/coverage.csv`.

## How complete is the corpus? *(review 9, R224; recast 2027-01-01)*

The recall test by class, from the rows of `lookups/recall-test.csv` ruled `held` or `public`. The claim it tests is stated above the table. Method, reports and limits: `documentation/recall-test.md`.

## Country acquisitions

A table of the top 15 countries' acquisitions over past six months. 
Selection = top 15 countries by six-month total. 
Rows = country names. Columns = Months

## Topic acquisitions

A table of the top 15 tropics' acquisitions over past six months.
Selection = top 15 topics by six-month total. 
Rows = topics. Columns = Months

## Site users (corpus-logs\site-analytics-access.csv)

A bar chart showing weekly totals of users visiting the site over past six months (starting Oct 2026)
x-axis weeks (display month only in axis labels) y-axis total users; the current week drawn paler

## Site pages (corpus-logs\site-analytics-pages.csv)

A bar chart showing weekly totals of pages visited over past six months (starting Oct 2026)
x-axis weeks (display month only in axis labels) y-axis total pages; the current week drawn paler

## Site countries (corpus-logs\site-analytics-countries.csv)

A table of the top 15 countries whose pages were visited over the past six months (starting Oct 2026)
Selection - top 15 by six-month total
Rows = countries. Columns = months

## Where readers come from (corpus-logs\site-analytics-referrers.csv)

A table of each referring source's share of a month's page loads, months as columns, from Oct 2026 (R194). Shares, not counts: the source is a Cloudflare sample that keeps some automated visits, so its totals run above the page views. LinkedIn, search engines, AI assistants, other social media and mail apps are each one row; other hosts stand alone.

## From LinkedIn posts (corpus-logs\site-analytics-linkedin.csv)

Visitors arriving on a link tagged `?ref=li` (or `ref=linkedin`, `utm_source=linkedin`) and their page views that day, months as columns, people only (Bill, 2026-11-26).

## Citations (corpus-manage\citations.csv)

Most recent 30 citations.
Format as per csv






