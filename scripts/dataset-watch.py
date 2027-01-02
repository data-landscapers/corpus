#!/usr/bin/env python3
"""dataset-watch.py — has an external dataset Corpus uses published a new release?

    python scripts/dataset-watch.py check            # nightly (CYCLE step 7d): probe every source, register a job for each change
    python scripts/dataset-watch.py check --dry-run  # the same probes, nothing written
    python scripts/dataset-watch.py taken ID [ID...] # the job that took a release in says so
    python scripts/dataset-watch.py list

*(Bill, 2027-01-02: the OECD updated the CRS on 18 December and nothing here noticed.)* The list is
`lookups/dataset-watch.csv`, one row a source. A probe reads the publisher's own release mark, never the data:

- `text`: the page at `probe_url`, and what `pattern` captures in it (every distinct match, joined);
- `hash`: the bytes at `probe_url` (several addresses are read as one), for a source that states no release;
- `modified`: the file's Last-Modified date;
- `odin`, `unegov`, `data360`: read by a function here, because no plain page states the release.

**`held` is the release Corpus has taken in, `seen` the newest one published.** Where they differ an
update is owed, and `job` is the housekeeping job that owes it. `check` writes that job into
`corpus-manage/corpus-housekeeping.md` itself, from the row's `take_in`. Sources sharing a `group` share
one job, and a source with a job open gets no second one, however often it moves. `taken` sets `held`
to `seen` and clears the job.

**A probe that fails is not "no change"**: it is printed every night, and `FAILS` nights running
register a job to repair it. A publisher's cache can also hide a release (the OECD's keeps an answer
up to 30 days), so each night's request differs from the last (`UA`).

Exit 0 every probe read, 1 a probe failed.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "lookups" / "dataset-watch.csv"
COUNTRIES = ROOT / "lookups" / "countries.csv"
JOBS = Path(os.environ.get("CORPUS_OSINT_XFER", r"C:\CORPUS\corpus-manage")) / "corpus-housekeeping.md"
FIELDS = ["id", "title", "publisher", "page_url", "probe", "probe_url", "pattern", "group", "take_in",
          "held", "seen", "seen_on", "checked", "failures", "job"]
TODAY = dt.date.today()
# The OECD refuses a full browser string from a script, and its cache ignores an unknown query
# parameter but keys on Accept-Language, so the day of the year as its weight gets a fresh answer.
UA = {"User-Agent": "Mozilla/5.0", "Accept": "*/*", "Accept-Language": f"en;q=0.{TODAY.timetuple().tm_yday:03d}"}
FAILS = 7
REPAIR = " repair"
COUNTER = re.compile(r"^(## NEXT JOB NUMBER: )(\d+)[ \t]*$", re.M)


def load() -> list[dict]:
    with open(LIST, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def save(rows: list[dict]) -> None:
    with open(LIST, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def get(url: str, method: str = "GET", body: bytes | None = None):
    """(bytes, headers), tried twice."""
    head = {**UA, **({"Content-Type": "application/json"} if body else {})}
    for last in (False, True):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, head, method=method), timeout=40) as r:
                return r.read(), r.headers
        except OSError:
            if last:
                raise
    raise AssertionError


def text(r: dict) -> str:
    found = re.findall(r["pattern"], get(r["probe_url"])[0].decode("utf-8", "replace"))
    if not found:
        raise ValueError("the pattern matches nothing: the page has changed")
    return "; ".join(dict.fromkeys(found))


def hashed(r: dict) -> str:
    body = b"".join(get(u)[0] for u in r["probe_url"].split())
    if len(body) < 1000 or body.lstrip()[:1] == b"<":
        raise ValueError("not the data file: too short, or a web page")
    return hashlib.sha256(body).hexdigest()[:12]


def modified(r: dict) -> str:
    stamp = get(r["probe_url"], "HEAD")[1].get("Last-Modified")
    if not stamp:
        raise ValueError("no Last-Modified")
    return email.utils.parsedate_to_datetime(stamp).date().isoformat()


def odin(r: dict) -> str:
    """The newest round with scores for Kenya. A year with no round answers with an empty profile."""
    for year in range(TODAY.year, TODAY.year - 4, -1):
        j = json.loads(get(r["probe_url"].replace("{year}", str(year)), "POST", b"{}")[0])
        if j.get("dataReports") and any(j.get("odinScores") or []):
            return str(year)
    raise ValueError("no round in four years: the API has changed")


def unegov(r: dict) -> str:
    """The survey year, and how many of ours have a questionnaire posted."""
    page = get(r["probe_url"])[0].decode("utf-8", "replace")
    year = re.search(r'"publishedYear":(\d{4})', page)
    docs = re.search(r'msqDocsJsonData"[^>]*>(.*?)</script>', page, re.S)
    if not (year and docs):
        raise ValueError("the Countries page has changed")
    with open(COUNTRIES, encoding="utf-8-sig", newline="") as fh:
        ours = {c["iso-3"] for c in csv.DictReader(fh)}
    return f"{year[1]}, {len(ours & set(json.loads(html.unescape(docs[1]).strip())))} countries"


def data360(r: dict) -> str:
    """The data version of one World Bank Data360 indicator, `pattern` naming it. Not the metadata's
    own version, which an automated job re-dates."""
    q = {"query": f"&$filter=series_description/idno eq '{r['pattern']}'&$top=1"}
    j = json.loads(get(r["probe_url"], "POST", json.dumps(q).encode())[0])
    return j["value"][0]["series_description"]["version_statement"]["version_date"]


PROBES = {"text": text, "hash": hashed, "modified": modified, "odin": odin, "unegov": unegov, "data360": data360}


def register(title: str, cause: str, finish: str) -> str:
    """One job at the foot of the register, under its counter's next number."""
    raw = JOBS.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    body = raw.replace("\r\n", "\n")
    m = COUNTER.search(body)
    if not m:
        raise SystemExit(f"dataset-watch: no job counter in {JOBS}")
    n = m[2]
    body = body[:m.start()] + f"{m[1]}{int(n) + 1}" + body[m.end():]
    body = body.rstrip("\n") + f"\n\n## {n} · {title}\n\n**Cause.** {cause}\n\n**Finish line.** {finish}\n"
    JOBS.write_bytes(body.replace("\n", eol).encode("utf-8"))
    return n


