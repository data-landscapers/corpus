#!/usr/bin/env python3
"""missing-sources.py — sources known to be missing from the store, fetched or written off.

    python scripts/missing-sources.py fetch [--minutes 10]   # nightly (CYCLE step 7c): try every open row, stage what answers
    python scripts/missing-sources.py add FILE.csv           # monthly: add a review's rows, less those held or already listed
    python scripts/missing-sources.py due                    # says DUE when the last review is 28 days old
    python scripts/missing-sources.py counts

The list is `lookups/missing-sources.csv`; the procedure is `documentation/missing-sources.md`.

**A source that cannot be fetched is not publicly available** *(Bill, 2027-01-01)*. Each row is tried
at its own address, then at the Internet Archive. Two failures on different days settle it: gone from
both places (404, 410, no such site) is `not available`; anything else is `by hand`, because a site that
refuses a script, a scanned PDF or a page that fails the title test may still be open to a reader. Only
the closer look in `documentation/missing-sources.md` writes those off. A busy server (429, 5xx) is no failure. A row with no address waits for one and is never tried.
What answers is written as a clip to `C:\\OSINT\\osint-new-queue\\progress-filler-missing-sources-<date>\\`,
`READY` last, for the next sweep's ingest, which decides admission.

A page counts as the document only if it carries most of the title's words and enough text: a
refusal, a log-in page or a bare landing page fails. The Archive refuses bursts, so it is asked one
address at a time; if it refuses the connection, its rows are left untried for the next night.
"""
import argparse, collections, concurrent.futures as cf, csv, datetime as dt, importlib.util, json, os, pathlib, re
import subprocess, sys, tempfile, time, unicodedata, urllib.error, urllib.parse, urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
LIST = REPO / "lookups" / "missing-sources.csv"
QUEUE = pathlib.Path("C:/OSINT/osint-new-queue")
FIELDS = ["found_in", "class", "country", "year", "publisher", "title", "url", "added", "status", "failures", "checked", "outcome"]
LONG = {"research", "law", "strategy", "regulator"}          # classes whose documents run past a page
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
      "Accept": "text/html,application/pdf,*/*", "Accept-Language": "en,fr"}
STOP = set("the of and for les des africa african with from".split())
TODAY = dt.date.today().isoformat()


GONE = re.compile(r"(HTTP 4(04|10)|URLError); archive HTTP 4(04|10)")
BUSY = re.compile(r"HTTP (429|5\d\d)")


class ArchiveRefused(Exception):
    pass


