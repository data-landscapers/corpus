#!/usr/bin/env python3
"""cyber-scan.py — the script gate of the cyber incidents step (DATASET-UPDATE.md; cyber-incidents.md).

Run from `scripts/.workroot/`, like `dataset-scan.py`.

    python scripts/cyber-scan.py                      # what is waiting
    python scripts/cyber-scan.py --packet             # new records and responses due, to prep/cyber-scan/
    python scripts/cyber-scan.py --apply [--dry-run]  # prep/cyber-scan/decisions.json
    python scripts/cyber-scan.py --seed               # mark every current candidate considered (baseline)

A record is a candidate if it carries `infra.cybersec`, or its title or hub_line matches TRIGGER.
It stays unconsidered until its slug is in `outputs/datasets/cyber-incidents/considered.txt`.
A row's official response is searched again 30 and 90 days after it was added.

decisions.json:
    {"considered": {"<slug>": "<one line>", ...},
     "new":     [{"fields": {<metadata column>: value}, "summary": "<for a reader>"}],
     "updates": [{"incident_id": "..", "changes": {column: full new value}, "summary": ".."}],
     "retire":  [{"incident_id": "..", "reason": ".."}],
     "checked": ["<incident_id whose official response was searched>"]}
`source_urls` is " | " separated; `incident_id`, `country_name`, `raw_slugs` and the dates the
row changed are set here.
"""
import csv, datetime, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vault_lib  # noqa: E402
import datasets_lib as dl  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
NAME = "cyber-incidents"
TITLE = "Cyber incidents"
LABEL = "organisation"      # the column that names a row; shutdown-scan.py reuses this file with its own
KEY = "incident_id"
DATE = "date"
WORK = dl.ROOT / "prep" / "cyber-scan"
SEEN = dl.DATASETS / NAME / "considered.txt"
DUE = "Official response due"
TRIGGER = re.compile(r"ransomware|cyber[- ]?(attack|incident|intrusion|heist|breach)|data (breach|leak|theft)|"
                     r"\bhack|defac|ddos|unauthori[sz]ed access|malware|cyberattaque|piratage|fuite de données|"
                     r"ataque cibern", re.I)


def norm(u):
    return re.sub(r"^https?://(www\.)?", "", u.strip().lower()).rstrip("/")


def records():
    for r in vault_lib.load_index(quiet=True):
        d, fm = r.get("d") or {}, r.get("fm") or {}
        if d.get("kind") == "source" and d.get("folder") == "raw":
            yield d.get("slug") or os.path.basename(r["path"])[:-3], r, fm


def candidates():
    out = {}
    for slug, r, fm in records():
        if str(fm.get("origin_status") or "").strip().lower() == "hold":
            continue
        if str(fm.get("published") or "")[:4] < "2026":
            continue
        if "infra.cybersec" in str(fm.get("topics") or "") or TRIGGER.search(
                f"{fm.get('title', '')} {fm.get('hub_line', '')}"):
            out[slug] = r
    return out


def seen():
    return set(SEEN.read_text(encoding="utf-8").split("\n")) if SEEN.exists() else set()


def pending():
    have = seen()
    return {s: r for s, r in sorted(candidates().items()) if s not in have}


