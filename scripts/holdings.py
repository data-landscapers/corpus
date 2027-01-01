#!/usr/bin/env python3
"""holdings.py — lists of what exists in a class of evidence, each line marked held or not (R223).

    python scripts/holdings.py research            # rebuild lookups/holdings-research.csv from Crossref
    python scripts/holdings.py funders             # rebuild lookups/holdings-funders.csv from the World Bank and UNECA
    python scripts/holdings.py match               # mark every list against the catalogue again
    python scripts/holdings.py counts              # listed, held, not held, unfetchable, by class and year

The classes are the three the first recall test found thinnest (`documentation/missing-sources.md`). `holdings-regulators.csv` is
gathered by hand, a line a body a year; `match` marks it like the rest.

A line is one document that exists. `status` is `held`, `not held`, `unfetchable` (tried and refused,
set by hand or by the backfill, never by this script) or, for a regulator, `none found` (looked for,
no such report). A rebuild keeps every `unfetchable` and every hand-written `note`.
"""
import collections, concurrent.futures as cf, csv, datetime, html, json, os, pathlib, re, sys, time
import urllib.parse, urllib.request

REPO = pathlib.Path(os.path.dirname(os.path.abspath(__file__))).parent
OSINT = pathlib.Path("C:/OSINT")
FILES = {k: REPO / "lookups" / f"holdings-{k}.csv" for k in ("research", "funders", "regulators")}
FIELDS = ["id", "country", "body", "year", "type", "title", "url", "status", "held_as", "checked", "note"]
FIRST = 2020

SUBJECTS = ["digital identity", "national ID biometric", "civil registration digital", "data protection law",
            "data privacy", "data governance", "digital public infrastructure", "digital government", "e-government",
            "mobile money regulation", "digital payments", "digital financial inclusion", "digital transformation public sector",
            "artificial intelligence policy", "artificial intelligence governance", "cybersecurity policy", "cybercrime law",
            "internet shutdown", "data localisation", "digital health information system", "electronic medical records",
            "DHIS2", "digital economy policy", "digital trade", "digital divide", "digital sovereignty", "open data",
            "digital surveillance", "digital rights", "broadband policy", "data centre", "digital taxation", "platform regulation",
            "education management information system", "e-procurement", "health data interoperability"]
BY_COUNTRY = ["digital transformation", "digital identity", "data protection privacy", "e-government", "mobile money",
              "artificial intelligence", "cybersecurity", "digital health information system", "internet", "digital economy"]
SUBJECT = re.compile(r"digital|\bdata (protect|priva|gover|local|cent|shar|sover|justice)|\bprivacy\b|e-?gov|biometric|mobile money|"
                     r"artificial intelligence|\bAI\b|cyber|internet|\bopen data|\bICTs?\b|electronic (medical|health|patient)|"
                     r"information systems?\b|DHIS|e-?health|e-?procurement|fintech|broadband|interoperab|surveillance|online|platform", re.I)
OUT = re.compile(r"^(correction|erratum|retract|review for|author response|decision letter|supplement|figure|table) ?|"
                 r"african[- ]american|african swine|peer review", re.I)
WB_TERMS = ["digital", "identification", "e-government", "ICT", "connectivity", "information system", "data", "regional communications infrastructure"]
WB_NAME = re.compile(r"digital|\bICT\b|identif|\be-?gov|connectiv|broadband|communications infra|statistic|\bdata\b|information system|cyber|"
                     r"numérique|\bID\b|GovTech|technology", re.I)
WB_DOCS = {"Project Appraisal Document", "Implementation Status and Results Report", "Implementation Completion and Results Report",
           "Implementation Completion Report Review", "Project Paper", "Aide Memoire", "Program Document",
           "Project Performance Assessment Report", "Project Information Document"}


def get(url, tries=6):
    err = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client/1.0"}), timeout=60) as f:
                return json.load(f)
        except Exception as e:                       # a refused page is retried, then named, never silently lost
            err = e
            time.sleep(5 * 2 ** k)
    print("failed:", url[:140], err, file=sys.stderr)
    return {}


