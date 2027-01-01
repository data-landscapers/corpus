#!/usr/bin/env python3
"""site_statistics.py — the charts and tables of `/methodology/statistics/` (Bill, 2026-11-23).

`documentation/site-statistics.md` is the specification. `content/statistics.md` is the page and
places each block with `<!-- stat: name -->`; `fill()` swaps each for HTML at build time, so the
page needs no script. A directive with no block, or a missing source, stops the build.

The monthly chart and the country and topic tables count `published` dates in `raw-catalogue.json`
(Bill, 2026-11-23), leaving out records dated only to a year, which are stored as 1 January and
would inflate that month. The newest ingest date sets the last month shown. A document
tagged to several countries or topics counts once under each. Regional codes (`X..`) are left out
of the country tables.

Weekly site figures come from the daily `site-analytics-access.csv`, because `-pages.csv` holds
months only. Weeks run Monday to Sunday; the week still running is drawn paler, as the cyber
incidents chart draws its current month (Bill, 2026-12-14). A week's users is the sum of its daily
users, so someone returning on a second day counts twice.
"""
from __future__ import annotations

import collections
import csv
import json
import os
import re
from datetime import date, timedelta
from html import escape
from pathlib import Path

from status_lib import EXCHANGE

CORPUS = Path(__file__).resolve().parent.parent
CATALOGUE = CORPUS / "outputs" / "catalogue" / "raw-catalogue.json"
ACCESS = CORPUS / "corpus-logs" / "site-analytics-access.csv"
SITE_COUNTRIES = CORPUS / "corpus-logs" / "site-analytics-countries.csv"
REFERRERS = CORPUS / "corpus-logs" / "site-analytics-referrers.csv"
LINKEDIN = CORPUS / "corpus-logs" / "site-analytics-linkedin.csv"
COUNTRIES = CORPUS / "lookups" / "countries.csv"
TAXONOMY = CORPUS / "lookups" / "taxonomy.csv"
SOURCE_KINDS = CORPUS / "lookups" / "source-kinds.csv"
LANGUAGES = CORPUS / "lookups" / "languages.csv"
RECALL = CORPUS / "lookups" / "recall-test.csv"
CITATIONS = Path(EXCHANGE) / "citations.csv"

SITE_START = date(2026, 10, 1)     # the specification's "starting Oct 2026"
TOP = 15
RECENT_CITATIONS = 30
WEEKS = 26
DIRECTIVE = re.compile(r"^<!--\s*stat:\s*([\w-]+)\s*-->\s*$", re.M)


