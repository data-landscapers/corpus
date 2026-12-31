#!/usr/bin/env python3
"""datasets.py — the Datasets section.

    python scripts/datasets.py
      -> site/datasets/index.html                             the index
      -> site/datasets/data-centres/index.html                the Data Centres table
      -> site/datasets/data-centres/data-centres-{edition}.csv   the download, a dated edition (§9)
      -> site/metadata/data-centres-metadata.csv              its field dictionary, undated
      -> site/datasets/metadata/index.html                    every dataset's field dictionary
      -> site/datasets/institution-hosting/                   the Institution Hosting table, the same way

**One metadata page for every dataset** *(Bill, 2026-09-21)*. The field dictionaries used to
sit at the foot of Methodology's process lookups, beside the vocabularies. They describe the
downloads, so they now live under Datasets, drawn from `content/datasets-metadata.md` by the
same `lookup_tables` the lookups page uses. Each dataset's Metadata button links its section.

**A dataset here is maintained, not compiled** (documentation/datasets.md). The master in
`outputs/datasets/{name}/` is edited record by record, and every edit is logged in
`corpus-logs/dataset-updates.csv`. This script only publishes: it adds each record's last update from
that log (`UPDATE_META`), cuts an edition when the result moves, and shows the latest changes from the log under the table.

**Institution Hosting is compiled, not maintained** *(Bill, 2026-09-30)*. It is the hyperscaler
scan's per-institution file, `R&D/Hyperscaler-dependence/institution-hosting.csv`, written by
`hyperscaler-combine.py`; a rescan replaces it, so it has no change log. Editions work the same.

The index lists the downloadable tables that already exist elsewhere on the site as well, Finance
and the Catalogue, so that it is not a page with one entry. Those pages keep their own URLs.

**The prose is in `content/datasets.md`**, not here (RENDER.md -> *The prose*).
"""
from __future__ import annotations
import csv, html, io, json, shutil, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datasets_lib as dl  # noqa: E402
import editions  # noqa: E402  - one implementation of the edition grammar (§9)
from copy_lib import copy, copy_md  # noqa: E402
import structured_data  # noqa: E402
from datatable_bake import table_page  # noqa: E402  - a table's first rows, written into its page
from chrome_lib import chrome, external_links, feedback, foot, ga, info, script, styles, title_head, with_bom  # noqa: E402
import methodology  # noqa: E402  - the table directive and the page shell, one copy

CORPUS = Path(__file__).resolve().parent.parent
SITE = CORPUS / "site"
OUT = SITE / "datasets"
SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"
NAME = "data-centres"
METADATA_CSV = f"{NAME}-metadata.csv"
RECENT = 10        # log rows shown under the table

# The columns the table shows, and those the row panel adds. Everything else is in the CSV and
# searchable. Twelve is the most `lint-page-weight.py` passes (3,000 elements at first draw), so a
# column added here moves another to the panel; its filter can stay.
COLS = ("country", "last_updated", "update_reason", "facility_name", "city", "operational_status", "year_operational", "facility_type",
        "operator_name", "ultimate_parent_company", "control_category", "it_capacity_mw")
FILTERS = ("country", "operational_status", "facility_type", "control_category", "ownership_type",
           "hyperscaler_presence", "chinese_involvement", "gpu_ai_capability")
NUMERIC = ("year_operational", "it_capacity_mw", "rack_capacity", "total_floor_space_sqm", "investment_usd")
DETAIL = ("revision_details", "services_offered", "govt_data_hosted", "ownership_type", "ownership_structure_type",
          "major_shareholders", "government_ownership_pct", "controlling_entities", "control_rationale",
          "dfi_involvement", "investment_usd", "recent_investments", "hyperscaler_presence", "hyperscaler_relationships",
          "cloud_act_exposure", "chinese_involvement", "chinese_entities", "data_residency_guarantee", "local_dp_compliance",
          "submarine_cable_access", "ixp_presence", "carrier_neutrality", "gpu_ai_capability",
          "security_certifications", "comments", "source_urls")
BADGES = {"control_category": {"African control": "green", "Joint African/foreign control": "blue",
                               "US control": "amber", "Other foreign control": "amber"}}

