#!/usr/bin/env python3
"""dataset-sector-systems.py — publish the sector systems dataset (documentation/sector-systems.md).

    python scripts/dataset-sector-systems.py        -> site/datasets/sector-systems/ (table, dated CSV, changes CSV) and
                                                       site/metadata/sector-systems-metadata.csv; and a page forwarding
                                                       /datasets/sector-systems-education/, which had its own until 2027-01-01
    python scripts/dataset-sector-systems.py --check   says what would stop it, writes nothing

One table for every published sector, with a `sector` column *(Bill, 2027-01-01)*, through dataset-cyber.py's
`publish()`. The download adds `last_updated`, `update_reason` and `revision_details` to the master, read from the
change log as the data centres table's are. **It refuses to run until every country in lookups/countries.csv has a
row in every sector the master holds** (Bill, 2026-12-31, R204): a sector is published whole. A country where no
system was found needs that said, so it stops here too.
"""
import csv, importlib.util, pathlib, sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("dataset_cyber", HERE / "dataset-cyber.py")
c = importlib.util.module_from_spec(_s)
_s.loader.exec_module(c)
d = c.d

NAME = "sector-systems"
TITLE = "Sector systems"
ABOUT = ("The information systems that run public health and education in 54 African countries: what each does, where it is "
         "in use, and who runs, supplies and pays for it. Searchable and downloadable.")
# sector -> (label, colour on the page's chart, the day its first edition was published). The log names no row of a
# first edition, so a row it never names is new on that day.
SECTORS = {"health": ("Health", "var(--accent)", "2026-12-31"), "education": ("Education", "#1A63A8", "2026-12-31")}
COLS = ("country", "sector", "last_updated", "update_reason", "system_name", "system_type", "status", "product",
        "manager", "funder", "confidence")   # one more column puts the page over lint-page-weight.py's ceiling
FILTERS = ("sector", "country", "status", "function", "system_type", "service_level", "update_frequency", "data_held",
           "product", "licence_type", "confidence")
DETAIL = ("revision_details", "description", "other_names", "function", "latest_evidence", "start_year", "end_year", "replaced_by",
          "scale", "sites_connected", "sites_date", "service_level", "update_frequency", "data_held", "record_level", "record_reach",
          "developer", "developer_country", "licence_type", "software_basis", "hosting_type", "hosting_country", "owner",
          "supplier", "supplier_country", "implementer", "comments", "source_urls", "last_checked", "system_id")
MULTI = ("system_type,function,service_level,data_held,other_names,product,developer,licence_type,owner,manager,supplier,supplier_country,"
         "implementer,funder,hosting_type,hosting_country,developer_country")
LIVE = ("In use", "Rolling out")
UPDATE_META = [dict(m, guidance=g) for m, g in zip(d.UPDATE_META, (
    "A check that changes nothing moves last_checked and not this.",
    "A system in its sector's first edition and not changed since is new.",
    d.UPDATE_META[2]["guidance"]))]

# The Charts button goes to the section of the sector the table is filtered to.
CHARTS_LINK = """<script>
(function () {
  var a = document.querySelector('.dl-datatable a[href="charts/"]');
  if (!a) return;
  function aim() {
    var s = document.querySelector('.dt-filter[aria-label="Filter by sector"]');
    a.setAttribute('href', 'charts/' + (s && s.value ? '#' + s.value : ''));
  }
  ['pointerenter', 'pointerdown', 'focus', 'click'].forEach(function (e) { a.addEventListener(e, aim); });
})();
</script>
</body>"""

