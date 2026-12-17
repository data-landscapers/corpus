---
type: reference
reader: cc
title: cloudflare-radar-assessment.md — what Cloudflare Radar's country data could add
last_reviewed: 2026-12-17
status: assessed from the documentation; no API call made, nothing built
---

# Cloudflare Radar, assessed

**Verdict: use it as evidence and context; do not stage cells from it, and do not publish a Radar table without Cloudflare's permission.** The one part worth a pilot is each network's share of a country's traffic, Starlink's included.

## What it measures

Traffic reaching Cloudflare's own network and its 1.1.1.1 resolver. Figures are shares or scaled values, not volumes or people. A share of traffic is not a share of customers: Cloudflare says a fibre home sends far more than one mobile user.

## Against our indicators

| Indicator | Radar data | Use |
|---|---|---|
| `gov.discourse--open-discussion-of-government-policy` | Outage Center: start, end, scope, cause (government-directed is one), link | Best fit. Finds and dates cuts; stage 1 is a cut in the last 12 months. The ladder needs a source saying who ordered it, so follow the link |
| `infra.connect--satellite-broadband-licensing-and-availability` | Starlink's share of traffic | Context only: use is not a licence. Eritrea (43% in the 2026 review) stays unplaced |
| `infra.energy--grid-reliability` | Outages caused by power failure | Context: national blackouts only, not interruptions a month |
| `infra.connect--internet-usage`, `--mobile-penetration`, `include.divides--bridging-of-digital-divides` | Traffic trend, mobile/desktop split, traffic by province | None: not people, and no urban/rural split |
| `infra.connect--international-internet-bandwidth`, `--internet-exchange-points`, `--national-fibre-backbone` | Latency, bandwidth estimate, routing | Context: the quality index scores worse where content comes over international links, but counts no routes or exchanges |
| `infra.cybersec--national-cybersecurity-readiness`, `gov.legislate--cybersecurity-legislation` | Attack traffic, route-origin (RPKI) cover | None: the ladders ask for institutions and law |

No indicator of ours covers connection quality or market concentration.

## Periods

- Intervals are 15 minutes, hour, day and week. There is no month or year.
- A month or a year is one summary call with `dateStart` and `dateEnd`. `dateRange` stops at 52 weeks.
- **Monthly suits** network shares, device split, IPv6 and the quality index. **Annual suits** a published comparison. Outages are events: count them either way.
- The speed-test summary is a trailing 90 days, so quarterly at best.
- Scaled (`MIN0_MAX`) series compare only within one request. Use percentages.
- Cloudflare's customer base changes, which moves shares. Its own annual review holds the set of sites fixed; the API does not say it does.
- How far back data goes is undocumented. Test it first.

## Licence

Read on `radar.cloudflare.com/about`, 2026-12-17.

- **API data and downloads: CC BY-NC 4.0.** Our datasets are CC BY 4.0, which lets anyone reuse them commercially. We cannot grant that over Radar data, so it cannot go into one of them.
- **Charts and images: CC BY 4.0.** These can be embedded with credit.
- **Reports: limited excerpts**, with title, link and Cloudflare named.
- Exceptions: radar@cloudflare.com.

## The API

Fit for the job. Free, JSON or CSV, 1,200 requests per five minutes. It needs a token with *Account > Radar > Read*; an unauthenticated call is refused. Six metrics for 54 countries is 324 calls a month, and a year's backfill about 3,900, under twenty minutes at the limit.

Three things a fetcher must do: store `meta.confidenceInfo.level` and drop anything below 5; keep `meta.normalization` and the dates served; expect endpoints to be retired, as in 2023 and 2025. The website refuses scripted fetches, so the API is the only route for a script.

## A new dataset

**Not from Radar alone.** In order:

1. **Outages and shutdowns**, one row an event, built from our own sources and Access Now's yearly sheet. Radar is a finding aid, and each row cites the report behind it. `shutdown-data-sources.md` compares the publishers.
2. **Connection quality by country and month**, from Measurement Lab's Monthly Stats: CC0, since 2009, downloadable. African sample sizes are unchecked.
3. **Network shares**, only if Cloudflare agrees to CC BY.

## Pilot, if wanted

Six countries (KEN, NGA, NAM, CAF, ERI, TCD), monthly for 2026: network shares, quality index, outages. It passes if confidence is 5 in at least four, the series reach January, and the outages match the shutdowns already in `raw/`.