# Three columns the published table carries and the master does not *(Bill, 2026-12-17)*. They are
# read from the change log at publication, so they cannot disagree with it and no scan has to
# stamp them. The master's own dictionary holds only the master's columns, so theirs is here.
LAUNCH = "2026-09-23"      # the log is kept from here (Bill, 2026-09-23); a row it never names dates to launch
UPDATE_AFTER = "country_name"
UPDATE_META = (
    {"column": "last_updated", "label": "Last updated", "type": "date", "values": "YYYY-MM-DD",
     "derived": "from the change log",
     "definition": "The date the record was added or last changed.",
     "guidance": "A check that changes nothing moves last_verified and not this."},
    {"column": "update_reason", "label": "Update", "type": "category", "values": "new; revision",
     "derived": "from the change log",
     "definition": "Whether the last update added the record (new) or changed it (revision).",
     "guidance": "A facility in the dataset at its September 2026 launch and not changed since is new."},
    {"column": "revision_details", "label": "Revision details", "type": "text", "values": "",
     "derived": "from the change log",
     "definition": "What the last revision changed in the record.",
     "guidance": "Blank when update_reason is new. Earlier revisions are in the changes file."},
)

IH = "institution-hosting"
IH_DIR = CORPUS / "R&D" / "Hyperscaler-dependence"
IH_COLS = ("iso3", "institution", "type", "us_hyperscaler_share", "us_saas_share", "cdn_share",
           "national_or_self_share", "african_dc_share", "telco_share", "foreign_host_share", "mail_provider")
IH_FILTERS = ("iso3", "type", "tangled_hybrid")
IH_NUMERIC = ("names", "routable", "us_hyperscaler_share", "african_region_share", "us_saas_share",
              "cdn_share", "national_or_self_share", "telco_share", "african_dc_share", "foreign_host_share",
              "chinese_cloud_share", "unusable_share", "unattributed")
# The views the Institution Hosting pages link across, in `.article-toc` like Progress's
# Topics · Countries. (slug below the dataset, or an absolute URL, label).
IH_VIEWS = (("", "Dataset"), ("methodology", "Methodology"),
            ("https://data-landscapers.io/2026/09/30/institution-hosting/", "Continental analysis"))
IH_METHOD = IH_DIR / "methodology.md"
IH_DETAIL = ("domains", "names", "routable", "unattributed", "mail_security", "scan_date")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def notice() -> str:
    """The *still being finalised* notice, or nothing once its block is emptied."""
    text = copy("datasets", "data-centres-status").strip()
    return indent(f'<div class="callout">\n{text}\n</div>') if text else ""


def indent(block: str, spaces: int = 4) -> str:
    pad = " " * spaces
    return "\n".join(pad + ln if ln.strip() else ln for ln in block.splitlines())


def attr(obj) -> str:
    return html.escape(json.dumps(obj, ensure_ascii=False), quote=True)


def country_names() -> dict:
    with open(CORPUS / "lookups" / "countries.csv", encoding="utf-8-sig", newline="") as f:
        return {r["iso-3"]: r["country-name"] for r in csv.DictReader(f)}


ACTION_WORDS = {"add": "Added", "modify": "Updated", "retire": "Retired", "import": "Imported"}
CHANGES_HEADER = ["date", "facility_id", "facility_name", "change", "summary", "sources"]


def all_changes(name: str) -> list[dict]:
    if not dl.LOG.exists():
        return []
    with open(dl.LOG, encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["dataset"] == name]


def facility_names(name: str) -> dict:
    """ID -> name over live and retired rows, so a retirement still names what went."""
    return {r["facility_id"]: r["facility_name"] for r in list(dl.retired(name)) + dl.read(name)}


def said(r: dict) -> str:
    """What the page says a change was: its reader summary, or, for rows logged before summaries
    existed, the working note (not back-filled, Bill 2026-09-21)."""
    return (r.get("summary") or "").strip() or r["details"]


