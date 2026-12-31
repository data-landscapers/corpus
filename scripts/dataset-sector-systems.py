#!/usr/bin/env python3
"""dataset-sector-systems.py — publish the sector systems dataset (documentation/sector-systems.md).

    python scripts/dataset-sector-systems.py        -> site/datasets/sector-systems/ (table, dated CSV, changes
                                                       CSV) and site/metadata/sector-systems-metadata.csv
    python scripts/dataset-sector-systems.py --check   says what would stop it, writes nothing

The Cyber incidents page with this dataset's columns, through dataset-cyber.py's `publish()`; the chart is its
own, because the rows are systems and not events. **It refuses to run until every country in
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
TITLE = "Health systems"
COLS = ("country", "system_name", "system_type", "status", "scale", "product", "owner", "supplier", "funder",
        "latest_evidence", "confidence")
FILTERS = ("country", "status", "system_type", "product", "licence_type", "confidence")
DETAIL = ("description", "other_names", "start_year", "end_year", "replaced_by", "sites_connected", "sites_date",
          "record_reach", "developer", "developer_country", "licence_type", "software_basis", "hosting_type",
          "hosting_country", "manager", "supplier_country", "implementer", "comments", "source_urls",
          "last_checked", "system_id")
LIVE = ("In use", "Rolling out")


def missing(rows: list[dict]) -> list[str]:
    """Sector and country pairs with no row."""
    with open(HERE.parent / "lookups" / "countries.csv", encoding="utf-8-sig", newline="") as f:
        every = {r["iso-3"] for r in csv.DictReader(f) if not r["iso-3"].startswith("X")}   # X.. are regions
    held = defaultdict(set)
    for r in rows:
        held[r["sector"]].add(r["country"])
    return [f"{s}: no row for {', '.join(sorted(every - have))}" for s, have in sorted(held.items()) if every - have]


def type_chart(rows: list[dict]) -> str:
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
        f'      <figcaption style="font-weight:700;margin-bottom:.4rem">Countries, of {total}, where we found each type of health system in use or rolling out (paler: a pilot only)</figcaption>',
        '      <ol style="list-style:none;margin:0;padding:0">', *items, '      </ol>', '    </figure>'])


def template() -> str:
    t = c.template()
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + ('<meta name="description" content="The information systems that run public health in 54 African '
                     'countries: what each does, where it is in use, and who owns, supplies and pays for it. '
                     'Searchable and downloadable.">\n') + t[end:]
    for old, new in (
        ("<title>Cyber incidents in Africa", "<title>Health information systems in Africa"),
        ("/datasets/cyber-incidents/", f"/datasets/{NAME}/"),
        ("Africa &mdash; cyber incidents", "Africa &mdash; health systems"),
        ("{records} incidents &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; 2026",
         "{records} systems &nbsp;·&nbsp; {countries} countries"),
        ("No incident matches", "No system matches"),
        ('data-sort="date:desc"', 'data-sort="country:asc"'),
        ('        <a class="btn btn--sm" href="charts/">Charts</a>\n', ""),
        ("../metadata/#cyber-incidents", "../metadata/#sector-systems"),
        ('      data-numeric="', '      data-multi="system_type,other_names,product,owner,manager,supplier,supplier_country,implementer,funder,hosting_type,hosting_country,developer_country"\n      data-numeric="'),
    ):
        t = c.swap(t, old, new)
    return t


def main() -> None:
    rows = c.d.dl.read(NAME)
    stop = missing(rows) + c.d.dl.check(NAME, rows)
    if "--check" in sys.argv or stop:
        print("\n".join(stop) or f"{NAME}: {len(rows)} rows, ready to publish")
        print(dict(Counter(r["status"] for r in rows)))
        raise SystemExit(1 if stop else 0)
    c.publish(NAME, TITLE, "system_name", "System", COLS, FILTERS, DETAIL, template(),
              ("Digital health", "Health information systems"), id_col="system_id", chart=type_chart(rows))


if __name__ == "__main__":
    main()
