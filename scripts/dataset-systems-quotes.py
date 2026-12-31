"""dataset-systems-quotes.py — test each quote in a sector systems country draft against its source.

    python scripts/dataset-systems-quotes.py GHA [education]

Reads prep/sector-systems/{ISO3}-evidence.csv. A source held in C:\\OSINT\\raw is read there, by its
`url:`; any other is fetched once and cached in prep/sector-systems/cache/. A quote matches when its
words appear in the source in order; an ellipsis splits it into pieces that must all appear. Writes
prep/sector-systems/{ISO3}-quotes.csv: found, not found, or unreadable. A match shows the words are
there, not that they support the claim: a reader settles that.
"""
import concurrent.futures as cf, csv, hashlib, html, pathlib, re, sqlite3, subprocess, sys, unicodedata, urllib.request

PREP = pathlib.Path(__file__).resolve().parent.parent / "prep" / "sector-systems"
RAW = pathlib.Path("C:/OSINT/raw")
INDEX = "C:/Research/index/raw.db"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def words(s):
    s = unicodedata.normalize("NFKD", html.unescape(s))
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in s if not unicodedata.combining(c)).lower()))


def norm(u):
    return re.sub(r"^https?://(www\.)?", "", u.strip().strip("\"'")).rstrip("/").lower()


def raw_index(wanted):
    """The held record for each URL, from RESEARCH's index: opening every file in raw/ took minutes."""
    con = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    return {norm(u): RAW / p for u, p in con.execute("SELECT url, path FROM docs WHERE url > ''") if norm(u) in wanted}


def fetch(url):
    c = PREP / "cache" / (hashlib.sha1(url.encode()).hexdigest() + ".txt")
    if c.exists():
        return c.read_text(encoding="utf-8")
    pmc = re.search(r"pmc[^ ]*/(PMC\d+)", url)
    get = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc[1]}/fullTextXML" if pmc else url
    try:
        with urllib.request.urlopen(urllib.request.Request(get, headers=UA), timeout=25) as r:
            b = r.read(40_000_000)
    except Exception:
        b = b""
    if len(b) < 3000:
        # Read-only text check: a government site with a broken certificate chain is still readable.
        b = subprocess.run(["curl", "-skL", "--compressed", "-m", "25", "-A", UA["User-Agent"], get],
                           capture_output=True).stdout
    if b[:5] == b"%PDF-":
        # This pdftotext cannot read a PDF from stdin.
        pdf = c.with_suffix(".pdf")
        pdf.write_bytes(b)
        t = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, timeout=90).stdout.decode("utf-8", "replace")
        pdf.unlink()
    else:
        t = re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", b.decode("utf-8", "replace"))
    if len(t) > 3000:
        c.write_text(t, encoding="utf-8")
    return t


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    global PREP
    iso = sys.argv[1]
    if len(sys.argv) > 2:
        PREP = PREP.with_name(f"sector-systems-{sys.argv[2]}")
    (PREP / "cache").mkdir(exist_ok=True)
    with open(PREP / f"{iso}-evidence.csv", encoding="utf-8-sig", newline="") as f:
        ev = list(csv.DictReader(f))
    urls = {r["source_url"] for r in ev}
    held = raw_index({norm(u) for u in urls})
    with cf.ThreadPoolExecutor(8) as ex:
        web = dict(zip(urls, ex.map(lambda u: "" if norm(u) in held else fetch(u), urls)))
    text = {u: words(held[norm(u)].read_text(encoding="utf-8", errors="replace") if norm(u) in held else web[u]) for u in urls}
    n = {}
    for r in ev:
        t = text[r["source_url"]]
        ps = [w for w in (words(p) for p in re.split(r"\.\.\.|…|\[[^\]]*\]", r["quote"])) if w]
        r["result"] = "unreadable" if len(t) < 300 else "found" if ps and all(p in t for p in ps) else "not found"
        r["where"] = held[norm(r["source_url"])].stem if norm(r["source_url"]) in held else "web"
        n[r["result"]] = n.get(r["result"], 0) + 1
    with open(PREP / f"{iso}-quotes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(ev[0]))
        w.writeheader()
        w.writerows(ev)
    print(iso, n)
    for r in ev:
        if r["result"] != "found":
            print(f"{r['result']:10} {r['system_name']} | {r['field']} | {r['claim'][:70]} | {r['quote'][:140]} | {r['source_url'][:90]}")


if __name__ == "__main__":
    main()