def changes_csv(rows: list[dict], names: dict) -> bytes:
    """The whole change log for the dataset, newest first, in the page's own terms."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CHANGES_HEADER, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({"date": r["date"], "facility_id": r["record"],
                    "facility_name": "All records" if r["record"] == "ALL" else names.get(r["record"], ""),
                    "change": ACTION_WORDS.get(r["action"], r["action"]), "summary": said(r),
                    "sources": r["sources"]})
    return with_bom(buf.getvalue().encode("utf-8"))


def changes_html(rows: list[dict], names: dict) -> str:
    if not rows:
        return "<p>No changes yet.</p>"
    out = ['<div class="table-scroll"><table class="data-table">', "  <thead><tr><th>Date</th><th>Facility</th><th>Change</th>"
           "<th>What changed</th></tr></thead>", "  <tbody>"]
    for r in rows[:RECENT]:
        rec = ("All records" if r["record"] == "ALL"
               else f'{html.escape(names.get(r["record"], ""))} <span class="mono">{html.escape(r["record"])}</span>')
        out.append(f'    <tr><td class="mono">{html.escape(r["date"])}</td><td>{rec}</td>'
                   f'<td>{ACTION_WORDS.get(r["action"], html.escape(r["action"]))}</td>'
                   f'<td>{html.escape(said(r))}</td></tr>')
    out += ["  </tbody>", "</table></div>"]
    return "\n".join(out)


def update_fields(row: dict, log: list[dict]) -> dict:
    """The three update columns for one facility, from its own log rows, newest first. Revisions
    made on the same day are one update, told in the order they were made."""
    if not log:
        return {"last_updated": min(row["last_verified"] or LAUNCH, LAUNCH), "update_reason": "new",
                "revision_details": ""}
    day = log[0]["date"]
    latest = [r for r in log if r["date"] == day]
    if any(r["action"] == "add" for r in latest):
        return {"last_updated": day, "update_reason": "new", "revision_details": ""}
    return {"last_updated": day, "update_reason": "revision",
            "revision_details": " ".join(said(r).strip() for r in reversed(latest))}


def with_updates(items: list, key, new: list) -> list:
    """`items` with `new` set in after the one `key` names `UPDATE_AFTER`."""
    i = next(n for n, x in enumerate(items) if key(x) == UPDATE_AFTER) + 1
    return items[:i] + list(new) + items[i:]


def dc_metadata() -> list[dict]:
    """The published dictionary: the master's, with the update columns in their place."""
    return with_updates(dl.metadata(NAME), lambda m: m["column"], UPDATE_META)


def dc_csv(rows: list[dict], changes: list[dict]) -> bytes:
    """The download: the master with the update columns in their place."""
    by: dict[str, list[dict]] = {}
    for r in changes:
        by.setdefault(r["record"], []).append(r)
    header = [m["column"] for m in dc_metadata()]
    return with_bom(dl._csv_text(header, [{**r, **update_fields(r, by.get(r["facility_id"], []))}
                                          for r in rows]).encode("utf-8"))


def publish_metadata(name: str, src: Path | None = None, facets: bool = False) -> Path:
    """The field dictionary beside the other two in `site/metadata/`, undated like them: it
    describes columns, not findings. A build product — the master is `outputs/datasets/`, or
    `src` for a dataset kept elsewhere. `facets` adds sub-topic and sector after `primary_topic`,
    from the all-finance dictionary: the budget download carries them *(Bill, 2026-11-02)*, and
    its master dictionary is held to the schema, which does not."""
    dst = SITE / "metadata" / f"{name}-metadata.csv"
    body = (src or dl.DATASETS / name / "metadata.csv").read_bytes().replace(b"\r\n", b"\n")
    if name == NAME:
        body = dl._csv_text(list(dl.metadata(NAME)[0]),
                            [{"v2_name": "", **m} for m in dc_metadata()]).encode("utf-8")
    if facets:
        lines = body.split(b"\n")
        extra = [ln for ln in (CORPUS / "lookups" / "all-finance-metadata.csv").read_bytes()
                 .replace(b"\r\n", b"\n").split(b"\n") if ln.startswith((b"subtopic,", b"sector,"))]
        i = next(n for n, ln in enumerate(lines) if ln.startswith(b"primary_topic,")) + 1
        body = b"\n".join(lines[:i] + extra + lines[i:])
    body = with_bom(body)
    if not dst.exists() or dst.read_bytes() != body:
        dst.write_bytes(body)
    return dst