def check(dry: bool) -> int:
    rows = load()

    def one(r):
        try:
            return PROBES[r["probe"]](r), ""
        except Exception as e:  # noqa: BLE001 — a failed probe is reported, never fatal
            return "", f"{type(e).__name__}: {e}"[:150]

    with cf.ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, rows))
    failed, owed, broken = 0, collections.defaultdict(list), []
    for r, (sig, err) in zip(rows, results):
        if err:
            failed += 1
            r["failures"] = str(int(r["failures"] or 0) + 1)
            print(f"FAILED  {r['id']}: {err} (night {r['failures']})")
            if int(r["failures"]) >= FAILS and not r["job"]:
                broken.append(r)
            continue
        r["failures"], r["checked"] = "0", TODAY.isoformat()
        if r["job"].endswith(REPAIR):      # it reads again, so a repair job must not stand in for an update's
            r["job"] = ""
        if sig != r["seen"]:
            r["seen"], r["seen_on"] = sig, TODAY.isoformat()
        if r["seen"] != r["held"]:
            print(f"UPDATE  {r['id']}: {r['held'] or 'nothing'} -> {r['seen']}" + (f" (job {r['job']})" if r["job"] else ""))
            if not r["job"]:
                owed[r["group"] or r["id"]].append(r)
    if not dry:
        for group, rs in owed.items():
            # A group's sources share the job already open for it.
            n = next((x["job"] for x in rows if x["job"] and x["group"] and x["group"] == group
                      and x["seen"] != x["held"]), "")
            if not n:
                what = "; ".join(f"{r['title']} ({r['publisher']}) held {r['held']}, now {r['seen']}" for r in rs)
                name = rs[0]["title"] if len(rs) == 1 else f"{len(rs)} datasets"
                n = register(f"External data: take in the new release of {name}",
                             f"`dataset-watch.py` found it on {TODAY}: {what}. {rs[0]['page_url'] if len(rs) == 1 else ''}".strip(),
                             f"{rs[0]['take_in']} `python scripts/dataset-watch.py list` shows every source on this job; "
                             f"then `python scripts/dataset-watch.py taken {' '.join(r['id'] for r in rs)}`, committed.")
                print(f"JOB     {n}: {', '.join(r['id'] for r in rs)}")
            for r in rs:
                r["job"] = n
        for r in broken:
            r["job"] = register(f"External data: the check on {r['title']} no longer works",
                                f"`dataset-watch.py` has failed on {r['probe_url']} for {r['failures']} nights.",
                                f"The `{r['id']}` row of `lookups/dataset-watch.csv` reads the publisher's release mark again, "
                                "or the row is removed because the publisher has stopped.")
            print(f"JOB     {r['job']}: repair {r['id']}")
            r["job"] += REPAIR
        save(rows)
    print(f"dataset-watch: {len(rows)} sources, {len(rows) - failed} read, "
          f"{sum(r['seen'] != r['held'] for r in rows)} with an update to take in, {failed} failed")
    return 1 if failed else 0


def taken(ids: list[str]) -> int:
    rows = load()
    if bad := set(ids) - {r["id"] for r in rows}:
        raise SystemExit(f"dataset-watch: no row {', '.join(sorted(bad))}")
    for r in rows:
        if r["id"] in ids:
            r["held"], r["job"] = r["seen"], ""
            print(f"{r['id']}: held {r['held']}")
    save(rows)
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "taken", "list"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "check":
        return check(a.dry_run)
    if a.cmd == "taken":
        return taken(a.ids)
    for r in load():
        print(f"{r['id']:16} held {r['held']:34} seen {r['seen']:34} checked {r['checked']}" + (f"  job {r['job']}" if r["job"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