def mark(slugs):
    have = seen()
    new = [s for s in dict.fromkeys(slugs) if s not in have]
    if new:
        with open(SEEN, "a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(new) + "\n")
    return len(new)


def due(rows, today):
    with open(dl.LOG, encoding="utf-8", newline="") as f:
        log = [x for x in csv.DictReader(f) if x["dataset"] == NAME]
    base = min((x["date"] for x in log if x["action"] == "import"), default="")
    added = {x["record"]: x["date"] for x in log if x["action"] == "add"}
    out = []
    for r in rows:
        start = datetime.date.fromisoformat(added.get(r[KEY], base))
        for days in (30, 90):
            at = start + datetime.timedelta(days)
            if at <= today and r["response_checked"] < at.isoformat():
                out.append(r)
                break
    return out


def packet():
    c, rows = pending(), dl.read(NAME)
    d = due(rows, datetime.date.today())
    WORK.mkdir(parents=True, exist_ok=True)
    out = [f"# {TITLE} packet", "", "## Held rows", ""]
    out += [f"- {r[KEY]} | {r[LABEL]} | {r[DATE]} | {r.get('status') or r.get('stage', '')} | {r['summary']}".replace(" |  | ", " | ")
            for r in rows]
    out += ["", f"## {DUE} ({len(d)})", ""]
    out += [f"- {r[KEY]} | {r[LABEL]} | now: {r['official_response']}" for r in d]
    out += ["", f"## New records ({len(c)}): slug, then title, summary and file", ""]
    for s, r in c.items():
        fm = r["fm"]
        out += [f"- {s}", f"  {fm.get('title', '')} — {str(fm.get('hub_line') or '')[:300]}", f"  {r['path']}"]
    p = WORK / "packet.md"
    p.write_text("\n".join(out), encoding="utf-8")
    print(f"{p.relative_to(dl.ROOT)}: {len(c)} record(s), {len(d)} {DUE.lower()}")


def apply(dry):
    f = WORK / "decisions.json"
    dec = json.loads(f.read_text(encoding="utf-8"))
    today = datetime.date.today().isoformat()
    rows = dl.read(NAME)
    by = {r[KEY]: r for r in rows}
    cols = dl.columns(NAME)
    slug_of = {norm(str(fm["url"])): s for s, _, fm in records() if fm.get("url")}
    with open(dl.ROOT / "lookups" / "countries.csv", encoding="utf-8-sig") as fh:
        names = {x["iso-3"]: x["country-name"] for x in csv.DictReader(fh)}
    fixed = {KEY, "country_name", "raw_slugs", "last_updated"}
    problems, logs, touched = [], [], []
    missing = [s for s in pending() if s not in dec.get("considered", {})]
    if missing:
        problems.append(f"{len(missing)} record(s) without an outcome, e.g. {missing[:3]}")
    for n in dec.get("new", []):
        fl = {k: str(v).strip() for k, v in n["fields"].items() if k not in fixed}
        if set(fl) - set(cols) or fl.get("country") not in names or not str(n.get("summary", "")).strip():
            problems.append(f"new row {fl.get(LABEL)}: unknown column, bad country or no summary")
            continue
        if any(r["country"] == fl["country"] and r[LABEL].lower() == fl.get(LABEL, "").lower()
               for r in rows):
            print(f"POSSIBLE DUPLICATE {fl['country']} {fl.get(LABEL)}")
        r = {c: fl.get(c, "") for c in cols}
        r[KEY] = dl.next_id(rows, r["country"], id_col=KEY, name=NAME)
        if "response_checked" in cols:
            r["response_checked"] = today
        rows.append(r)
        by[r[KEY]] = r
        touched.append(r)
        logs.append((r[KEY], "add", n["summary"].strip()))
    for u in dec.get("updates", []):
        r, ch = by.get(u.get(KEY)), u.get("changes", {})
        if r is None or set(ch) - set(cols) or set(ch) & fixed or not str(u.get("summary", "")).strip():
            problems.append(f"update {u.get(KEY)}: no such row, bad column or no summary")
            continue
        r.update({k: str(v).strip() for k, v in ch.items()})
        touched.append(r)
        logs.append((r[KEY], "modify", u["summary"].strip()))
    for r in touched:
        urls = [x.strip() for x in r["source_urls"].split("|") if x.strip()]
        if not urls:
            problems.append(f"{r[KEY]}: no source")
        r["source_urls"] = " | ".join(dict.fromkeys(urls))
        r["raw_slugs"] = " | ".join(dict.fromkeys(slug_of[norm(x)] for x in urls if norm(x) in slug_of))
        r["country_name"], r["last_updated"] = names.get(r["country"], ""), today
    for r in rows:      # a source cited before it was ingested gets its catalogue link once it is in raw/
        found = [slug_of[norm(x)] for x in r["source_urls"].split("|") if norm(x) in slug_of]
        held = [x.strip() for x in r["raw_slugs"].split("|") if x.strip()]
        r["raw_slugs"] = " | ".join(dict.fromkeys(held + found))
    for i in dec.get("checked", []):
        if i in by and "response_checked" in cols:
            by[i]["response_checked"] = today
        else:
            problems.append(f"checked {i}: no such row")
    gone = [(by[x[KEY]], x["reason"]) for x in dec.get("retire", []) if x.get(KEY) in by]
    problems += dl.check(NAME, rows)
    if problems:
        sys.exit("\n".join(problems) + "\nnothing written")
    print(f"{len(logs)} row change(s), {len(gone)} retired, {len(dec.get('considered', {}))} record(s)")
    if dry:
        return
    for r, reason in gone:
        rows = dl.retire(NAME, rows, r[KEY], reason, id_col=KEY)
        logs.append((r[KEY], "retire", reason))
    rows.sort(key=lambda r: (r["country"], r[KEY]))
    dl.write(NAME, rows)
    for i, action, summary in reversed(logs):
        dl.log(NAME, i, action, summary, by[i]["source_urls"], date=today, summary=summary)
    print(f"{mark(dec.get('considered', {}))} slug(s) marked considered")
    n = 1
    while (WORK / f"applied-{today}-{n}.json").exists():
        n += 1
    f.replace(WORK / f"applied-{today}-{n}.json")


def main():
    a = sys.argv[1:]
    if "--packet" in a:
        packet()
    elif "--apply" in a:
        apply("--dry-run" in a)
    elif "--seed" in a:
        print(f"{mark(candidates())} slug(s) marked considered")
    else:
        print(f"{NAME}: {len(pending())} unconsidered record(s), "
              f"{len(due(dl.read(NAME), datetime.date.today()))} {DUE.lower()}")


if __name__ == "__main__":
    main()
