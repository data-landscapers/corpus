"""dataset-systems.py — check and apply rows of the sector systems dataset (documentation/sector-systems.md).

    python scripts/dataset-systems.py                       # check the master
    python scripts/dataset-systems.py --apply FILE --dry-run # check a country draft
    python scripts/dataset-systems.py --apply FILE           # add its rows, log them
    python scripts/dataset-systems.py --refill               # refill the derived columns
    python scripts/dataset-systems.py --counts               # countries by type, in use and piloted

One master holds every published sector. `--sector NAME`, for a sector not yet published, works on
outputs/datasets/sector-systems-NAME/ instead: it is built apart and joins when its 54 countries are done (R204).

A draft is a JSON list of rows keyed by metadata column. It leaves out `system_id` and the derived
columns, which the script fills, and gives `replaced_by` as a system_name in the draft or a held ID.
A row naming a held system_name in its country is refused: change a held row by hand and refill.
Several values in a cell are separated by `|`, main value first.
"""
import argparse, collections, csv, json, pathlib, re, sys

import datasets_lib as D

NAME = "sector-systems"
PUBLISHED = ("health", "education", "identity", "agriculture", "finance")     # the sectors the master holds
LOOK = D.ROOT / "lookups"
REQUIRED = ["country", "sector", "system_name", "system_type", "status", "latest_evidence", "confidence",
            "source_urls", "last_checked"]
DERIVED = ["country_name", "function", "developer", "developer_country", "licence_type"]
LIST_COLS = {"hosting_type": {"Government data centre", "Facility servers", "Commercial, in country",
                              "Commercial, abroad", "Unknown"}}
BY_SECTOR = ("service_level", "data_held")      # their values differ by sector: metadata.csv lists them
EMIS, REGULAR = "Education management (EMIS)", {"Each term or quarter", "Monthly or more often"}
DATES = ["latest_evidence", "sites_date", "people_date", "items_date", "last_checked"]
COUNTED = {"In use", "Rolling out"}


def lookup(name, key):
    with open(LOOK / name, encoding="utf-8-sig", newline="") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def parts(v):
    return [p.strip() for p in v.split("|")] if v else []


def fill(rows, countries, products, types):
    for r in rows:
        r["function"] = "|".join(dict.fromkeys(types[r["sector"], t] for t in parts(r["system_type"]) if (r["sector"], t) in types))
        r["country_name"] = countries.get(r["country"], "")
        known = [products[p] for p in parts(r.get("product", "")) if p in products]
        r["developer"] = "|".join(k["developer"] for k in known)
        r["developer_country"] = "|".join(dict.fromkeys(c for k in known for c in parts(k["developer_country"])))
        r["licence_type"] = "|".join(dict.fromkeys(k["licence_type"] for k in known))
        if known and not r.get("software_basis"):
            kinds = {k["licence_type"] for k in known}
            r["software_basis"] = ("Open source product" if kinds == {"Open source"} else
                                   "Unknown" if "Unknown" in kinds else "Licensed product")


