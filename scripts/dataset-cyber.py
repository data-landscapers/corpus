#!/usr/bin/env python3
"""dataset-cyber.py — publish the cyber incidents dataset (documentation/cyber-incidents.md).

    python scripts/dataset-cyber.py   -> site/datasets/cyber-incidents/ (table, dated CSV, changes CSV)
                                         and site/metadata/cyber-incidents-metadata.csv

The page is the Data Centres page with this dataset's columns.
"""
import csv, importlib.util, io, pathlib
from datetime import date

HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("datasets_page", HERE / "datasets.py")
d = importlib.util.module_from_spec(_s)
_s.loader.exec_module(d)

NAME = "cyber-incidents"
COLS = ("country", "date", "organisation", "sector", "incident_type", "summary", "effect_type", "response_type")
FILTERS = ("country", "sector", "incident_type", "confirmed_by", "effect_status", "response_type")
DETAIL = ("date_basis", "confirmed_by", "effect_status", "effect", "official_response", "response_checked",
          "source_urls", "last_updated", "incident_id")


def swap(text: str, old: str, new: str) -> str:
    if old not in text:
        raise ValueError(f"template has moved: {old!r}")
    return text.replace(old, new)


def month_chart(rows: list[dict], today: date, caption: str = "Incidents per month") -> str:
    """Incidents a month for the twelve months ending with this one. Plain HTML, one series, the
    count above each bar; the current month is paler because it is not over."""
    months = []
    y, m = today.year, today.month
    for _ in range(12):
        months.insert(0, (y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    counts = [sum(r["date"].startswith(f"{y}-{m:02d}") for r in rows) for y, m in months]
    top = max(counts) or 1
    cols = []
    for i, ((y, m), n) in enumerate(zip(months, counts)):
        name = date(y, m, 1).strftime("%b")
        now = i == 11
        tip = f"{date(y, m, 1):%B %Y}: {n} incident{'' if n == 1 else 's'}{' so far' if now else ''}"
        year = str(y) if i == 0 or m == 1 else "&nbsp;"
        cols.append(
            f'<li title="{tip}" aria-label="{tip}" style="flex:1;min-width:0;text-align:center">'
            f'<div style="height:165px;display:flex;flex-direction:column;justify-content:flex-end;border-bottom:1px solid var(--rule)">'
            f'<span style="font:12px var(--mono);color:var(--ink-light)">{n}</span>'
            f'<div style="height:{round(145 * n / top)}px;margin:2px auto 0;width:70%;max-width:42px;'
            f'background:var(--accent);opacity:{".45" if now else "1"};border-radius:4px 4px 0 0"></div></div>'
            f'<div style="font:11px var(--mono);color:var(--ink-faint);line-height:1.5;margin-top:4px">{name}<br>{year}</div></li>')
    head = ['    <style>.mat-movement-page .mat-move-wrap > .dl-datatable { margin-top: .5rem; }</style>',
            '    <figure style="margin:.5rem 0 0;padding-bottom:.5rem;border-bottom:2px solid var(--accent)">',
            f'      <figcaption style="font-weight:700;margin-bottom:0">{caption}</figcaption>',
            '      <ol style="display:flex;gap:2px;list-style:none;margin:0;padding:0">']
    foot = ['      </ol>',
            '    </figure>']
    return chr(10).join(head + ["        " + c for c in cols] + foot)


def template() -> str:
    t = d.DC_PAGE
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + ('<meta name="description" content="Cyber incidents in African countries in 2026: who was affected, '
                     'what happened and what officials did. Searchable and downloadable.">\n') + t[end:]
    for old, new in (
        ('    <div class="dl-datatable"', '{chart}\n    <div class="dl-datatable"'),
        ("<title>Data centres in Africa", "<title>Cyber incidents in Africa"),
        ("/datasets/data-centres/", "/datasets/cyber-incidents/"),
        ('{facilities} facilities &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; {operational} operational, {pipeline} under construction or planned',
         '{records} incidents &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; 2026'),
        ("Africa &mdash; data centres", "Africa &mdash; cyber incidents"),
        ("{facilities} rows", "{records} rows"),
        ("No facility matches", "No incident matches"),
        ('data-sort="last_updated:desc"', 'data-sort="date:desc"'),
        ('href="slides/">Charts', 'href="charts/">Charts'),
        ("../metadata/#data-centres", "../metadata/#cyber-incidents"),
        (", its allowed values, and how the derived columns are worked out", " and its allowed values"),
    ):
        t = swap(t, old, new)
    return t


def publish(name: str, title: str, key: str, head: str, cols: tuple, filters: tuple, detail: tuple,
            page_template: str, keywords: tuple, caption: str = "Incidents per month",
            id_col: str = "incident_id", chart: str | None = None, labels: dict | None = None,
            body: bytes | None = None, meta: list[dict] | None = None) -> None:
    """Check, cut and write one incident dataset. `key` is the column that names a row in the
    change log and `head` its heading there. dataset-shutdowns.py publishes through this too,
    and dataset-digital-trade.py, which names its own ID column and brings its own chart;
    `chart=""` is a page with none.
    `body` and `meta` are the download and its dictionary where they carry more than the master."""
    rows = d.dl.read(name)
    problems = d.dl.check(name, rows)
    if problems:
        raise SystemExit("\n".join(problems))
    out = d.OUT / name
    out.mkdir(parents=True, exist_ok=True)
    d.publish_metadata(name, meta=meta)
    meta = meta or d.dl.metadata(name)
    body = body or d.dl.master_path(name).read_bytes().replace(b"\r\n", b"\n")
    page = out / "index.html"
    csv_path, _ = d.editions.publish(body, out, name, ".csv", page=page)
    edition = d.editions.edition_of(csv_path.stem) or ""

    changes = d.all_changes(name)
    names = {r[id_col]: r[key] for r in list(d.dl.retired(name)) + rows}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["date", id_col, key, "change", "summary", "sources"])
    for r in changes:
        w.writerow([r["date"], r["record"], "All records" if r["record"] == "ALL" else names.get(r["record"], ""),
                    d.ACTION_WORDS.get(r["action"], r["action"]), d.said(r), r["sources"]])
    c_path = out / f"{name}-changes.csv"
    c_path.write_bytes(d.with_bom(buf.getvalue().encode("utf-8")))
    table = d.changes_html(changes, names).replace("<th>Facility</th>", f"<th>{head}</th>")

    used = sorted({r["country"] for r in rows})
    countries = d.country_names()
    url = f"{d.SITE_BASE}/datasets/{name}/"
    jsonld = d.structured_data.dataset(
        name=f"Data Landscapers {title[0].lower() + title[1:]} — Africa", description=d.copy_md("datasets", f"dataset-{name}"),
        url=url, csv_url=url + csv_path.name, csv_bytes=d.structured_data.bytes_of(out / csv_path.name),
        records=len(rows), fields=d.fields(name, meta), entity={"@type": "Place", "name": "Africa"},
        modified=edition or None, version=edition or None, extra_keywords=keywords)
    page.write_text(d.table_page(page.parent, page_template.format(
        feedback=d.feedback(title, url), base=d.SITE_BASE, main=d.MAIN_SITE, chrome=d.CHROME,
        foot=d.foot(depth=2), styles=d.styles(2, "country.css", "datatable.css", "maturity.css"), ga=d.ga(),
        datatable=d.script("report-head.js", 2) + "\n" + d.script("datatable.js", 2), artefacts=d.editions.artefact_meta(name, edition, d.editions.digest(body)),
        jsonld=jsonld, status="", head=d.title_head(title, url), chart=month_chart(rows, date.today(), caption) if chart is None else chart,
        csv_name=csv_path.name, metadata=f"{name}-metadata.csv", cols=", ".join(cols), filters=", ".join(filters),
        numeric="", detail=", ".join(detail), badges=d.attr({}),
        labels=d.attr({"country": {c: countries.get(c, c) for c in used}, **(labels or {})}), tips=d.tips(meta),
        changes=d.indent(table), changes_csv=c_path.name, recent=min(d.RECENT, len(changes)),
        n_changes=f"{len(changes):,}", changes_s="" if len(changes) == 1 else "s",
        built=date.today().isoformat(), edition=edition, records=f"{len(rows):,}", countries=len(used))),
        encoding="utf-8")
    print(f"datasets: {name} {len(rows)} rows, edition {edition} -> site/datasets/{name}/")


def main() -> None:
    publish(NAME, "Cyber incidents", "organisation", "Organisation", COLS, FILTERS, DETAIL, template(),
            ("Cyber security", "Data breaches"))


if __name__ == "__main__":
    main()