FORWARD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved — Data Landscapers</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{url}">
</head>
<body>
<p>This page has moved <a href="{url}">here</a>.</p>
</body>
</html>
"""


def missing(rows: list[dict]) -> list[str]:
    """Sector and country pairs with no row, and a sector this page does not know."""
    with open(HERE.parent / "lookups" / "countries.csv", encoding="utf-8-sig", newline="") as f:
        every = {r["iso-3"] for r in csv.DictReader(f) if not r["iso-3"].startswith("X")}   # X.. are regions
    held = defaultdict(set)
    for r in rows:
        held[r["sector"]].add(r["country"])
    return ([f"{s}: no row for {', '.join(sorted(every - have))}" for s, have in sorted(held.items()) if every - have]
            + [f"{s}: add it to SECTORS" for s in held if s not in SECTORS])


def updates(row: dict, log: list[dict]) -> dict:
    """The three update columns of one row, from its own log rows, newest first."""
    if not log:
        return {"last_updated": SECTORS[row["sector"]][2], "update_reason": "new", "revision_details": ""}
    return d.update_fields(row, log)


def download(rows: list[dict], meta: list[dict]) -> bytes:
    by = defaultdict(list)
    for r in d.all_changes(NAME):
        by[r["record"]].append(r)
    return d.with_bom(d.dl._csv_text([m["column"] for m in meta],
                                     [{**r, **updates(r, by[r["system_id"]])} for r in rows]).encode("utf-8"))


def function_chart(rows: list[dict]) -> str:
    """Countries with a system of each function in use or rolling out, a bar for each sector. Plain HTML."""
    live = defaultdict(set)
    for r in rows:
        for f in r["function"].split("|"):
            if r["status"] in LIVE:
                live[f, r["sector"]].add(r["country"])
    total = len({r["country"] for r in rows})
    kinds = sorted({f for f, _ in live}, key=lambda f: (-sum(len(live[f, s]) for s in SECTORS), f))
    items = []
    for f in kinds:
        tip = f"{f}: " + ", ".join(f"{label.lower()} in {len(live[f, s])} countries" for s, (label, *_) in SECTORS.items())
        bars = "".join(
            f'<span style="display:flex;align-items:center"><span style="width:{84 * len(live[f, s]) / total:.1f}%;height:9px;background:{colour}"></span>'
            f'<span style="font:11px/11px var(--mono);color:var(--ink-light);padding-left:.4rem">{len(live[f, s])}</span></span>'
            for s, (_, colour, _) in SECTORS.items() if live[f, s])
        items.append(
            f'        <li title="{tip}" style="display:grid;grid-template-columns:minmax(8rem,16rem) 1fr;gap:.6rem;align-items:center;margin:4px 0">'
            f'<span style="font:13px var(--mono);color:var(--ink-light);text-align:right">{f}</span><span>{bars}</span></li>')
    key = " &nbsp; ".join(f'<span style="display:inline-block;width:.7em;height:.7em;background:{colour}"></span> {label}'
                          for label, colour, _ in SECTORS.values())
    return "\n".join([
        '    <style>.mat-movement-page .mat-move-wrap > .dl-datatable { margin-top: .5rem; }</style>',
        '    <figure style="margin:.5rem 0 0;padding-bottom:.5rem;border-bottom:2px solid var(--accent)">',
        f'      <figcaption style="font-weight:700;margin-bottom:.4rem">Countries, of {total}, where we found each kind of system in use or rolling out '
        f'&nbsp; <span style="font-weight:400">{key}</span></figcaption>',
        '      <ol style="list-style:none;margin:0;padding:0">', *items, '      </ol>', '    </figure>'])


def template() -> str:
    t = c.template()
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + f'<meta name="description" content="{ABOUT}">\n' + t[end:]
    for old, new in (
        ("<title>Cyber incidents in Africa", "<title>Sector information systems in Africa"),
        ("/datasets/cyber-incidents/", f"/datasets/{NAME}/"),
        ("Africa &mdash; cyber incidents", "Africa &mdash; sector systems"),
        ("{records} incidents &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; 2026",
         "{records} systems &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; "
         + " and ".join(label.lower() for label, *_ in SECTORS.values())),
        ("No incident matches", "No system matches"),
        ('data-sort="date:desc"', 'data-sort="last_updated:desc"'),
        ("../metadata/#cyber-incidents", f"../metadata/#{NAME}"),
        ('      data-numeric="', f'      data-multi="{MULTI}"\n      data-numeric="'),
        ("</body>", CHARTS_LINK.replace("{", "{{").replace("}", "}}")),
    ):
        t = c.swap(t, old, new)
    return t


def forward() -> None:
    """Education's own pages, to the table filtered to education and to its charts."""
    base = f"{d.SITE_BASE}/datasets/{NAME}"
    for path, url in (("", f"{base}/?sector=education"), ("charts/", f"{base}/charts/#education")):
        (d.OUT / f"{NAME}-education" / path / "index.html").write_text(FORWARD.format(url=url), encoding="utf-8", newline="")


def main() -> None:
    rows = d.dl.read(NAME)
    stop = missing(rows) + d.dl.check(NAME, rows)
    if "--check" in sys.argv or stop:
        print("\n".join(stop) or f"{NAME}: {len(rows)} rows, ready to publish")
        print(dict(Counter((r["sector"], r["status"]) for r in rows)))
        raise SystemExit(bool(stop))
    meta = d.with_updates(d.dl.metadata(NAME), lambda m: m["column"], UPDATE_META)
    c.publish(NAME, TITLE, "system_name", "System", COLS, FILTERS, DETAIL, template(),
              ("Digital health", "Health information systems", "Education management information systems", "School census"),
              id_col="system_id", chart=function_chart(rows), labels={"sector": {s: v[0] for s, v in SECTORS.items()}},
              body=download(rows, meta), meta=meta)
    forward()


if __name__ == "__main__":
    main()