def check(rows, countries, products, types, sectors):
    out = D.check(NAME, rows)
    values = {c: D.sector_values(NAME, c) for c in BY_SECTOR}
    ids = {r["system_id"]: r for r in rows}
    seen = {}
    for r in rows:
        k = r["system_id"] + " " + r["system_name"]
        bad = lambda m: out.append(f"{k}: {m}")
        for c in REQUIRED:
            if not r.get(c):
                bad(f"{c} is blank")
        for c, v in r.items():
            if v != v.strip() or "\n" in v or any(p == "" for p in parts(v)):
                bad(f"{c} has stray space, a line break or an empty value")
        if r["country"] not in countries:
            bad(f"country {r['country']!r}")
        if not r["system_id"].startswith(r["country"]):
            bad("ID is not the country's")
        if r["sector"] not in sectors:
            bad(f"sector {r['sector']!r}")
        for t in parts(r["system_type"]):
            if (r["sector"], t) not in types:
                bad(f"system_type {t!r}")
        for c, allowed in LIST_COLS.items():
            for v in parts(r.get(c, "")):
                if v not in allowed:
                    bad(f"{c} {v!r}")
        for c in BY_SECTOR:
            for v in parts(r.get(c, "")):
                if v not in values[c].get(r["sector"], ()):
                    bad(f"{c} {v!r} is not a value for {r['sector']}")
        if r.get("function", "") != "|".join(dict.fromkeys(types.get((r["sector"], t), "") for t in parts(r["system_type"]))):
            bad("function does not follow from system_type: run --refill")
        for c in DATES:
            if r.get(c) and not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", r[c]):
                bad(f"{c} {r[c]!r}")
        for c in ("start_year", "end_year"):
            if r.get(c) and not re.fullmatch(r"\d{4}", r[c]):
                bad(f"{c} {r[c]!r}")
        if r.get("sites_connected") and not (r["sites_connected"].isdigit() and r.get("sites_date")):
            bad("sites_connected must be a plain number with a sites_date")
        if r.get("people_registered") and not (r["people_registered"].isdigit() and r.get("people_date")):
            bad("people_registered must be a plain number with a people_date")
        if any(r.get(c) for c in ("items_registered", "items_unit", "items_date")) and not (
                r.get("items_registered", "").isdigit() and r.get("items_unit") and r.get("items_date")):
            bad("items_registered must be a plain number with an items_unit and an items_date")
        if r["status"] in COUNTED and r["latest_evidence"][:4] < "2020":
            bad(f"{r['status']} needs evidence from 2020 or later")
        if r["status"] == "Unconfirmed" and r["latest_evidence"][:4] >= "2020":
            bad("Unconfirmed, but its latest evidence is 2020 or later")
        if r.get("end_year") and r["status"] != "Discontinued":
            bad("end_year on a system not discontinued")
        if r.get("record_reach") and "Patient records" not in parts(r["system_type"]) \
                and "Hospital administration" not in parts(r["system_type"]):
            bad("record_reach is for patient records")
        if EMIS in parts(r["system_type"]) and r["status"] != "Planned" and (
                r.get("update_frequency") not in REGULAR or len(set(parts(r.get("data_held", "")))) < 2):
            bad("an EMIS is updated each term or more often and holds two kinds of data (sector-systems-education.md)")
        n = len(parts(r.get("supplier", "")))
        if r.get("supplier_country") and len(parts(r["supplier_country"])) != n:
            bad("supplier_country does not match supplier one for one")
        for c in parts(r.get("supplier_country", "")) + parts(r.get("hosting_country", "")):
            if not re.fullmatch(r"[A-Z]{3}|Unknown", c):
                bad(f"country code {c!r}")
        if r.get("replaced_by") and r["replaced_by"] not in ids:
            bad(f"replaced_by {r['replaced_by']!r} is no held ID")
        for u in parts(r["source_urls"]):
            if not u.startswith("http"):
                bad(f"source {u!r}")
        if len(r.get("description", "").split()) > 40:
            bad("description over 40 words")
        if r["confidence"] == "High" and len(parts(r["source_urls"])) < 2:
            bad("High confidence on one source")
        key = (r["country"], r["system_name"].casefold())
        for o in seen.get(key, ()):       # two sectors may each have a SIGRH; one source for both is one system
            if o["sector"] == r["sector"] or set(parts(o["source_urls"])) & set(parts(r["source_urls"])):
                bad(f"same name as {o['system_id']}")
        seen.setdefault(key, []).append(r)
    held = collections.defaultdict(set)
    for r in rows:
        for p in parts(r.get("product", "")):
            if p not in products:
                held[p].add(r["country"])
    out += [f"product {p!r} is used in {len(c)} countries: add it to lookups/system-products.csv"
            for p, c in held.items() if len(c) > 1]
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", help="a sector built apart; with --counts, the sector to count")
    ap.add_argument("--apply")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refill", action="store_true")
    ap.add_argument("--counts", action="store_true")
    a = ap.parse_args()
    global NAME
    if a.sector and a.sector not in PUBLISHED:
        NAME = f"sector-systems-{a.sector}"
    with open(LOOK / "countries.csv", encoding="utf-8-sig", newline="") as f:
        countries = {r["iso-3"]: r["country-name"] for r in csv.DictReader(f)}
    products = lookup("system-products.csv", "product")
    with open(LOOK / "system-types.csv", encoding="utf-8-sig", newline="") as f:
        types = {(r["sector"], r["system_type"]): r["function"] for r in csv.DictReader(f)}
    sectors = set(lookup("finance-sectors.csv", "sector_id")) | {s for s, _ in types}     # identity spans several spending sectors
    rows = D.read(NAME) if D.master_path(NAME).exists() else []
    # One run of numbers a country across the sectors' files, so an ID names one system wherever it is read.
    others = [r for n in sorted(p.name for p in D.DATASETS.glob("sector-systems*")) if n != NAME if D.master_path(n).exists() for r in D.read(n) + D.retired(n)]
    new = []
    if a.apply:
        cols = set(D.columns(NAME))
        for d in json.loads(pathlib.Path(a.apply).read_text(encoding="utf-8")):
            extra = set(d) - cols
            if extra or set(d) & set(DERIVED + ["system_id"]):
                sys.exit(f"{d.get('system_name')}: columns not for a draft: {sorted(extra) or 'derived or ID'}")
            r = {c: str(d.get(c, "") if d.get(c) is not None else "") for c in D.columns(NAME)}
            r["system_id"] = D.next_id(rows + new + others, r["country"], "system_id", NAME)
            new.append(r)
        by_name = {(r["country"], r["system_name"]): r["system_id"] for r in rows + new}
        for r in new:
            r["replaced_by"] = by_name.get((r["country"], r["replaced_by"]), r["replaced_by"])
    rows = sorted(rows + new, key=lambda r: r["system_id"])
    if a.apply or a.refill:
        fill(rows, countries, products, types)
    faults = check(rows, countries, products, types, sectors)
    print("\n".join(faults) or "clean")
    if a.counts:
        used, pilot = collections.defaultdict(set), collections.defaultdict(set)
        for r in rows:
            for t in parts(r["system_type"]):
                (used if r["status"] in COUNTED else pilot if r["status"] == "Pilot" else {t: set()})[t].add(r["country"])
        for _, t in sorted(k for k in types if a.sector in (None, k[0])):
            print(f"{t:36} in use {len(used[t]):2} {' '.join(sorted(used[t]))}   pilot only {' '.join(sorted(pilot[t] - used[t]))}")
    print(f"{len(rows)} rows, {len(new)} new")
    if faults:
        sys.exit(1)
    if (a.apply or a.refill) and not a.dry_run:
        D.write(NAME, rows)
        for r in new:
            D.log(NAME, r["system_id"], "add", f"{r['system_name']}, {r['status']}, {r['confidence']} confidence",
                  r["source_urls"], summary=f"{r['system_name']} added.")
        print("written")


if __name__ == "__main__":
    main()
