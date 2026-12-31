#!/usr/bin/env python3
"""dataset-digital-trade.py — publish the digital trade protocol tracker
(documentation/digital-trade-tracker.md).

    python scripts/dataset-digital-trade.py   -> site/datasets/digital-trade-protocol/ (table, dated CSV, changes
                                                 CSV) and site/metadata/digital-trade-protocol-metadata.csv

The Cyber incidents page with this dataset's columns, through dataset-cyber.py's `publish()`; the chart is
its own, because the rows are positions and not events.
"""
import importlib.util, pathlib

_s = importlib.util.spec_from_file_location("dataset_cyber", pathlib.Path(__file__).resolve().parent / "dataset-cyber.py")
c = importlib.util.module_from_spec(_s)
_s.loader.exec_module(c)

NAME = "digital-trade-protocol"
TITLE = "Digital trade protocol"
COLS = ("country", "stage", "stage_date", "summary", "assessment", "agreement")
FILTERS = ("country", "stage", "assessment", "agreement")
DETAIL = ("agreement_date", "assessment_date", "cabinet_date", "parliament", "parliament_date", "deposit_date",
          "domesticated_date", "source_urls", "last_updated")
STAGES = ("None found", "Assessment", "Cabinet approval", "Parliament", "Deposited", "Domesticated")
NEEDED = 22     # Protocol art. 47(2) with Agreement art. 23(2): in force 30 days after the 22nd deposit


def stage_chart(rows: list[dict]) -> str:
    """Countries by the furthest stage reached. Plain HTML, one series, the count beside each bar."""
    counts = [sum(r["stage"] == s for r in rows) for s in STAGES]
    top = max(counts) or 1
    bound = sum(counts[4:])
    items = "\n".join(
        f'        <li style="display:grid;grid-template-columns:9.5rem 1fr;gap:.6rem;align-items:center;margin:3px 0">'
        f'<span style="font:13px var(--mono);color:var(--ink-light);text-align:right">{s}</span>'
        f'<span style="display:flex;align-items:center;gap:.5rem"><span style="width:{88 * n / top:.1f}%;height:20px;'
        f'background:var(--accent);opacity:{".35" if s == "None found" else "1"};border-radius:0 4px 4px 0"></span>'
        f'<span style="font:13px var(--mono);color:var(--ink-light)">{n}</span></span></li>'
        for s, n in zip(STAGES, counts))
    return f"""    <style>.mat-movement-page .mat-move-wrap > .dl-datatable {{ margin-top: .5rem; }}</style>
    <figure style="margin:.5rem 0 0;padding-bottom:.5rem;border-bottom:2px solid var(--accent)">
      <figcaption style="font-weight:700;margin-bottom:.4rem">Countries by the furthest stage reached: {bound} of the {NEEDED} deposits needed for the protocol to enter into force</figcaption>
      <ol style="list-style:none;margin:0;padding:0">
{items}
      </ol>
    </figure>"""


def template() -> str:
    t = c.template()
    start, end = t.index('<meta name="description"'), t.index('<link rel="canonical"')
    t = t[:start] + ('<meta name="description" content="How far each African country has got towards ratifying the '
                     'AfCFTA Protocol on Digital Trade, with dates and sources. Searchable and downloadable.">\n') + t[end:]
    for old, new in (
        ("<title>Cyber incidents in Africa", "<title>AfCFTA digital trade protocol: ratification by country"),
        ("/datasets/cyber-incidents/", f"/datasets/{NAME}/"),
        ("Africa &mdash; cyber incidents", "Africa &mdash; AfCFTA digital trade protocol"),
        ("{records} incidents &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; 2026", "{countries} countries"),
        ("No incident matches", "No country matches"),
        ('data-sort="date:desc"', 'data-sort="stage_date:desc"'),
        ('        <a class="btn btn--sm" href="charts/">Charts</a>\n', ""),    # the page's own chart is the only one
        ("../metadata/#cyber-incidents", "../metadata/#digital-trade-protocol"),
    ):
        t = c.swap(t, old, new)
    return t


def main() -> None:
    rows = c.d.dl.read(NAME)
    c.publish(NAME, TITLE, "country_name", "Country", COLS, FILTERS, DETAIL, template(),
              ("AfCFTA", "Digital trade", "Treaty ratification"), id_col="country", chart=stage_chart(rows))


if __name__ == "__main__":
    main()