def countries():
    with open(REPO / "lookups" / "country-reference.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(OSINT / "lookups" / "countries.csv", encoding="utf-8-sig", newline="") as f:
        return {r["iso-3"]: r["country-name"] for r in csv.DictReader(f)}, rows


NAMES = {"COD": r"DR Congo|D\.?R\.?C\b|Democratic Republic of (the )?Congo", "COG": r"Republic of (the )?Congo|Congo[- ]Brazzaville",
         "CIV": r"C[oô]te d.Ivoire|Ivory Coast", "CPV": r"Cabo Verde|Cape Verde", "SWZ": r"Eswatini|Swaziland",
         "GMB": r"Gambia", "TZA": r"Tanzania|Zanzibar", "NER": r"\bNiger\b", "GIN": r"\bGuin(ea|ée)\b(?! ?-?(Bissau|Ecua))",
         "GNB": r"Guin[eé]a?e?[- ]Bissau", "GNQ": r"Equatorial Guinea", "STP": r"S[aã]o Tom[eé]", "SSD": r"South Sudan",
         "SDN": r"(?<!South )\bSudan", "MLI": r"\bMali\b", "TCD": r"\bChad\b|\bTchad\b", "ZAF": r"South Africa", "CAF": r"Central African Republic"}


def places():
    iso, _ = countries()
    return {k: re.compile(NAMES.get(k) or rf"\b{re.escape(n)}", re.I) for k, n in iso.items() if k[0] != "X"}, iso


def where(title, pats):
    hit = [k for k, p in pats.items() if p.search(title)]
    if len(hit) == 1:
        return hit[0]
    return "XAF" if hit or re.search(r"\bafri(ca|que|can)|sub-saharan|\bSADC\b|ECOWAS|\bEAC\b|Maghreb", title, re.I) else ""


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(html.unescape(t or "")))).strip()


def research():
    pats, iso = places()
    asks = [(f"{s} Africa", 1000) for s in SUBJECTS] + [(f"{s} {iso[k]}", 100) for k in pats for s in BY_COUNTRY]
    seen = {}

    def ask(q, rows):
        time.sleep(1)                                # Crossref's public pool: one at a time, about one a second
        u = "https://api.crossref.org/works?" + urllib.parse.urlencode({
            "query.title": q, "filter": f"from-pub-date:{FIRST}-01-01", "rows": rows,
            "select": "DOI,title,type,published,container-title,publisher,is-referenced-by-count"})
        return get(u).get("message", {}).get("items", [])
    for q, n in asks:
        for it in ask(q, n):
            t = clean((it.get("title") or [""])[0])
            if it["DOI"].lower() in seen or not t or OUT.search(t) or not SUBJECT.search(t):
                continue
            if it.get("type") not in {"journal-article", "book-chapter", "book", "monograph", "report", "posted-content",
                                      "proceedings-article", "dissertation", "edited-book"}:
                continue
            c = where(t, pats)
            if c:
                seen[it["DOI"].lower()] = {
                    "id": it["DOI"].lower(), "country": c, "body": clean((it.get("container-title") or [it.get("publisher", "")])[0]),
                    "year": (it.get("published", {}).get("date-parts") or [[""]])[0][0], "type": it["type"], "title": t,
                    "url": "https://doi.org/" + it["DOI"].lower(), "note": f"cited {it.get('is-referenced-by-count', 0)}"}
    one = {}                                         # a preprint and its article share a title: the most cited stands
    for r in sorted(seen.values(), key=lambda r: -int(r["note"].split()[1])):
        one.setdefault(re.sub(r"\W+", "", r["title"].lower()), r)
    save("research", one.values())


def funders():
    pats, iso = places()
    proj, out = {}, []
    for reg in ("Western and Central Africa", "Eastern and Southern Africa", "Middle East and North Africa", "Africa"):
        for term in WB_TERMS:
            os_, total = 0, 1
            while os_ < total:
                d = get("https://search.worldbank.org/api/v2/projects?" + urllib.parse.urlencode({
                    "format": "json", "rows": 100, "os": os_, "regionname_exact": reg, "qterm": term,
                    "fl": "id,project_name,countryname,countryshortname,boardapprovaldate,closingdate"}))
                total = int(d.get("total") or 0)
                for p in (d.get("projects") or {}).values():
                    if WB_NAME.search(p.get("project_name", "")) and (p.get("boardapprovaldate") or "9")[:4] >= "2012":
                        proj[p["id"]] = p
                os_ += 100

    def docs(pid):
        d = get("https://search.worldbank.org/api/v3/wds?" + urllib.parse.urlencode({
            "format": "json", "rows": 500, "proid": pid, "fl": "docdt,docty,projectid,display_title,url,count"}))
        return pid, [v for k, v in (d.get("documents") or {}).items() if k.startswith("D") and v.get("docty") in WB_DOCS]
    with cf.ThreadPoolExecutor(4) as ex:
        for pid, ds in ex.map(docs, sorted(proj)):
            p = proj[pid]
            named = f"{p.get('countryname')} {p.get('countryshortname')} {p['project_name']}"
            c = where(named.replace("Republic of Congo", "Congo-Brazzaville") if "Democratic" not in named else named, pats)
            if not c:                                # Middle East and North Africa holds countries outside Africa
                continue
            for v in ds:
                year = (v.get("docdt") or "")[:4]
                if year >= str(FIRST):
                    out.append({"id": v["id"], "country": c, "body": "World Bank", "year": year, "type": v["docty"],
                                "title": clean(str(v.get("display_title") or p["project_name"])),
                                "url": (v.get("url") or "").replace("http://", "https://"), "note": pid})
    print(f"{len(proj)} project(s), {len(out)} World Bank document(s)")
    out += uneca(pats)
    save("funders", out)