def tips(meta: list[dict]) -> str:
    """Each column's definition from the metadata, as the table's header tooltips."""
    return attr({m["column"]: m["definition"] for m in meta if m.get("definition")})


def fields(name: str, meta: list[dict] | None = None) -> list[dict]:
    # structured_data.fields_from reads the capitalised headers the older dictionaries use.
    return structured_data.fields_from([{"Column": m["column"], "Definition": m["definition"]}
                                        for m in (meta if meta is not None else dl.metadata(name))])


CHROME = chrome("datasets", depth=2)
CHROME_INDEX = chrome("datasets", depth=1)

DC_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data centres in Africa — Data Landscapers</title>
<meta name="description" content="Data centres across Africa, operational, under construction or planned: who operates each one, who ultimately controls it, and which hyperscalers and Chinese firms are involved. Searchable and downloadable.">
<link rel="canonical" href="{base}/datasets/data-centres/">
{artefacts}
{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{jsonld}
{ga}
</head>
<body class="mat-movement-page">
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="mat-move-wrap">

{head}

{status}

    <div class="byline">{facilities} facilities &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; {operational} operational, {pipeline} under construction or planned</div>

    <div class="dl-datatable"
      data-src="{csv_name}"
      data-cols="{cols}"
      data-filters="{filters}"
      data-numeric="{numeric}"
      data-labels="{labels}"
      data-tips="{tips}"
      data-badges="{badges}"
      data-detail="{detail}"
      data-sort="last_updated:desc"
      data-empty="No facility matches those filters.">
      <div class="dt-controls">
        <span class="dt-title">Africa &mdash; data centres</span>
        <span class="dt-count">{facilities} rows</span>
        <a class="btn btn--sm" href="{csv_name}" download>&darr; CSV</a>
        <a class="btn btn--sm" href="slides/">Charts</a>
        <a class="btn btn--sm" href="../metadata/#data-centres">Metadata</a>
      </div>
      <noscript>
        <p>The table is drawn in the browser from <a href="{csv_name}">{csv_name}</a>. With JavaScript off, download that file. It holds the same data, every row and every field.</p>
      </noscript>
    </div>

    <div class="colophon">
      <strong>About this table</strong>
      <dl>
        <dt>Built</dt><dd class="mono">{built}</dd>
        <dt>Edition</dt><dd class="mono">{edition}</dd>
        <dt>This file</dt><dd><a href="{csv_name}">{csv_name}</a> &mdash; a dated edition, kept as published and never revised</dd>
        <dt>Fields</dt><dd><a href="../metadata/#data-centres">What each column means</a>, its allowed values, and how the derived columns are worked out &mdash; also as <a href="../../metadata/{metadata}">{metadata}</a></dd>
        <dt>Changes</dt><dd>Every addition and correction is logged, with its sources. The latest are below; all of them are in <a href="{changes_csv}">{changes_csv}</a></dd>
        <dt>Licence</dt><dd><a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></dd>
      </dl>
    </div>

    <h2 class="section-heading" id="changes">Recent changes</h2>
    <p class="table-note">The latest {recent} of {n_changes} change{changes_s}. <a class="btn btn--sm" href="{changes_csv}" download>&darr; All changes (CSV)</a></p>

{changes}

  </div>
  </main>

{foot}

</div>
{datatable}
<script>
/* The table is drawn after load and is tens of thousands of pixels tall, so a jump to an anchor
   below it (#changes) lands before the table exists and is then pushed off screen. Re-seat the
   anchor as the table grows, until the reader scrolls for themselves or five seconds pass. */
(function () {{
  var t = document.querySelector('.dl-datatable');
  if (!t || !window.ResizeObserver) return;
  var ro = new ResizeObserver(function () {{
    var h = location.hash && document.getElementById(location.hash.slice(1));
    if (h && (t.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING)) h.scrollIntoView();
  }});
  ro.observe(t);
  function stop() {{ ro.disconnect(); }}
  ['wheel', 'touchstart', 'keydown'].forEach(function (e) {{ addEventListener(e, stop, {{ once: true, passive: true }}); }});
  addEventListener('hashchange', function () {{ var h = document.getElementById(location.hash.slice(1)); if (h) h.scrollIntoView(); }});
  setTimeout(stop, 5000);
}})();
</script>
</body>
</html>
"""

IH_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Institution hosting in Africa — Data Landscapers</title>
<meta name="description" content="Where 1,830 strategic institutions in 54 African countries host their websites, email and name servers: US cloud, US online services, shields such as Cloudflare, or government and own systems. Searchable and downloadable.">
<link rel="canonical" href="{base}/datasets/institution-hosting/">
{artefacts}
{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{jsonld}
{ga}
</head>
<body class="mat-movement-page">
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="mat-move-wrap">

{head}

    <div class="byline">{institutions} institutions &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; scanned {scanned}</div>

    <div class="dl-datatable"
      data-src="{csv_name}"
      data-cols="{cols}"
      data-filters="{filters}"
      data-numeric="{numeric}"
      data-labels="{labels}"
      data-tips="{tips}"
      data-detail="{detail}"
      data-sort="iso3:asc"
      data-empty="No institution matches those filters.">
      <div class="dt-controls">
        <span class="dt-title">Africa &mdash; institution hosting</span>
        <span class="dt-count">{institutions} rows</span>
        <a class="btn btn--sm" href="{csv_name}" download>&darr; CSV</a>
        <a class="btn btn--sm" href="../metadata/#institution-hosting">Metadata</a>
      </div>
      <noscript>
        <p>The table is drawn in the browser from <a href="{csv_name}">{csv_name}</a>. With JavaScript off, download that file. It holds the same data, every row and every field.</p>
      </noscript>
    </div>

    <div class="colophon">
      <strong>About this table</strong>
      <dl>
        <dt>Built</dt><dd class="mono">{built}</dd>
        <dt>Edition</dt><dd class="mono">{edition}</dd>
        <dt>This file</dt><dd><a href="{csv_name}">{csv_name}</a> &mdash; a dated edition, kept as published and never revised</dd>
        <dt>Fields</dt><dd><a href="../metadata/#institution-hosting">What each column means</a> and its allowed values &mdash; also as <a href="../../metadata/{metadata}">{metadata}</a></dd>
        <dt>Licence</dt><dd><a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></dd>
      </dl>
    </div>

  </div>
  </main>

{foot}

</div>
{datatable}
</body>
</html>
"""

INDEX_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Datasets — Data Landscapers</title>
<meta name="description" content="Downloadable datasets on Africa's digital transformation: data centres, where strategic institutions host their services, non-state finance, and the catalogue of every source we hold.">
<link rel="canonical" href="{base}/datasets/">
{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{ga}
</head>
<body>
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="container">

    <header class="article-header">
      {feedback}
      <h1 class="article-header__title">Datasets</h1>
    </header>

{intro}

    <h2 class="section-heading"><a href="../finance/">Finance</a></h2>
{finance}

    <h2 class="section-heading"><a href="data-centres/">Data centres</a></h2>
    <div class="byline">{facilities} facilities &nbsp;·&nbsp; {countries} countries &nbsp;·&nbsp; edition {edition}</div>
{dc}
{status}

    <h2 class="section-heading"><a href="institution-hosting/">Institution hosting</a></h2>
    <div class="byline">{ih_institutions} institutions &nbsp;·&nbsp; {ih_countries} countries &nbsp;·&nbsp; edition {ih_edition}</div>
{ih}

    <h2 class="section-heading"><a href="cyber-incidents/">Cyber incidents</a></h2>
{cyber}

    <h2 class="section-heading"><a href="internet-shutdowns/">Internet shutdowns and outages</a></h2>
{shutdowns}

    <h2 class="section-heading"><a href="digital-trade-protocol/">Digital trade protocol</a></h2>
{digital_trade}

    <h2 class="section-heading"><a href="sector-systems/">Health systems</a></h2>
{systems}

    <h2 class="section-heading"><a href="sector-systems-education/">Education systems</a></h2>
{education}

    <h2 class="section-heading"><a href="../catalogue/">Catalogue</a></h2>
{catalogue}

  </div>
  </main>

{foot}

</div>
</body>
</html>
"""


def dc_dataset(rows, csv_name, edition, n_countries) -> str:
    return structured_data.dataset(
        name="Data Landscapers data centres — Africa",
        description=copy_md("datasets", "dataset-data-centres"),
        url=f"{SITE_BASE}/datasets/data-centres/",
        csv_url=f"{SITE_BASE}/datasets/data-centres/{csv_name}",
        csv_bytes=structured_data.bytes_of(OUT / NAME / csv_name),
        records=len(rows),
        fields=fields(NAME, dc_metadata()),
        entity={"@type": "Place", "name": "Africa"},
        modified=edition or None,
        version=edition or None,
        extra_keywords=("Data centres", "Digital infrastructure", "Data sovereignty"))


def build_metadata() -> None:
    """`/datasets/metadata/`: each field dictionary as a table with its CSV, through Methodology's
    page shell so the tables look the same wherever the site prints one."""
    src = CORPUS / "content" / "datasets-metadata.md"
    out = OUT / "metadata"
    out.mkdir(parents=True, exist_ok=True)
    text = methodology.lookup_tables(src.read_text(encoding="utf-8"), out)
    canonical = f"{SITE_BASE}/datasets/metadata/"
    (out / "index.html").write_text(external_links(methodology.PAGE.format(
        **dict(zip(("about", "panel"), info("Methodology"))),
        feedback=feedback("Datasets — metadata", canonical),
        h1="Metadata", title="Datasets — metadata",
        description="What each column in the Data Landscapers datasets means: data centres, "
                    "institution hosting, cyber incidents, internet shutdowns, the AfCFTA digital trade protocol, health and education information systems, non-state finance, national budgets and the catalogue.",
        canonical=canonical, base=SITE_BASE, main=MAIN_SITE, body_class="",
        chrome=chrome("datasets", depth=2), foot=foot(depth=2),
        styles=styles(2, "methodology.css"), ga=ga(),
        bars=methodology.indent(methodology.see_also("datasets/metadata/")
                                + methodology.contents_strip(src)),
        script=script("report-head.js", 2),
        body=methodology.indent(methodology.convert(src, text)),
        source=src.relative_to(CORPUS).as_posix(), built=date.today().isoformat(),
    )), encoding="utf-8")


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ih_views(current: str) -> str:
    """Dataset · Methodology, from the page one is on. Every entry is a link, the current one
    to itself with `aria-current` (progress.py → `toc` sets out why)."""
    up = "../" if current else ""
    links = []
    for slug, label in IH_VIEWS:
        href = (slug if slug.startswith("https://")
                else (up + slug + "/") if slug else (up or "./"))
        if slug == current:
            href = "./"
        cur = ' aria-current="page"' if slug == current else ""
        links.append(f'<a href="{href}"{cur}>{label}</a>')
    sep = '\n<span class="article-toc__sep" aria-hidden="true">&middot;</span>\n'
    return f'<nav class="article-toc" aria-label="Institution hosting views">\n{sep.join(links)}\n</nav>\n'


def build_ih_methodology() -> None:
    """`/datasets/institution-hosting/methodology/`: the scan's methodology note, converted
    through Methodology's page shell. Its front matter and `#` title are dropped (the page has
    its own h1) and its date-and-author line becomes the byline."""
    lines = IH_METHOD.read_text(encoding="utf-8").splitlines()
    if lines and lines[0] == "---":
        lines = lines[lines.index("---", 1) + 1:]
    while lines and (not lines[0].strip() or lines[0].startswith("# ")):
        lines.pop(0)
    byline = lines.pop(0).strip() if lines and "·" in lines[0] and not lines[0].startswith("#") else ""
    out = OUT / IH / "methodology"
    out.mkdir(parents=True, exist_ok=True)
    canonical = f"{SITE_BASE}/datasets/{IH}/methodology/"
    title = "Institution hosting methodology"
    body = (ih_views("methodology") + (f'<div class="byline">{html.escape(byline)}</div>\n' if byline else "")
            + methodology.convert(IH_METHOD, "\n".join(lines)))
    (out / "index.html").write_text(external_links(methodology.PAGE.format(
        about="", panel="", bars="", script="",
        feedback=feedback(title, canonical), h1=title, title=title,
        description="How the Institution hosting dataset was made: which institutions were chosen, how "
                    "their internet names were found and looked up, how each address was assigned to a "
                    "host, and what the figures do and do not show.",
        canonical=canonical, base=SITE_BASE, main=MAIN_SITE, body_class="",
        chrome=chrome("datasets", depth=3), foot=foot(depth=3),
        styles=styles(3, "methodology.css"), ga=ga(),
        body=methodology.indent(body),
        source=IH_METHOD.relative_to(CORPUS).as_posix(), built=date.today().isoformat(),
    )), encoding="utf-8")


def build_institution_hosting(names: dict) -> dict:
    """`/datasets/institution-hosting/`: the hyperscaler scan's per-institution file, published
    as a dated edition like the data centres. Returns the counts the index prints."""
    src = IH_DIR / f"{IH}.csv"
    meta_src = IH_DIR / f"{IH}-metadata.csv"
    rows, meta = read_csv(src), read_csv(meta_src)
    out = OUT / IH
    out.mkdir(parents=True, exist_ok=True)
    body = src.read_bytes().replace(b"\r\n", b"\n")
    page = out / "index.html"
    csv_path, _ = editions.publish(body, out, IH, ".csv", page=page)
    edition = editions.edition_of(csv_path.stem) or ""
    used = sorted({r["iso3"] for r in rows})
    dates = sorted({r["scan_date"] for r in rows if r["scan_date"]})
    scanned = dates[0] if len(dates) == 1 else f"{dates[0]} to {dates[-1]}"
    jsonld = structured_data.dataset(
        name="Data Landscapers institution hosting — Africa",
        description=copy_md("datasets", "dataset-institution-hosting"),
        url=f"{SITE_BASE}/datasets/{IH}/",
        csv_url=f"{SITE_BASE}/datasets/{IH}/{csv_path.name}",
        csv_bytes=structured_data.bytes_of(csv_path),
        records=len(rows),
        fields=fields(IH, meta),
        entity={"@type": "Place", "name": "Africa"},
        modified=edition or None,
        version=edition or None,
        extra_keywords=("Cloud computing", "Digital infrastructure", "Data sovereignty"))
    page.write_text(table_page(page.parent, IH_PAGE.format(
        feedback=feedback("Institution hosting", f"{SITE_BASE}/datasets/{IH}/"),
        base=SITE_BASE, main=MAIN_SITE, chrome=CHROME, foot=foot(depth=2),
        styles=styles(2, "country.css", "datatable.css", "maturity.css"), ga=ga(),
        datatable=script("report-head.js", 2) + "\n" + script("datatable.js", 2),
        artefacts=editions.artefact_meta(IH, edition, editions.digest(body)), jsonld=jsonld,
        csv_name=csv_path.name, metadata=f"{IH}-metadata.csv",
        cols=", ".join(IH_COLS), filters=", ".join(IH_FILTERS), numeric=", ".join(IH_NUMERIC),
        detail=", ".join(IH_DETAIL),
        labels=attr({"iso3": {c: names.get(c, c) for c in used}}), tips=tips(meta),
        head=title_head("Institution hosting", f"{SITE_BASE}/datasets/{IH}/",
                        "".join(f'\n        <a class="mat-btn" href="{slug if slug.startswith("https://") else slug + "/"}">{label}</a>'
                                for slug, label in IH_VIEWS if slug)),
        institutions=f"{len(rows):,}", countries=len(used), scanned=scanned,
        built=date.today().isoformat(), edition=edition)), encoding="utf-8")
    build_ih_methodology()
    print(f"datasets: {IH} {len(rows)} rows, edition {edition} -> site/datasets/{IH}/")
    return dict(ih_institutions=f"{len(rows):,}", ih_countries=len(used), ih_edition=edition)


def main() -> int:
    rows = dl.read(NAME)
    names = country_names()
    out = OUT / NAME
    out.mkdir(parents=True, exist_ok=True)
    publish_metadata(NAME)
    publish_metadata(IH, IH_DIR / f"{IH}-metadata.csv")
    publish_metadata("budgets", CORPUS / "budgets" / "budgets-metadata.csv", facets=True)   # finance.py links it
    publish_metadata("all-finance", CORPUS / "lookups" / "all-finance-metadata.csv")   # likewise
    build_metadata()

    # Published before the page, which links it by name (finance.py sets out why, and why LF).
    changes, fnames = all_changes(NAME), facility_names(NAME)
    body = dc_csv(rows, changes)
    page = out / "index.html"
    csv_path, _ = editions.publish(body, out, NAME, ".csv", page=page)
    edition = editions.edition_of(csv_path.stem) or ""
    artefacts = editions.artefact_meta(NAME, edition, editions.digest(body))
    # The change log as a download: one undated file, rewritten each render. It is not versioned
    # (Bill, 2026-09-23): it is the page's working list, not a table a reader cites.
    c_path = out / f"{NAME}-changes.csv"
    c_path.write_bytes(changes_csv(changes, fnames))

    used = sorted({r["country"] for r in rows})
    status = [r["operational_status"] for r in rows]
    counts = dict(facilities=f"{len(rows):,}", countries=len(used),
                  operational=status.count("Operational"),
                  pipeline=status.count("Under construction") + status.count("Planned"))
    page.write_text(table_page(page.parent, DC_PAGE.format(
        feedback=feedback("Data centres", f"{SITE_BASE}/datasets/data-centres/"),
        base=SITE_BASE, main=MAIN_SITE, chrome=CHROME, foot=foot(depth=2),
        styles=styles(2, "country.css", "datatable.css", "maturity.css"), ga=ga(),
        datatable=script("report-head.js", 2) + "\n" + script("datatable.js", 2), artefacts=artefacts,
        jsonld=dc_dataset(rows, csv_path.name, edition, len(used)),
        head=title_head("Data centres", f"{SITE_BASE}/datasets/{NAME}/"),
        csv_name=csv_path.name, metadata=METADATA_CSV,
        cols=", ".join(COLS), filters=", ".join(FILTERS), numeric=", ".join(NUMERIC),
        detail=", ".join(DETAIL), badges=attr(BADGES),
        labels=attr({"country": {c: names.get(c, c) for c in used}}), tips=tips(dc_metadata()),
        changes=indent(changes_html(changes, fnames)), status=notice(),
        changes_csv=c_path.name, recent=min(RECENT, len(changes)), n_changes=f"{len(changes):,}", changes_s="" if len(changes) == 1 else "s",
        built=date.today().isoformat(), edition=edition, **counts)), encoding="utf-8")

    ih_counts = build_institution_hosting(names)

    (OUT / "index.html").write_text(external_links(INDEX_PAGE.format(
        feedback=feedback("Datasets", f"{SITE_BASE}/datasets/"),
        base=SITE_BASE, main=MAIN_SITE, chrome=CHROME_INDEX, foot=foot(depth=1),
        styles=styles(1, "country.css"), ga=ga(), status=notice(),
        intro=indent(copy("datasets", "index-intro")),
        dc=indent(copy("datasets", "index-data-centres")),
        ih=indent(copy("datasets", "index-institution-hosting")), **ih_counts,
        finance=indent(copy("datasets", "index-finance")),
        cyber=indent(copy("datasets", "index-cyber-incidents")),
        shutdowns=indent(copy("datasets", "index-internet-shutdowns")),
        digital_trade=indent(copy("datasets", "index-digital-trade-protocol")),
        systems=indent(copy("datasets", "index-sector-systems")),
        education=indent(copy("datasets", "index-sector-systems-education")),
        catalogue=indent(copy("datasets", "index-catalogue")),
        edition=edition, **counts)), encoding="utf-8")
    print(f"datasets: {NAME} {len(rows)} rows, edition {edition} -> site/datasets/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
