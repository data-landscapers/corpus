#!/usr/bin/env python3
"""dataset-sector-systems.py — publish the sector systems dataset (documentation/sector-systems.md).

    python scripts/dataset-sector-systems.py        -> site/datasets/sector-systems/ (Health systems: table, dated CSV,
                                                       changes CSV) and site/metadata/sector-systems-metadata.csv;
                                                       the same for sector-systems-education (Education systems)
    python scripts/dataset-sector-systems.py --check   says what would stop it, writes nothing

The Cyber incidents page with this dataset's columns, through dataset-cyber.py's `publish()`; the chart is its
own, because the rows are systems and not events. Each sector has a page of its own, since the columns differ. **It refuses to run until every country in
lookups/countries.csv has a row in every sector the master holds** (Bill, 2026-12-31, R204): a sector is
published whole. A country where no system was found needs that said, so it stops here too.
"""
import csv, importlib.util, pathlib, sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("dataset_cyber", HERE / "dataset-cyber.py")
c = importlib.util.module_from_spec(_s)
_s.loader.exec_module(c)

NAME = "sector-systems"
EDUCATION = "sector-systems-education"
# name -> (title, what the chart counts, page title, heading, meta description, metadata anchor, keywords)
PAGES = {
    NAME: ("Health systems", "health system", "Health information systems in Africa", "health systems",
           "The information systems that run public health in 54 African countries: what each does, where it is in use, "
           "and who owns, supplies and pays for it. Searchable and downloadable.", "health-systems",
           ("Digital health", "Health information systems")),
    EDUCATION: ("Education systems", "education system", "Education information systems in Africa", "education systems",
                "The information systems that run public education in 54 African countries: which have a working EMIS and which "
                "only a yearly school census, what each system holds, and who runs, supplies and pays for it. "
                "Searchable and downloadable.", "education-systems",
                ("Education management information systems", "School census")),
}
COLS = ("country", "system_name", "system_type", "status", "scale", "product", "owner", "supplier", "funder",
        "latest_evidence", "confidence")
FILTERS = ("country", "status", "system_type", "product", "licence_type", "confidence")
DETAIL = ("description", "other_names", "start_year", "end_year", "replaced_by", "sites_connected", "sites_date",
          "record_reach", "developer", "developer_country", "licence_type", "software_basis", "hosting_type",
          "hosting_country", "manager", "supplier_country", "implementer", "comments", "source_urls",
          "last_checked", "system_id")
LIVE = ("In use", "Rolling out")


def shape(name: str) -> tuple:
    """The columns, filters and detail of one sector's table."""
    if name == NAME:
        return COLS, FILTERS, DETAIL
    cols = tuple(x for c_ in COLS for x in ((c_, "update_frequency", "data_held") if c_ == "status" else (c_,)) if x != "scale")
    filters = ("country", "status", "system_type", "update_frequency", "data_held", "education_level", "product", "confidence")
    return cols, filters, tuple(x for c_ in DETAIL for x in (("scale", "education_level", "record_level") if c_ == "record_reach" else (c_,)))


def missing(rows: list[dict]) -> list[str]:
    """Sector and country pairs with no row."""
    with open(HERE.parent / "lookups" / "countries.csv", encoding="utf-8-sig", newline="") as f:
        every = {r["iso-3"] for r in csv.DictReader(f) if not r["iso-3"].startswith("X")}   # X.. are regions
    held = defaultdict(set)
    for r in rows:
        held[r["sector"]].add(r["country"])
    return [f"{s}: no row for {', '.join(sorted(every - have))}" for s, have in sorted(held.items()) if every - have]


def type_chart(rows: list[dict], what: str) -> str:
    """Countries with each type of system in use or rolling out, and those with a pilot only. Plain HTML."""
    live, pilot = defaultdict(set), defaultdict(set)
    for r in rows:
        for t in r["system_type"].split("|"):
            if r["status"] in LIVE:
                live[t].add(r["country"])
            elif r["status"] == "Pilot":
                pilot[t].add(r["country"])
    kinds = sorted(set(live) | set(pilot), key=lambda t: (-len(live[t]), t))
    total = len({r["country"] for r in rows})
    items = []
    for t in kinds:
        n, p = len(live[t]), len(pilot[t] - live[t])
        tip = f"{t}: in use or rolling out in {n} countries" + (f", pilot only in {p} more" if p else "")
        items.append(
            f'        <li title="{tip}" style="display:grid;grid-template-columns:minmax(8rem,16rem) 1fr;gap:.6rem;align-items:center;margin:3px 0">'
            f'<span style="font:13px var(--mono);color:var(--ink-light);text-align:right">{t}</span>'
            f'<span style="display:flex;align-items:center;gap:2px"><span style="width:{84 * n / total:.1f}%;height:18px;background:var(--accent)"></span>'
            f'<span style="width:{84 * p / total:.1f}%;height:18px;background:var(--accent);opacity:.35"></span>'
            f'<span style="font:13px var(--mono);color:var(--ink-light);padding-left:.4rem">{n}{f" + {p}" if p else ""}</span></span></li>')
    return "\n".join([
        '    <style>.mat-movement-page .mat-move-wrap > .dl-datatable { margin-top: .5rem; }</style>',
        '    <figure style="margin:.5rem 0 0;padding-bottom:.5rem;border-bottom:2px solid var(--accent)">',
        f'      <figcaption style="font-weight:700;margin-bottom:.4rem">Countries, of {total}, where we found each type of {what} in use or rolling out (paler: a pilot only)</figcaption>',
        '      <ol style="list-style:none;margin:0;padding:0">', *items, '      </ol>', '    </figure>'])


def template(name: str) -> str:
    _, _, head, crumb, about, anchor, _ = PAGES[name]
    t = c.template()
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + f'<meta name="description" content="{about}">\n' + t[end:]
    for old, new in (
        ("<title>Cyber incidents in Africa", f"<title>{head}"),
        ("/datasets/cyber-incidents/", f"/datasets/{name}/"),
        ("Africa &mdash; cyber incidents", f"Africa &mdash; {crumb}"),
        ("{records} incidents &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; 2026",
         "{records} systems &nbsp;·&nbsp; {countries} countries"),
        ("No incident matches", "No system matches"),
        ('data-sort="date:desc"', 'data-sort="country:asc"'),
        ("../metadata/#cyber-incidents", f"../metadata/#{anchor}"),
        ('      data-numeric="', '      data-multi="system_type,education_level,data_held,other_names,product,owner,manager,supplier,supplier_country,implementer,funder,hosting_type,hosting_country,developer_country"\n      data-numeric="'),
    ):
        t = c.swap(t, old, new)
    return t


def main() -> None:
    code = 0
    for name, (title, what, *_, keywords) in PAGES.items():
        rows = c.d.dl.read(name)
        if not rows:
            print(f"{name}: nothing collected yet")
            continue
        stop = missing(rows) + c.d.dl.check(name, rows)
        if "--check" in sys.argv or stop:
            print("\n".join(stop) or f"{name}: {len(rows)} rows, ready to publish")
            print(dict(Counter(r["status"] for r in rows)))
            code |= bool(stop)
            continue
        cols, filters, detail = shape(name)
        c.publish(name, title, "system_name", "System", cols, filters, detail, template(name), keywords,
                  id_col="system_id", chart=type_chart(rows, what))
    raise SystemExit(code)


if __name__ == "__main__":
    main()