def rows_of(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def month_label(ym: str, year: bool = True) -> str:
    d = date(int(ym[:4]), int(ym[5:7]), 1)
    return d.strftime("%b %Y" if year else "%b")


def last_months(end: str, n: int) -> list[str]:
    y, m = int(end[:4]), int(end[5:7])
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out[::-1]


def nice_ticks(top: int) -> list[int]:
    """Round gridlines from zero, at least two above it, none above the tallest bar."""
    if top <= 0:
        return [0]
    step = 10 ** (len(str(top)) - 1)
    if top / step < 2 and step > 1:
        step //= 2
    return list(range(0, top + 1, step))


def bar_chart(bars: list[tuple[str, str, int]], label: str, partial_last: bool = False) -> str:
    """`bars` is (axis label or "", tooltip name, value), in order. `partial_last` draws the last
    bar paler, for a period not yet over."""
    if not bars:
        raise SystemExit(f"site_statistics: nothing to draw for {label!r}.")
    ticks = nice_ticks(max(v for _, _, v in bars))
    scale = max(max(v for _, _, v in bars), ticks[-1], 1)
    grid = "".join(f'<span class="stat-tick" style="bottom:{t / scale * 100:.2f}%"><b>{t:,}</b></span>'
                   for t in ticks)
    show = len(bars) <= 12
    last = len(bars) - 1
    cols = "".join(
        f'<div class="stat-col" title="{escape(name)}: {v:,}">'
        f'<div class="stat-bar{" stat-bar--partial" if partial_last and k == last else ""}" style="height:{v / scale * 100:.2f}%">'
        + (f'<span class="stat-val">{v:,}</span>' if show else "") + "</div></div>"
        for k, (_, name, v) in enumerate(bars))
    axis = "".join(f'<span>{escape(a)}</span>' for a, _, _ in bars)
    summary = "; ".join(f"{name}: {v:,}" for _, name, v in bars)
    return (f'<figure class="stat-chart" role="img" aria-label="{escape(label)}. {escape(summary)}">'
            f'<div class="stat-plot">{grid}<div class="stat-bars">{cols}</div></div>'
            f'<div class="stat-axis">{axis}</div></figure>')


def month_table(first: str, rows: list[tuple[str, dict]], months: list[str]) -> str:
    """The top rows by window total, busiest first, a column a month."""
    ranked = sorted(((name, c) for name, c in rows if sum(c.get(m, 0) for m in months)),
                    key=lambda r: (-sum(r[1].get(m, 0) for m in months), r[0]))[:TOP]
    head = '<th class="num">Total</th>' + "".join(f'<th class="num">{month_label(m)}</th>' for m in months)
    body = "".join(
        f'<tr><td>{escape(name)}</td><td class="num stat-total">{sum(c.get(m, 0) for m in months):,}</td>'
        + "".join(f'<td class="num">{c.get(m, 0):,}</td>' for m in months) + "</tr>"
        for name, c in ranked)
    return (f'<div class="stat-table"><table><thead><tr><th>{first}</th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def to_date(day: str) -> str:
    d = date.fromisoformat(day)
    return f'<p class="stat-note">{d.strftime("%B")} to the {d.day}{ordinal(d.day)}.</p>'


def ordinal(n: int) -> str:
    return "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


class Data:
    """Each source read once, and only if a block on the page asks for it."""

    def __init__(self):
        self._items = None
        self._access = None

    @property
    def items(self) -> list[dict]:
        if self._items is None:
            d = json.load(open(CATALOGUE, encoding="utf-8"))
            self.every_item = d["items"] if isinstance(d, dict) and "items" in d else d
            self._items = [i for i in self.every_item if i.get("ingested")]
        return self._items

    @property
    def access(self) -> dict[date, tuple[int, int]]:
        if self._access is None:
            self._access = {date.fromisoformat(r["Date"]): (int(r["Users"]), int(r["Pages"]))
                            for r in rows_of(ACCESS)}
        return self._access

    def window(self, n: int) -> list[str]:
        return last_months(self.last_ingest(), n)

    def last_ingest(self) -> str:
        return max(i["ingested"] for i in self.items)

    def published(self) -> list[dict]:
        """Every record dated to a month or a day, whether or not it has an ingest date."""
        self.items
        return [i for i in self.every_item if i.get("date_precision") in ("day", "month")
                and len(i.get("published") or "") >= 7]

    def tally(self, field: str, names: dict[str, str]) -> list[tuple[str, dict]]:
        out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        for i in self.published():
            for key in set(i.get(field) or []):
                if key in names:
                    out[names[key]][i["published"][:7]] += 1
        return list(out.items())


def country_names() -> dict[str, str]:
    return {r["iso-3"]: r["country-name"] for r in rows_of(COUNTRIES) if not r["iso-3"].startswith("X")}


def monthly(data: Data) -> str:
    last = data.last_ingest()
    n = collections.Counter(i["published"][:7] for i in data.published())
    bars = [(month_label(m, False), month_label(m), n[m]) for m in last_months(last, 12)]
    return bar_chart(bars, "Documents by month of publication") + to_date(last)


def acquired_countries(data: Data) -> str:
    return month_table("Country", data.tally("places", country_names()), data.window(6))


def acquired_topics(data: Data) -> str:
    names = {r["Key"]: r["Level 2"] for r in rows_of(TAXONOMY)}
    return month_table("Topic", data.tally("topics", names), data.window(6))


def grid(first: str, heads: list[str], rows: list[tuple[str, list[int]]]) -> str:
    """Every row given, a total then one column a head. A zero is a dash, so a gap shows."""
    head = '<th class="num">Total</th>' + "".join(f'<th class="num">{escape(h)}</th>' for h in heads)
    body = "".join(f'<tr><td>{escape(name)}</td><td class="num stat-total">{sum(v):,}</td>'
                   + "".join(f'<td class="num">{n:,}</td>' if n else '<td class="num">–</td>' for n in v) + "</tr>"
                   for name, v in rows)
    return (f'<div class="stat-table"><table><thead><tr><th>{escape(first)}</th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def kinds() -> dict[str, str]:
    return {r["source_kind"]: r["label"] for r in rows_of(SOURCE_KINDS)}


def coverage_years(data: Data) -> str:
    """Records held by kind of source and year of publication (review 9, R222)."""
    data.items
    now = int(data.last_ingest()[:4])
    years = [str(y) for y in range(now, now - 7, -1)]
    n = collections.Counter()
    for i in data.every_item:
        y = (i.get("published") or "")[:4]
        n[(i.get("source_kind"), y if y in years else "")] += 1
    return grid("Source", years + ["Earlier"], [(label, [n[(k, y)] for y in years + [""]]) for k, label in kinds().items()])


def coverage_countries(data: Data) -> str:
    """Records held by country and kind of source: all 54, so a thin country shows."""
    data.items
    n = collections.Counter((p, i.get("source_kind")) for i in data.every_item for p in set(i.get("places") or []))
    short = {"dataset": "Data", "trade": "Trade", "press": "Press", "document": "Documents"}   # seven columns fit
    return grid("Country", [short.get(k, label) for k, label in kinds().items()],
                [(name, [n[(iso, k)] for k in kinds()]) for iso, name in sorted(country_names().items(), key=lambda c: c[1])])


def coverage_languages(data: Data) -> str:
    """Records by the language of the held text. Under ten records a language, they share a row."""
    data.items
    names = {r["code"]: r["language"] for r in rows_of(LANGUAGES)}
    n = collections.Counter(i.get("language") or "" for i in data.every_item)
    total = sum(n.values())
    big = [(names.get(k, k), v) for k, v in n.most_common() if k and v >= 10]
    rows = big + [("Other languages", sum(v for k, v in n.items() if k and v < 10)), ("Not established", n[""])]
    body = "".join(f'<tr><td>{escape(name)}</td><td class="num">{v:,}</td><td class="num">{escape(pct(v, total))}</td></tr>'
                   for name, v in rows if v)
    return ('<div class="stat-table"><table><thead><tr><th>Language</th><th class="num">Documents</th>'
            f'<th class="num">Share</th></tr></thead><tbody>{body}</tbody></table></div>')


def recall(data: Data) -> str:
    """Of the public, in-scope African sources ten independent reports cite, how many the store holds (R224).

    Only rows ruled `held` or `public` count; the other rulings are in documentation/recall-test.md."""
    names = {"law": "Laws and regulations", "strategy": "Policies and strategies", "regulator": "Regulators, central banks, statistics offices",
             "web": "Organisations' own pages", "research": "Research", "funder": "Funders and multilaterals", "news": "News"}
    n, held = collections.Counter(), collections.Counter()
    for r in rows_of(RECALL):
        if r["ruling"] not in ("held", "public"):
            continue
        k = r["class"] if r["class"] in names else "funder"      # one evaluation
        n[k] += 1
        held[k] += int(r["held"])
    rows = [(names[k], held[k], n[k]) for k in sorted(names, key=lambda k: -held[k] / n[k])]
    rows.append(("All", sum(held.values()), sum(n.values())))
    body = "".join(f'<tr><td>{escape(a)}</td><td class="num">{c:,}</td><td class="num">{h:,}</td>'
                   f'<td class="num stat-total">{escape(pct(h, c))}</td></tr>' for a, h, c in rows)
    return ('<div class="stat-table"><table><thead><tr><th>Kind of source</th><th class="num">Public and in scope</th><th class="num">Held</th>'
            f'<th class="num">Share</th></tr></thead><tbody>{body}</tbody></table></div>')


def weekly(data: Data, column: int, label: str) -> str:
    last = max(max(data.access), date.today())   # the week running at build time, even before its first day's figures
    start = SITE_START + timedelta(days=(7 - SITE_START.weekday()) % 7)
    weeks, monday = [], start
    while monday <= last:
        days = [monday + timedelta(days=k) for k in range(7)]
        weeks.append((monday, sum(data.access[d][column] for d in days if d in data.access)))
        monday += timedelta(days=7)
    weeks = weeks[-WEEKS:]
    partial = weeks[-1][0] + timedelta(days=6) > last
    seen, bars = set(), []
    for k, (m, v) in enumerate(weeks):
        ym = m.strftime("%Y-%m")
        so_far = " so far" if partial and k == len(weeks) - 1 else ""
        bars.append((m.strftime("%b") if ym not in seen else "",
                     f"Week of {m.day} {m.strftime('%b %Y')}{so_far}", v))
        seen.add(ym)
    return bar_chart(bars, label, partial)


def site_users(data: Data) -> str:
    return weekly(data, 0, "Site users each week")


def site_pages(data: Data) -> str:
    return weekly(data, 1, "Pages viewed each week")


def site_countries(data: Data) -> str:
    rows = rows_of(SITE_COUNTRIES)
    held = [c for c in rows[0] if re.fullmatch(r"\d{4}-\d{2}", c)]
    months = [m for m in held if m >= SITE_START.strftime("%Y-%m")][-6:]
    names = country_names()
    table = [(names[r["iso-3"]], {m: int(r[m] or 0) for m in months})
             for r in rows if r["iso-3"] in names]
    return month_table("Country", table, months) + to_date(max(data.access).isoformat())


def citations(data: Data) -> str:
    rows = sorted(rows_of(CITATIONS), key=lambda r: r["Date"], reverse=True)[:RECENT_CITATIONS]
    def link(u: str) -> str:
        u = u.strip()
        return f'<a href="{escape(u, quote=True)}">{escape(u)}</a>' if u.startswith(("http://", "https://")) else escape(u)
    body = "".join(f'<tr><td class="stat-date">{escape(r["Date"])}</td><td>{escape(r["Title"])}</td>'
                   f'<td>{escape(r["Author"])}</td><td class="stat-url">{link(r["u.r.l"])}</td></tr>'
                   for r in rows)
    return ('<div class="stat-table stat-table--citations"><table><thead><tr><th>Date</th><th>Title</th>'
            f"<th>Author</th><th>URL</th></tr></thead><tbody>{body}</tbody></table></div>")


def referrer_label(host: str) -> str:
    """One name for a family of referrers: LinkedIn's site, short links and app are one source."""
    h = host.lower()
    if h == "(none)":
        # LinkedIn's mobile apps send no referrer, so most LinkedIn clicks land here (Bill,
        # 2026-11-26: most views follow his LinkedIn posts). Only a tagged link can count them.
        return "No referrer: apps (LinkedIn's included), bookmarks, typed"
    if "linkedin" in h or h == "lnkd.in":
        return "LinkedIn"
    if re.search(r"(^|\.)(google|bing|duckduckgo|baidu|yandex|ecosia|search\.yahoo)\.", h):
        return "Search engines"
    if re.search(r"chatgpt|openai|perplexity|claude\.ai|copilot|gemini", h):
        return "AI assistants"
    if re.search(r"facebook|twitter|t\.co$|x\.com|bsky|mastodon|whatsapp|reddit", h):
        return "Other social media"
    if re.search(r"mail|\.gm$|outlook|teams\.|officeapps", h):
        return "Mail and office apps"
    return h.removeprefix("www.")


def pct(n: int, total: int) -> str:
    share = n / total * 100
    return "<1%" if share < 0.5 else f"{share:.0f}%"


def referrer_sources(data: Data) -> str:
    """R194: each source's share of a month's page loads, from October 2026.

    **Shares, never counts** (Bill, 2026-11-26: "how can page loads be bigger than page views?").
    The referrer comes from Cloudflare's Web Analytics, a scaled-up sample that cannot remove the
    crawler, agents or Bill's own visits, so its totals run two to three times the people-only
    page views above. Its mix of sources is what it is good for."""
    c = collections.defaultdict(collections.Counter)
    for r in rows_of(REFERRERS):
        if r["Date"] >= SITE_START.isoformat():
            c[referrer_label(r["Referrer"])][r["Date"][:7]] += int(r["Pageloads"])
    months = sorted({m for n in c.values() for m in n})[-6:]
    total = {m: sum(n[m] for n in c.values()) or 1 for m in months}
    ranked = sorted(c.items(), key=lambda kv: (-sum(kv[1][m] for m in months), kv[0]))[:TOP]
    head = "".join(f'<th class="num">{month_label(m)}</th>' for m in months)
    body = "".join(f"<tr><td>{escape(name)}</td>" + "".join(
        f'<td class="num">{pct(n[m], total[m])}</td>' if n[m] else '<td class="num">–</td>'
        for m in months) + "</tr>" for name, n in ranked)
    last = max(r["Date"] for r in rows_of(REFERRERS))
    return (f'<div class="stat-table"><table><thead><tr><th>Source</th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>" + to_date(last))


def linkedin(data: Data) -> str:
    """People who arrived on a link Bill posted on LinkedIn, tagged `?ref=li`, and the pages they
    viewed that day, a column a month from the first tagged visit (Bill, 2026-11-26). People only,
    so these sit inside the page views above, unlike the referrer shares."""
    rows = [r for r in rows_of(LINKEDIN) if int(r["Visitors"])]
    if not rows:
        return '<p class="stat-note">No visits from tagged LinkedIn links yet.</p>'
    months = sorted({r["Date"][:7] for r in rows})[-6:]
    v, p = collections.Counter(), collections.Counter()
    for r in rows:
        v[r["Date"][:7]] += int(r["Visitors"])
        p[r["Date"][:7]] += int(r["Pages"])
    table = [("Visitors", dict(v)), ("Pages they viewed", dict(p))]
    head = "".join(f'<th class="num">{month_label(m)}</th>' for m in months)
    body = "".join(f"<tr><td>{name}</td>" + "".join(f'<td class="num">{c.get(m, 0):,}</td>' for m in months)
                   + "</tr>" for name, c in table)
    last = max(r["Date"] for r in rows_of(LINKEDIN))
    return (f'<div class="stat-table"><table><thead><tr><th></th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>" + to_date(last))


BLOCKS = {"monthly": monthly, "acquired-countries": acquired_countries,
          "acquired-topics": acquired_topics, "site-users": site_users, "site-pages": site_pages,
          "site-countries": site_countries, "referrers": referrer_sources, "linkedin": linkedin,
          "citations": citations, "coverage-years": coverage_years, "recall": recall,
          "coverage-countries": coverage_countries, "coverage-languages": coverage_languages}


def fill(text: str) -> str:
    data = Data()
    def block(m: re.Match) -> str:
        name = m.group(1)
        if name not in BLOCKS:
            raise SystemExit(f"site_statistics: no block {name!r}.")
        return BLOCKS[name](data)
    return DIRECTIVE.sub(block, text)