def load():
    with open(LIST, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(rows):
    with open(LIST, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)


def words(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [w for w in re.findall(r"[a-z0-9]{3,}", s) if w not in STOP]


def read(url):
    """(kind, text, date) of an address."""
    import trafilatura
    url = urllib.parse.quote(url, safe=":/?&=%#~+,;@()'!*$[]")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        b = r.read(40_000_000)
    if b[:5] == b"%PDF-":
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.pdf")
            pathlib.Path(p).write_bytes(b)
            run = lambda *a: subprocess.run(a, capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")
            m = re.search(rb"/CreationDate\s*\(D:(\d{4})(\d\d)(\d\d)", b)
            return "pdf", run("pdftotext", "-layout", "-enc", "UTF-8", p, "-").replace("\f", "\n"), b"-".join(m.groups()).decode() if m else None
    h = b.decode("utf-8", "ignore")
    m = trafilatura.extract_metadata(h)
    body = trafilatura.extract(h, include_tables=True) or ""
    head = (m.title or "") if m else ""                     # the extractor drops the headline from the body
    return "html", (f"{head}\n\n{body}" if body and head not in body[:400] else body), m.date if m else None


def attempt(r, url):
    """(clip dict or None, what happened)."""
    try:
        kind, text, date = read(url)
    except FileNotFoundError:                                # pdftotext missing: our fault, not the source's
        raise
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except Exception as e:
        if "web.archive.org" in url and isinstance(e, (urllib.error.URLError, ConnectionError)):
            raise ArchiveRefused
        return None, type(e).__name__
    want = set(words(r["title"]))
    share = len(want & set(words(text[:60000]))) / len(want) if want else 1
    n = len(text.split())
    if n >= (600 if r["class"] in LONG else 120) and share >= .7:
        return {"src": url, "kind": kind, "text": text, "date": date}, "staged"
    return None, f"{kind}, {n} words, {share:.0%} of title"


def clip(r, g, folder):
    y, d = r["year"][:4], g["date"]
    if d and (not y or d[:4] == y):
        date, prec, src = d, "day", "proxy"
    elif y:
        date, prec, src = f"{y}-01-01", "year", "source"
    else:
        return None
    title = r["title"] or g["src"].rstrip("/").split("/")[-1].replace("-", " ")
    slug = "-".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()))[:70].strip("-")
    q = lambda s: json.dumps(s, ensure_ascii=False)
    path, k = folder / f"{date}-{r['country'].lower()}-{slug}.md", 2
    while path.exists():
        path, k = folder / f"{date}-{r['country'].lower()}-{slug}-{k}.md", k + 1
    path.write_text("\n".join([
        "---", "type: source", f"title: {q(title)}", f"url: {q(r['url'])}", f"publisher: {q(r['publisher'])}", f"published: {date}",
        f"date_precision: {prec}", f"date_source: {src}", f"places: [{r['country']}]", "topics: []", "entities: []",
        f"retrieved: {TODAY}", f"sweep_batch: {folder.name}", "body_completeness: full",
        "note: " + q(f"Missing from the store and cited in {r['found_in']}. Fetched from {g['src']} ({g['kind']}). Title, publisher and "
                     "year are the citing report's: check them, and the date, against the document."),
        "---", "", g["text"]]), encoding="utf-8", newline="\n")
    return path.name


def fetch(minutes):
    end = time.time() + 60 * minutes
    rows = load()
    todo = [r for r in rows if r["status"] == "open" and r["url"] and r["checked"] != TODAY]
    folder = QUEUE / f"progress-filler-missing-sources-{TODAY}"
    k = 2
    while folder.exists():
        folder, k = QUEUE / f"progress-filler-missing-sources-{TODAY}-{k}", k + 1
    tally = collections.Counter()

    def settle(r, g, said):
        if g:
            folder.mkdir(parents=True, exist_ok=True)
            name = clip(r, g, folder)
            r["status"], r["outcome"] = ("staged", name) if name else ("open", "fetched, no date found")
        else:
            r["outcome"] = said
        if r["status"] != "staged":
            if not BUSY.search(r["outcome"]):
                r["failures"] = str(int(r["failures"] or 0) + 1)
            if int(r["failures"] or 0) >= 2:
                r["status"] = "not available" if GONE.fullmatch(r["outcome"]) else "by hand"
        r["checked"] = TODAY
        tally[r["status"]] += 1

    def direct(r):
        return (None, "out of time") if time.time() > end else attempt(r, r["url"])
    left = []
    with cf.ThreadPoolExecutor(8) as ex:
        for r, (g, said) in zip(todo, ex.map(direct, todo)):
            if g:
                settle(r, g, said)
            elif said != "out of time":
                left.append((r, said))
    refused = 0
    for r, said in left:
        if time.time() > end or refused >= 3:
            break
        try:
            g, old = attempt(r, "https://web.archive.org/web/2026id_/" + r["url"].split("#")[0])
            refused = 0
        except ArchiveRefused:
            refused += 1
            time.sleep(15)
            continue
        settle(r, g, f"{said}; archive {old}")
        time.sleep(2)
    save(rows)
    if folder.exists():
        (folder / "READY").touch()
    print(f"missing-sources: {len(todo)} to try; {tally['staged']} staged, {tally['open']} failed once, "
          f"{tally['by hand']} to look at by hand, {tally['not available']} not available, {len(todo) - sum(tally.values())} untried" + (" (archive refusing)" if refused >= 3 else ""))


def add(path):
    spec = importlib.util.spec_from_file_location("holdings", REPO / "scripts" / "holdings.py")
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    by, titles = h.held()
    squash = lambda t: re.sub(r"\W+", "", t.lower())
    rows = load()
    urls, names = {h.key(r["url"]) for r in rows if r["url"]}, {squash(r["title"]) for r in rows if len(squash(r["title"])) > 25}
    n = collections.Counter()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            u, t = h.key(r["url"]) if r["url"] else "", squash(r["title"])
            long = len(t) > 25
            if (u and u in by) or (long and t in titles):
                n["held"] += 1
            elif (u and u in urls) or (long and t in names):
                n["listed already"] += 1
            else:
                rows.append({**{k: r.get(k, "") for k in FIELDS[:7]}, "added": TODAY, "status": "open", "failures": "0"})
                urls.add(u)
                names.add(t)
                n["added"] += 1
    save(rows)
    print("missing-sources:", dict(n))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "add", "due", "counts"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--minutes", type=float, default=10)
    a = ap.parse_args()
    if a.cmd == "fetch":
        fetch(a.minutes)
    elif a.cmd == "add":
        add(a.file)
    elif a.cmd == "counts":
        rows = load()
        print(dict(collections.Counter(r["status"] for r in rows)), "no address:", sum(r["status"] == "open" and not r["url"] for r in rows))
    else:
        last = max(r["added"] for r in load())
        age = (dt.date.today() - dt.date.fromisoformat(last)).days
        print(f"{'DUE' if age >= 28 else 'not due'} - last review {last}")


if __name__ == "__main__":
    main()
