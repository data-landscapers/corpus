#!/usr/bin/env python3
r"""traffic.py — keep Cloudflare's request log for the sites in a local database, and say who is in it.

*(Bill, 2026-10-29.)* Cloudflare's Free plan keeps 31 days of per-request records, readable
through the GraphQL `httpRequestsAdaptive` dataset with a read-only token in `CF_API_TOKEN`.
`pull` copies every complete UTC day not yet held, for both zones, into a SQLite file outside
the repository — `DB`, overridable by `CORPUS_TRAFFIC_DB` — because it holds visitors' IP
addresses, which are not the repository's to publish. The poll runs it each tick; a day
already held costs no API call, so the night's first tick does the work and the rest are free.

**People are kept for good; machines for `RAW_DAYS`.** Who is a person can only be decided
from the whole day — the beacon, the 404 count — so every request is pulled. After `RAW_DAYS`
the automated rows are deleted and survive as one count per class and source a day in
`tallies`; the rows left classify as they did, because what made them person or unknown is
still there (Bill, 2026-10-29: "we only really need real users"). Raw, a month is ~80 MB.

Only `requestSource: eyeball` is kept. The site is served by a Worker, and every request it
answers from static assets is logged a second time as `edgeWorkerFetch` — the same ray,
nothing the visitor did. Counting both doubles the traffic.

`report` classes each request and tallies a day. The classes are computed when read, not
stored, so a rule can be corrected and the whole history re-read under it:

- **bot** — Cloudflare names it a verified bot, or the user agent says it is one;
- **scanner** — an IP with `SCANNER_404S` or more 404s in the day: probes for `.env`, `.git`;
- **cloud** — a data-centre network (`CLOUD_ASN`) wearing a browser's user agent, which is
  how undeclared scrapers and headless crawlers arrive;
- **crawler** — a rendering crawler on residential proxies (job 84, 2026-11-23). It sends the
  beacon, so one address looks like a reader, but it pins one or two stale browser builds at a
  time and rotates them. A visit is its if it is short (`CRAWLER_SECONDS`, `CRAWLER_PAGES`) and
  nearly all visits on that build within `CRAWLER_DAYS` are short too; real readers on the same
  build are not. Its rows are kept, because the rule reads them, so a day's class can move while
  its window is still filling;
- **agent** — an address that sent the beacon but opened `BURST_PAGES` or more pages in one
  second that day: a tool fetching every link on a page (an agent browser, "open all"), not
  someone reading. One case so far, 28 October 2026: 45 country reports in a second. Its rows
  are kept, like the crawler's;
- **person** — anything else that ran the page's JavaScript, i.e. sent the `/cdn-cgi/rum`
  analytics beacon that day; the one sign a browser was really rendering the page;
- **unknown** — the rest: a residential address that never sent the beacon (a person with
  a blocker, or a scraper on a residential proxy);
- **own** — Bill's own networks (`OWN_FILE`), checked first, so his views and the site
  checks run from this machine are never readers.

**`corpus-logs/site-analytics-access.csv`, `-pages.csv` and `-countries.csv` are people only** (Bill, 2026-10-29):
*access*, a row a day of users (distinct IPs) and pages viewed; *pages*, a row a page with its
views a month, a column a month, busiest this month first; *countries*, the same columns
summed by the `lookups/countries.csv` code in a page's path, pages with none left out. A page is a successful GET of HTML
— not an asset, a download or the beacon. `pull` rewrites them whenever the database is newer,
and leaves the bytes alone when nothing moved; open in Excel they cannot be replaced, so they
wait for the next tick. Bill's charts live in a workbook of his own that imports them. They
replaced Google Analytics' `site-analytics.csv` and are committed by the cycle (`CYCLE.md`
1a) — the one copy of the readers' history that git holds.

Usage:  python scripts/traffic.py pull              # every complete day not yet held
        python scripts/traffic.py pull --quiet      # print only when a day was added
        python scripts/traffic.py report [YYYY-MM-DD]   # default: the latest day held
        python scripts/traffic.py tables            # rewrite the three CSVs now
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import os
import re
import sqlite3
import sys
import urllib.error
import urllib.request

DB = os.environ.get("CORPUS_TRAFFIC_DB", r"C:\corpus-traffic\traffic.sqlite")
LOGS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus-logs")
ACCESS = os.path.join(LOGS, "site-analytics-access.csv")
PAGES = os.path.join(LOGS, "site-analytics-pages.csv")
COUNTRIES = os.path.join(LOGS, "site-analytics-countries.csv")
LINKEDIN = os.path.join(LOGS, "site-analytics-linkedin.csv")
# A link Bill posts on LinkedIn carries `?ref=li` (Bill, 2026-11-26). LinkedIn's apps send no
# referrer, so the tag is the only way their clicks can be counted; `utm_source=linkedin` counts too.
LINKEDIN_TAG = re.compile(r"(?:^|[?&])(?:ref=(?:li|linkedin)|utm_source=linkedin)(?:&|$)", re.I)
REFERRERS = os.path.join(LOGS, "site-analytics-referrers.csv")
SUBSCRIBERS = os.path.join(LOGS, "site-analytics-subscribers.csv")
BUTTONDOWN_KEY = os.path.join(os.path.dirname(LOGS), "prep", "Buttondown-api-key.txt")
ISO3 = os.path.join(os.path.dirname(LOGS), "lookups", "countries.csv")
API = "https://api.cloudflare.com/client/v4/graphql"
ZONES = {"data-landscapers.io": "e6663237e18dfc5241e44003a2b1d976",
         "data-landscapers.com": "dacc4524150b875a9d9aca87909eb02f"}
KEEP_DAYS = 30          # the dataset's notOlderThan is 31 days; the oldest is a partial day
RAW_DAYS = 90           # automated rows older than this become tallies
PAGE = 10000            # the dataset's maxPageSize; a window that fills it is split in two

FIELDS = ("rayName datetime clientIP clientAsn clientASNDescription clientCountryName "
          "clientRequestHTTPHost clientRequestHTTPMethodName clientRequestPath clientRequestQuery "
          "edgeResponseStatus cacheStatus userAgent verifiedBotCategory clientDeviceType").split()
QUERY = ("query($z:String!,$a:Time!,$b:Time!){viewer{zones(filter:{zoneTag:$z}){"
         f"httpRequestsAdaptive(limit:{PAGE},filter:{{datetime_geq:$a,datetime_lt:$b,"
         "requestSource:\"eyeball\"},orderBy:[datetime_ASC]){" + " ".join(FIELDS) + "}}}}")

BOT_UA = re.compile(r"bot|crawl|spider|slurp|fetch|scan|preview|python|curl|wget|go-http|"
                    r"java/|okhttp|axios|headless|httpclient|libwww|monitor|uptime", re.I)
CLOUD_ASN = re.compile(r"google|amazon|microsoft|tencent|alibaba|huawei|leaseweb|constant|"
                       r"latitude|hostroyale|digitalocean|ovh|hetzner|linode|akamai|oracle|"
                       r"cloudflare|contabo|vultr|m247|datacamp|hostinger|scaleway|"
                       # Hosting and proxy networks seen sending the beacon (2026-11-01): a
                       # scraper that renders pages runs the beacon too. VPNs and corporate
                       # gateways (Proton, Forcepoint) stay out — people browse through them.
                       r"hostpapa|oxylabs|frantech|logicweb|zenlayer|sprious|byteplus|"
                       r"blazing seo|fastly|advin|g-core|tzulo|psychz|trafficforce|"
                       r"data cent(?:er|re)|\bIDC\b", re.I)
SCANNER_404S = 20
CRAWLER_SECONDS = 15    # a visit no longer than this, first request to last, is short
CRAWLER_PAGES = 2       # and views no more pages than this
CRAWLER_DAYS = 14       # a build is judged on the visits this many days either side
CRAWLER_MIN = 8         # and only with at least this many of them
CRAWLER_SHARE = 0.9     # real builds run 30-50% short; the crawler's run 98-100%
BURST_PAGES = 10        # pages in one second from one address: no reader opens that many
CLASSES = ("person", "agent", "crawler", "unknown", "bot", "cloud", "scanner", "own")
# Bill's own networks, as address prefixes one a line, kept beside the database rather than in
# the repository because they locate his home. His browser blocks the beacon, so he would
# read as unknown anyway; this makes it a rule rather than an accident (Bill, 2026-10-29).
OWN_FILE = os.path.join(os.path.dirname(DB), "own-networks.txt")


def own_networks() -> tuple[str, ...]:
    try:
        with open(OWN_FILE, encoding="utf-8") as fh:
            return tuple(l.split("#")[0].strip() for l in fh if l.split("#")[0].strip())
    except OSError:
        return ()


def token() -> str:
    """The environment, or the registry when the poll's tab predates the variable."""
    t = os.environ.get("CF_API_TOKEN")
    if not t and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                t = winreg.QueryValueEx(k, "CF_API_TOKEN")[0]
        except OSError:
            pass
    if not t:
        sys.exit("traffic: CF_API_TOKEN is not set")
    return t