def uneca(pats):
    """The Economic Commission for Africa's own repository, by title."""
    out = {}
    for q in ("digital", "data governance", "e-commerce", "artificial intelligence", "cybersecurity", "digital identity", "digital trade", "ICT"):
        page, pages = 0, 1
        while page < pages and page < 10:
            d = get("https://repository.uneca.org/server/api/discover/search/objects?" + urllib.parse.urlencode(
                {"query": f"dc.title:({q})", "dsoType": "item", "size": 100, "page": page}))
            res = (d.get("_embedded") or {}).get("searchResult") or {}
            pages, page = (res.get("page") or {}).get("totalPages", 0), page + 1
            for o in (res.get("_embedded") or {}).get("objects", []):
                it = o["_embedded"]["indexableObject"]
                t, md = clean(it.get("name", "")), it.get("metadata") or {}
                year = ((md.get("dc.date.issued") or md.get("dc.date") or [{}])[0].get("value") or "")[:4]
                if ((md.get("dc.type") or [{}])[0].get("value") or "").lower() == "press release":
                    continue
                if year.isdigit() and int(year) >= FIRST and SUBJECT.search(t) and it.get("handle"):
                    out[it["handle"]] = {"id": it["handle"], "country": where(t, pats) or "XAF", "body": "UNECA", "year": year,
                                         "type": ((md.get("dc.type") or [{}])[0].get("value") or "").lower(), "title": t,
                                         "url": "https://hdl.handle.net/" + it["handle"], "note": ""}
    print(f"{len(out)} UNECA document(s)")
    return list(out.values())


def key(u):
    """An address as the raw index writes it; a World Bank document by its number, however it is linked."""
    m = re.search(r"worldbank\.org/.*?/(\d{15,18})(?:/|$)", u)
    if m:
        return "wb:" + m.group(1)
    m = re.search(r"(10\.\d{4,9}/[^\s?#]+)", u)
    if m:
        return "doi:" + m.group(1).lower().rstrip("/.")
    return re.sub(r"^https?://(www\.)?", "", u.strip()).lower().rstrip("/")


def held():
    by, titles = {}, {}
    with open(OSINT / "lookups" / "raw-url-index.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            by[key(r["url_normalized"])] = r["file"]
    with open(REPO / "outputs" / "catalogue" / "raw-catalogue.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            t = re.sub(r"\W+", "", clean(r["title"]).lower())
            if len(t) > 25:
                titles[t] = r["url"]
            if r["url"]:
                by.setdefault(key(r["url"]), r["url"])
    return by, titles


def mark(rows):
    by, titles = held()
    today = datetime.date.today().isoformat()
    for r in rows:
        t = re.sub(r"\W+", "", r["title"].lower())
        if r.get("status") == "none found":          # its address is the page that was looked at
            continue
        got = (by.get(key(r["url"])) if r["url"] else "") or (titles.get(t, "") if len(t) > 25 else "")
        new = "held" if got else r["status"] if r.get("status") == "unfetchable" else "not held"
        if (r.get("status"), r.get("held_as", "")) != (new, got) or not r.get("checked"):
            r["status"], r["held_as"], r["checked"] = new, got, today
    return rows


def load(k):
    if not FILES[k].exists():
        return []
    with open(FILES[k], encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(k, rows):
    old = {r["id"]: r for r in load(k)}
    rows = [dict(r, status=old.get(r["id"], {}).get("status", ""), checked=old.get(r["id"], {}).get("checked", ""),
                 held_as=old.get(r["id"], {}).get("held_as", "")) for r in rows]
    rows = sorted(mark(rows), key=lambda r: (r["country"], r["body"], str(r["year"]), r["id"]))
    with open(FILES[k], "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)
    print(f"{FILES[k].name}: {len(rows)} line(s), {dict(collections.Counter(r['status'] for r in rows))}")


def counts():
    for k in FILES:
        rows = load(k)
        if rows:
            print(f"{k}: {len(rows)} listed, {dict(collections.Counter(r['status'] for r in rows))}")
            for y in sorted({r["year"] for r in rows}):
                n = [r for r in rows if r["year"] == y]
                print(f"   {y}: {sum(r['status'] == 'held' for r in n)} of {len(n)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "research":
        research()
    elif cmd == "funders":
        funders()
    elif cmd == "match":
        for name in FILES:
            if FILES[name].exists():
                save(name, load(name))
    elif cmd == "counts":
        counts()
    else:
        sys.exit(__doc__)