def fetch(zone: str, a: dt.datetime, b: dt.datetime, tok: str) -> list[dict]:
    body = json.dumps({"query": QUERY, "variables": {
        "z": zone, "a": a.strftime("%Y-%m-%dT%H:%M:%SZ"), "b": b.strftime("%Y-%m-%dT%H:%M:%SZ")}})
    req = urllib.request.Request(API, data=body.encode(), headers={
        "Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        d = json.load(e)
    if d.get("errors"):
        raise RuntimeError(d["errors"][0].get("message"))
    rows = d["data"]["viewer"]["zones"][0]["httpRequestsAdaptive"]
    if len(rows) >= PAGE:
        mid = a + (b - a) / 2
        return fetch(zone, a, mid, tok) + fetch(zone, mid, b, tok)
    return rows


def connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS requests (zone TEXT, day TEXT, "
                + ", ".join(f"{f} TEXT" for f in FIELDS) + ", PRIMARY KEY (rayName))")
    con.execute("CREATE INDEX IF NOT EXISTS requests_day ON requests (day)")
    con.execute("CREATE TABLE IF NOT EXISTS days (zone TEXT, day TEXT, rows INTEGER, "
                "pulled TEXT, PRIMARY KEY (zone, day))")
    con.execute("CREATE TABLE IF NOT EXISTS tallies (day TEXT, class TEXT, source TEXT, "
                "requests INTEGER, ips INTEGER, PRIMARY KEY (day, class, source))")
    return con


AUTOMATED = ("bot", "cloud", "scanner")


def source(r: sqlite3.Row, k: str) -> str:
    """The name a tally is kept under: the bot's own name where it gives one, else its network."""
    ua = re.search(r"([A-Za-z-]*(?:bot|crawler|spider|user)[A-Za-z-]*)/?", r["userAgent"], re.I)
    return ua.group(1) if ua and k == "bot" else r["clientASNDescription"][:40]


def prune(con: sqlite3.Connection) -> int:
    """Turn the automated rows of each day older than RAW_DAYS into tallies."""
    con.row_factory = sqlite3.Row
    cut = (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=RAW_DAYS)).isoformat()
    done = {d for (d,) in con.execute("SELECT DISTINCT day FROM tallies")}
    days = [d for (d,) in con.execute("SELECT DISTINCT day FROM requests WHERE day < ?", (cut,))
            if d not in done]
    for day in days:
        rows = con.execute("SELECT * FROM requests WHERE day=?", (day,)).fetchall()
        groups = collections.defaultdict(set)
        n = collections.Counter()
        for r, k in zip(rows, classify(rows)):
            if k in AUTOMATED:
                groups[(k, source(r, k))].add(r["clientIP"])
                n[(k, source(r, k))] += 1
                con.execute("DELETE FROM requests WHERE rayName=?", (r["rayName"],))
        con.executemany("INSERT INTO tallies VALUES (?,?,?,?,?)",
                        [(day, k, s, n[(k, s)], len(ips)) for (k, s), ips in groups.items()])
        con.commit()
    con.row_factory = None
    return len(days)


def pull(quiet: bool) -> int:
    con, tok = connect(), None
    today = dt.datetime.now(dt.timezone.utc).date()
    added = []
    for name, zone in ZONES.items():
        held = {d for (d,) in con.execute("SELECT day FROM days WHERE zone=?", (name,))}
        for n in range(KEEP_DAYS, 0, -1):
            day = today - dt.timedelta(days=n)
            if day.isoformat() in held:
                continue
            tok = tok or token()
            a = dt.datetime.combine(day, dt.time(), dt.timezone.utc)
            rows = []
            for h in range(0, 24, 6):
                rows += fetch(zone, a + dt.timedelta(hours=h), a + dt.timedelta(hours=h + 6), tok)
            con.executemany(
                f"INSERT OR IGNORE INTO requests VALUES ({','.join('?' * (len(FIELDS) + 2))})",
                [(name, day.isoformat(), *(str(r[f]) for f in FIELDS)) for r in rows])
            con.execute("INSERT INTO days VALUES (?,?,?,?)", (name, day.isoformat(), len(rows),
                        dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
            con.commit()
            added.append(f"{name} {day} {len(rows)}")
    if prune(con):
        con.execute("VACUUM")
    con.close()
    note = ""
    # Distribution on the record (R194): failures here are noted, never stop the request pull.
    try:
        if (n := referrers(tok or token())):
            added.append(f"referrers {n} day(s)")
        if subscribers():
            added.append("subscribers")
    except (OSError, RuntimeError, KeyError, ValueError) as e:
        note += f" · referrers or subscribers not pulled: {e}"
    if any(not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(DB) for f in (ACCESS, PAGES, COUNTRIES, LINKEDIN)):
        try:
            tables()
        except PermissionError:
            note = " · site-analytics CSV open in Excel, rewritten next tick"
    if added or note or not quiet:
        print(f"traffic: {len(added)} day(s) added" + (" — " + "; ".join(added[-3:]) if added else "") + note)
    return 0


PAGE_PATH = re.compile(r"(/|\.html?|/[^./]+)$")


def page(r: sqlite3.Row) -> str | None:
    """The page a request viewed, as host and path, or None when it was not a page view."""
    p = r["clientRequestPath"]
    if (r["clientRequestHTTPMethodName"] != "GET" or r["edgeResponseStatus"] not in ("200", "304")
            or p.startswith(("/assets/", "/cdn-cgi/")) or not PAGE_PATH.search(p)):
        return None
    host = r["clientRequestHTTPHost"].removeprefix("www.")
    return host + re.sub(r"index\.html?$", "", p)


def tables() -> None:
    """Write ACCESS, PAGES, COUNTRIES and LINKEDIN from the person rows.

    LINKEDIN is a row a day: the people who arrived on a link tagged `LINKEDIN_TAG`, and every page
    they viewed that day, the tagged one and the ones they went on to, which carry no tag."""
    con = connect()
    con.row_factory = sqlite3.Row
    users, views = collections.defaultdict(set), collections.Counter()
    months, by_page = set(), collections.defaultdict(collections.Counter)
    days = sorted({d for (d,) in con.execute("SELECT DISTINCT day FROM days")})
    fleet = crawler_visits(con)
    tagged, per_ip = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    for day in days:
        rows = con.execute("SELECT * FROM requests WHERE day=?", (day,)).fetchall()
        for r, k in zip(rows, classify(rows, fleet)):
            if k != "person":
                continue
            users[day].add(r["clientIP"])
            if LINKEDIN_TAG.search(r["clientRequestQuery"] or ""):
                tagged[day].add(r["clientIP"])
            if (pg := page(r)):
                views[day] += 1
                per_ip[day][r["clientIP"]] += 1
                months.add(day[:7])
                by_page[pg][day[:7]] += 1
    con.close()
    months = sorted(months)
    latest = months[-1] if months else ""
    write(ACCESS, [["Date", "Users", "Pages"]]
          + [[day, len(users[day]), views[day]] for day in days])
    write(LINKEDIN, [["Date", "Visitors", "Pages"]]
          + [[day, len(tagged[day]), sum(per_ip[day][ip] for ip in tagged[day])] for day in days])
    busiest = lambda x: (-x[1][latest], -sum(x[1].values()), x[0])
    write(PAGES, [["Page", *months]]
          + [[pg, *(n[m] for m in months)] for pg, n in sorted(by_page.items(), key=busiest)])
    codes, by_code = iso3_codes(), collections.defaultdict(collections.Counter)
    for pg, n in by_page.items():
        if (c := next((s.upper() for s in pg.split("/")[1:] if s.upper() in codes), None)):
            by_code[c].update(n)
    write(COUNTRIES, [["iso-3", *months]]
          + [[c, *(n[m] for m in months)] for c, n in sorted(by_code.items(), key=busiest)])


def iso3_codes() -> set[str]:
    """The codes in lookups/countries.csv, regions (XWA, XAF) included."""
    with open(ISO3, encoding="utf-8-sig", newline="") as fh:
        return {r["iso-3"].strip().upper() for r in csv.DictReader(fh) if r["iso-3"].strip()}


def write(path: str, rows: list[list]) -> None:
    """Replace `path` only when its text changes; otherwise mark it current, so git sees nothing."""
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            if fh.read() == buf.getvalue():
                os.utime(path)
                return
    except FileNotFoundError:
        pass
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())
    try:
        os.replace(tmp, path)
    except PermissionError:
        os.remove(tmp)
        raise


def browser_build(ua: str) -> str:
    """Operating system, browser and major version: the unit the crawler pins."""
    system = next((s for s in ("Windows", "Android", "iPhone", "iPad", "Mac OS", "Linux") if s in ua), "other")
    m = re.search(r"(Edg|OPR|Firefox)/(\d+)", ua) or re.search(r"(Chrome|Version)/(\d+)", ua)
    return f"{system} {m.group(1)} {m.group(2)}" if m else f"{system} ?"


def crawler_visits(con: sqlite3.Connection) -> set[tuple[str, str]]:
    """The (day, IP) visits that are the crawler's: short, on a build whose visits nearly all are."""
    by_build = collections.defaultdict(list)
    for (day,) in con.execute("SELECT DISTINCT day FROM requests ORDER BY day").fetchall():
        rows = con.execute("SELECT * FROM requests WHERE day=?", (day,)).fetchall()
        by_ip = collections.defaultdict(list)
        for r, k in zip(rows, classify(rows)):
            if k == "person":
                by_ip[r["clientIP"]].append(r)
        when = dt.date.fromisoformat(day).toordinal()
        for ip, visit in by_ip.items():
            agents = {r["userAgent"] for r in visit}
            times = [dt.datetime.fromisoformat(r["datetime"].replace("Z", "+00:00")) for r in visit]
            # An address with two browsers is a shared one, so it says nothing about a build.
            short = (len(agents) == 1 and (max(times) - min(times)).total_seconds() <= CRAWLER_SECONDS
                     and sum(1 for r in visit if page(r)) <= CRAWLER_PAGES)
            by_build[browser_build(visit[0]["userAgent"])].append((when, short, day, ip))
    out = set()
    for visits in by_build.values():
        for when, short, day, ip in visits:
            if short:
                near = [s for w, s, _, _ in visits if abs(w - when) <= CRAWLER_DAYS]
                if len(near) >= CRAWLER_MIN and sum(near) / len(near) >= CRAWLER_SHARE:
                    out.add((day, ip))
    return out


def classify(rows: list[sqlite3.Row], fleet: set[tuple[str, str]] = frozenset()) -> list[str]:
    """Class each row. Without `fleet` the crawler reads as person, which is what finds it."""
    fours =collections.Counter(r["clientIP"] for r in rows if r["edgeResponseStatus"] == "404")
    beacon = {r["clientIP"] for r in rows if r["clientRequestPath"] == "/cdn-cgi/rum"}
    second = collections.Counter((r["clientIP"], r["datetime"][:19]) for r in rows if page(r))
    burst = {ip for (ip, _), n in second.items() if n >= BURST_PAGES}
    own = own_networks()
    out = []
    for r in rows:
        if own and r["clientIP"].startswith(own):
            out.append("own")
        elif r["verifiedBotCategory"] or BOT_UA.search(r["userAgent"]):
            out.append("bot")
        elif fours[r["clientIP"]] >= SCANNER_404S:
            out.append("scanner")
        elif CLOUD_ASN.search(r["clientASNDescription"]):
            out.append("cloud")
        elif r["clientIP"] in burst:
            out.append("agent")
        elif r["clientIP"] in beacon:
            out.append("crawler" if (r["day"], r["clientIP"]) in fleet else "person")
        else:
            out.append("unknown")
    return out


def report(day: str | None) -> int:
    con = connect()
    con.row_factory = sqlite3.Row
    day = day or con.execute("SELECT max(day) FROM days").fetchone()[0]
    if not day:
        sys.exit("traffic: nothing held yet; run pull")
    rows = con.execute("SELECT * FROM requests WHERE day=?", (day,)).fetchall()
    cls = classify(rows, crawler_visits(con))
    tally = collections.Counter(cls)
    ips = {c: len({r["clientIP"] for r, k in zip(rows, cls) if k == c}) for c in CLASSES}
    who = collections.Counter()
    for r, k in zip(rows, cls):
        if k in AUTOMATED:
            who[(k, source(r, k))] += 1
    for t in con.execute("SELECT * FROM tallies WHERE day=?", (day,)):
        who[(t["class"], t["source"])] += t["requests"]
        tally[t["class"]] += t["requests"]
        ips[t["class"]] += t["ips"]   # a pruned day's IPs are summed by source, so may overcount
    print(f"{day}: {sum(tally.values())} requests — " + " ; ".join(
        f"{c} {tally[c]} from {ips[c]} IPs" for c in CLASSES))
    print("\nbiggest automated sources:")
    for (k, name), n in who.most_common(12):
        print(f"  {n:6}  {k:8} {name}")
    pages = collections.Counter(r["clientRequestPath"] for r, k in zip(rows, cls)
                                if k == "person" and not r["clientRequestPath"].startswith(("/assets/", "/cdn-cgi/")))
    print("\nwhat people opened:")
    for p, n in pages.most_common(15):
        print(f"  {n:6}  {p}")
    return 0


RUM_QUERY = ("query($t:String!,$a:Time!,$b:Time!){viewer{accounts(filter:{accountTag:$t}){"
             "rumPageloadEventsAdaptiveGroups(limit:10000,filter:{datetime_geq:$a,datetime_lt:$b}){"
             "count dimensions{date requestHost refererHost}}}}}")
RUM_DAYS = 90           # the account may ask 13 weeks of the beacon dataset at once


def own_host(host: str) -> bool:
    return host == "data-landscapers.io" or host.endswith((".data-landscapers.io", "data-landscapers.com"))


def referrers(tok: str) -> int:
    """R194. Page loads by the site that sent the reader, a row a day, site and referrer, appended
    to REFERRERS for every complete day not yet held, back to `RUM_DAYS`. The request log has no
    referrer on the Free plan; the beacon dataset (Web Analytics) does. Beacon page loads are
    browsers that ran the page, so bots are mostly out, but Bill's own views are in: the beacon
    carries no address. The dataset is sampled, so a count is Cloudflare's estimate, often a round ten.
    A move inside the two sites is not a referral and is not kept; no referrer is `(none)`, which
    is typed addresses, bookmarks, mail clients and apps that strip it."""
    held = {r["Date"] for r in csv.DictReader(open(REFERRERS, encoding="utf-8"))} if os.path.exists(REFERRERS) else set()
    today = dt.datetime.now(dt.timezone.utc).date()
    days = [today - dt.timedelta(days=n) for n in range(RUM_DAYS, 0, -1)]
    last = max(held, default="")          # a day with no page loads writes no row, so key on the last
    want = [d for d in days if d.isoformat() > last]
    if not want:
        return 0
    zone = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://api.cloudflare.com/client/v4/zones/" + ZONES["data-landscapers.io"],
        headers={"Authorization": f"Bearer {tok}"}), timeout=60))
    body = json.dumps({"query": RUM_QUERY, "variables": {
        "t": zone["result"]["account"]["id"], "a": f"{want[0]}T00:00:00Z", "b": f"{today}T00:00:00Z"}})
    with urllib.request.urlopen(urllib.request.Request(API, data=body.encode(), headers={
            "Authorization": f"Bearer {tok}", "Content-Type": "application/json"}), timeout=120) as r:
        d = json.load(r)
    if d.get("errors"):
        raise RuntimeError(d["errors"][0].get("message"))
    n = collections.Counter()
    for g in d["data"]["viewer"]["accounts"][0]["rumPageloadEventsAdaptiveGroups"]:
        x = g["dimensions"]
        if x["date"] in held or own_host(x["refererHost"]):
            continue
        n[(x["date"], x["requestHost"], x["refererHost"] or "(none)")] += g["count"]
    rows = [["Date", "Site", "Referrer", "Pageloads"]] if not held else []
    rows += [[*k, v] for k, v in sorted(n.items())]
    with open(REFERRERS, "a", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    return len({k[0] for k in n})


def subscribers() -> int:
    """R194. The alert list's confirmed subscribers, one row a day in SUBSCRIBERS, from Buttondown's
    API. The key is the first word of the git-ignored `prep/Buttondown-api-key.txt`. 0 when today
    is held or the key cannot be read."""
    today = dt.date.today().isoformat()
    held = {r["Date"] for r in csv.DictReader(open(SUBSCRIBERS, encoding="utf-8"))} if os.path.exists(SUBSCRIBERS) else set()
    if today in held:
        return 0
    try:
        key = open(BUTTONDOWN_KEY, encoding="utf-8").read().split()[0]
    except (OSError, IndexError):
        return 0
    req = urllib.request.Request("https://api.buttondown.com/v1/subscribers?type=regular&page_size=1",
                                 headers={"Authorization": f"Token {key}"})
    count = json.load(urllib.request.urlopen(req, timeout=60))["count"]
    with open(SUBSCRIBERS, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if not held:
            w.writerow(["Date", "Subscribers"])
        w.writerow([today, count])
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Cloudflare request log: pull to SQLite, report a day.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pull")
    p.add_argument("--quiet", action="store_true", help="print only when a day was added")
    r = sub.add_parser("report")
    r.add_argument("day", nargs="?")
    sub.add_parser("tables")
    args = ap.parse_args()
    if args.cmd == "tables":
        tables()
        return 0
    return pull(args.quiet) if args.cmd == "pull" else report(args.day)


if __name__ == "__main__":
    sys.exit(main())
