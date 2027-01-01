#!/usr/bin/env python3
"""methodology.py — the Methodology page and its lookups annex.

    python scripts/methodology.py  -> site/methodology/index.html
                                      site/methodology/lookups/index.html
                                      site/methodology/document-lifecycle/index.html
                                      site/methodology/process-inventory/index.html
                                      site/methodology/changelog/index.html
                                      site/methodology/statistics/index.html
                                      site/methodology/sector-systems/index.html

**The whole page is `content/methodology.md`.** There is no template here beyond the
site chrome: the file is written as markdown with headings and sub-headings, and
this converts it and wraps it. That is different from every other builder in
`scripts/`, and deliberately so — the other pages are compiled views over the base
with prose in the gaps, whereas this one *is* prose, and nothing about it is
derived from anything. A builder that offered slots would be inventing structure
for a document whose structure is the author's business.

**The annexes build the same way, from the same folder.** `/methodology/` is the
hub and four documents hang off it, one directory each, named after the
content file: `methodology-lookups.md` -> `lookups/` (the fixed lists),
`document-lifecycle.md` -> `document-lifecycle/` (one document's journey through
the system, told as a story) and `process-inventory.md` -> `process-inventory/`
(the same system as a table of every procedure file) and `changelog.md` -> `changelog/`
(what changed for readers, newest first: two sentences an entry, dated to the day — Bill,
2026-09-17). The hub carries a *See also*
line to the three and each annex carries one back; that line is written in the
markdown, not here, because it is prose and the page is its file (2026-09-01, Bill).

Two things this file adds to a page that its markdown cannot. Every `##` gets an id
(the markdown `toc` extension slugifies it — "National newspapers" ->
`#national-newspapers`) so any page can deep-link a section. And where a page asks
for one, a contents strip of those anchors sits at the top: `lookups` and
`document-lifecycle` have enough sections to want one, `process-inventory` has two
headings and does not.

`site/assets/css/methodology.css` is these pages' own stylesheet, and its whole
content is the process inventory's column widths. It replaced `country.css` in the
load list on 2026-09-01, which had been loading on every methodology page since the
rename without one of its selectors matching anything.

The `<h1>` is the page title passed here, so no content file carries one — the same
arrangement as the `<title>` tag, and it is why `methodology.md` and the lookups
open at `##`. Before 2026-09-01 there was no `<h1>` on these pages at all, which
`documentation/house-style.md` → *Type* requires one of.

This file replaced `method.py` when the page renamed (2026-08-27, Bill).
`site/method/` is kept as a redirect stub because the old URL sat in the baked
chrome of every published page; the stub is written by hand, not built here.

Uses `copy_lib` only in spirit: `##` in these files is a section heading of the
document, not a key, so both are read whole.

**The lookups annex is the one page here with data in it** *(Bill, 2026-09-11)*. Its
lists change — OSINT adds a newspaper, a financier, an institution — so a table
pasted into `methodology-lookups.md` is a second copy that goes stale (the
newspapers table was already a row behind its file when this changed). A table
there is now a directive, `<!-- table: path/to.csv | optional, columns -->`, and
`lookup_tables()` draws it from the file at build time. Every table on the page
carries a CSV button: the source file, copied beside the page (or linked where it
already sits in `site/`), or for a table still written in the markdown, that table
written out. The copy in `site/` is a build product like every other file there,
rewritten each run and never edited; the lookup stays the one copy anyone keeps.
They carry no edition date, for the reason `site/metadata/` does not: they describe
vocabularies, not findings.
"""
from __future__ import annotations

import csv
import os
import re
import shutil
from datetime import date
from pathlib import Path

import markdown
from chrome_lib import chrome, external_links, feedback, foot, ga, info, script, styles, with_bom  # noqa: E402
import indicators_lib  # noqa: E402

CORPUS = Path(__file__).resolve().parent.parent
CONTENT_DIR = CORPUS / "content"
OUT = CORPUS / "site" / "methodology"

SITE_BASE = "https://corpus.data-landscapers.io"
MAIN_SITE = "https://data-landscapers.io"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — Data Landscapers</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{ga}
</head>
<body>
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="container">
    <!-- The title and the page bars pin under the site chrome, as a country report's head does
         (Bill, 2026-10-22): `report-head.js` measures the chrome and adds the class. -->
    <div class="report-head report-head--page">
    <header class="article-header">
      {feedback}
      <h1 class="article-header__title">{h1}{about}</h1>
    </header>
    {panel}
{bars}
    </div>

    <article class="article-body{body_class}">
{body}
    </article>

    <div class="colophon">
      <strong>About this page</strong>
      <dl>
        <dt>Built</dt><dd class="mono">{built}</dd>
        <dt>Source</dt><dd><code>{source}</code> &mdash; the page is that file, converted</dd>
        <dt>Licence</dt><dd><a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></dd>
      </dl>
    </div>
  </div>
  </main>

{foot}

</div>
{script}
</body>
</html>
"""


CODE = re.compile(r"(<code>)(.*?)(</code>)", re.S)
# After a `/` or a `-`, but not between two of them, and not at the very end.
BREAK_AFTER = re.compile(r"(?<=[/-])(?![/-])(?=\S)")


def soft_breaks(html: str) -> str:
    """A `<wbr>` after every `/` and `-` inside a `<code>` span.

    A filename is one unbreakable word to a browser, so a narrow column breaks
    `scripts/rebuild.py --reports all` after the `p` and starts the next line
    with `y`. `<wbr>` marks where a break is allowed without adding a character
    — nothing is inserted into the text, so the path still copies out whole —
    and the browser takes the last one that fits instead of chopping mid-word.
    `overflow-wrap` in `methodology.css` remains the fallback for a segment
    still too long for its column, which is what `--reports` would be.

    Applied to every page here, not just the one with narrow columns: a `<wbr>`
    where a break is never needed does nothing at all."""
    return CODE.sub(
        lambda m: m.group(1) + BREAK_AFTER.sub("<wbr>", m.group(2)) + m.group(3),
        html)


TABLE = re.compile(r"^<!--\s*table:\s*(\S+?)\s*(?:\|\s*(.*?))?\s*-->\s*$")
RULE = re.compile(r"^\|?[\s:|-]+\|?\s*$")


def csv_button(href: str) -> list[str]:
    """The download, as a raw HTML block — blank lines either side so markdown leaves it be."""
    return ["", f'<p class="lookup-csv"><a class="btn btn--sm" href="{href}" download>'
                f'&darr; CSV</a></p>', ""]


def md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    def cell(v: str) -> str:
        return v.replace("|", "\\|").replace("\n", " ").strip()
    return (["| " + " | ".join(cell(h) for h in header) + " |",
             "|" + "---|" * len(header)]
            + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows])


def finance_subtopics() -> tuple[list[str], list[list[str]]]:
    """Chapter, topic and sub-topic, in the taxonomy's order (Bill, 2026-11-03). The sub-topic
    lookup carries only a topic id, so the page needs the join; the download is the join too."""
    with open(CORPUS / "lookups" / "taxonomy.csv", encoding="utf-8-sig", newline="") as fh:
        tax = {r["Key"]: (int(r["Sort order"]), r["Level 1"], r["Level 2"]) for r in csv.DictReader(fh)}
    with open(CORPUS / "lookups" / "finance-subtopics.csv", encoding="utf-8-sig", newline="") as fh:
        subs = list(csv.DictReader(fh))
    rows = sorted(((tax[r["topic_id"]], n, r["label"]) for n, r in enumerate(subs) if r["topic_id"] in tax),
                  key=lambda t: (t[0][0], t[1]))
    return ["Chapter", "Topic", "Sub-topic"], [[t[1], t[2], label] for t, _, label in rows]


# A directive naming `derived/<name>` draws a table built here rather than read from one file.
DERIVED = {"finance-subtopics": finance_subtopics}


def lookup_tables(text: str, out_dir: Path) -> str:
    """Draw every `<!-- table: … -->` from its file, and put a CSV button on every table.

    A directive names a path from the repo root and, optionally, the columns to show; the
    download is the whole file whatever the page shows. A table still written in the
    markdown is written out as `{section-slug}.csv`. CSVs this run did not write are
    deleted, so a table taken off the page takes its download with it. A directive naming
    a missing file or column stops the build: a page quietly missing a list looks finished."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lines, out, heading, written, i = text.splitlines(), [], "", set(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("## "):
            heading = ln[3:].strip()
        m = TABLE.match(ln)
        if m and m.group(1).startswith("derived/"):
            name = m.group(1).split("/", 1)[1]
            if name not in DERIVED:
                raise SystemExit(f"methodology.py: no derived table {name!r} for {heading!r}.")
            header, rows = DERIVED[name]()
            with open(out_dir / f"{name}.csv", "w", encoding="utf-8-sig", newline="") as fh:
                csv.writer(fh, lineterminator="\n").writerows([header] + rows)
            written.add(f"{name}.csv")
            out += csv_button(f"{name}.csv") + md_table(header, rows)
            i += 1
            continue
        if m:
            src = CORPUS / m.group(1)
            if not src.exists():
                raise SystemExit(f"methodology.py: the {heading!r} table reads {m.group(1)}, "
                                 f"which is not there.")
            with open(src, encoding="utf-8-sig", newline="") as fh:
                header, *rows = [r for r in csv.reader(fh) if r]
            # A row dated in `removed` has left the frame but keeps its id in the lookup
            # (indicators.csv, 2026-10-21); the page lists what is live, the download keeps all.
            if "removed" in header:
                k = header.index("removed")
                rows = [r for r in rows if not (k < len(r) and r[k].strip())]
            if m.group(2):
                # `column as label` heads a column on the page without renaming it in the
                # file, whose headers the scripts read (Bill, 2026-10-26).
                pairs = [re.split(r"\s+as\s+", c.strip(), maxsplit=1) for c in m.group(2).split(",")]
                cols = [p[0] for p in pairs]
                gone = [c for c in cols if c not in header]
                if gone:
                    raise SystemExit(f"methodology.py: {m.group(1)} has no column "
                                     f"{', '.join(gone)} for the {heading!r} table.")
                idx = [header.index(c) for c in cols]
                header, rows = [p[-1] for p in pairs], [[r[k] if k < len(r) else "" for k in idx] for r in rows]
            if src.is_relative_to(CORPUS / "site"):
                href = Path(os.path.relpath(src, out_dir)).as_posix()
            else:
                body = with_bom(src.read_bytes())          # a site CSV carries a BOM
                if not (out_dir / src.name).exists() or (out_dir / src.name).read_bytes() != body:
                    (out_dir / src.name).write_bytes(body)
                written.add(src.name)
                href = src.name
            out += csv_button(href) + md_table(header, rows)
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and RULE.match(lines[i + 1]):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            name = f"{slug(heading)}.csv"
            with open(out_dir / name, "w", encoding="utf-8-sig", newline="") as fh:
                csv.writer(fh, lineterminator="\n").writerows(
                    [c.strip() for c in row.strip().strip("|").split("|")]
                    for k, row in enumerate(block) if k != 1)
            written.add(name)
            out += csv_button(name) + block
            continue
        out.append(ln)
        i += 1
    for f in out_dir.glob("*.csv"):
        if f.name not in written:
            f.unlink()
    return "\n".join(out) + "\n"


def convert(md_path: Path, text: str | None = None) -> str:
    """The page's markdown, as HTML.

    **`nl2br`, because a line break in these files is meant** *(Bill, 2026-09-09)*.
    Markdown's own rule joins a continuation line to the one above it with a space, so

        - **Geographical**
          All documents are tagged with one or more country codes.

    published as one run-on line with the label swallowed into the sentence. Every
    such break in `content/` is deliberate — a bold label, then what it means — and
    there are eleven of them, all in `methodology.md`. Nothing else moves: rendering
    all four pages with and without the extension differs by exactly those `<br>`s,
    tables and every other list included.

    **The convention it fixes is that prose here is not hard-wrapped.** One paragraph
    is one line, however long, and a break is a break. A future editor who wraps a
    long sentence for tidiness will see the wrap on the page, which is the trade for
    having the breaks that are meant come out.
    """
    return soft_breaks(markdown.markdown(
        md_path.read_text(encoding="utf-8") if text is None else text,
        extensions=["tables", "attr_list", "sane_lists", "toc", "nl2br"]))


# The sector systems page draws its sections from the working notes themselves, so they cannot
# disagree (Bill, 2027-01-01). Order and headings are here; a note not listed follows under its
# own file name, so a new sector's note reaches the page without an edit.
NOTES = re.compile(r"<!-- notes: (\S+) -->")
NOTE_HEADS = {"sector-systems": "Rules for every sector", "sector-systems-health": "Health",
              "sector-systems-education": "Education",
              "sector-systems-identity": "Identity and civil registration",
              "sector-systems-agriculture": "Agriculture and land"}
# "*(Bill, 2026-12-31)*", "*(R236)*": who ruled and under which register line, which no reader can follow up
# Working detail a note keeps and the page does not: paths, scripts, models, costs (Bill, 2027-01-01)
INTERNAL = re.compile(r"<!-- internal -->.*?<!-- /internal -->", re.S)
RULING = re.compile(r"[ \t]*\*\((?:Bill|R\d+)\b[^)]*\)\*[ \t]*")


def note_sections(text: str) -> str:
    """Each note as a `##` section: front matter and title off, its status line first, its own
    headings one level down with the section in their ids, and a note's file name made a link."""
    def draw(m: re.Match) -> str:
        found = {p.stem: p for p in sorted(CORPUS.glob(m.group(1)))}
        order = [s for s in NOTE_HEADS if s in found] + [s for s in found if s not in NOTE_HEADS]
        heads = {s: NOTE_HEADS.get(s) or s.removeprefix("sector-systems-").replace("-", " ").capitalize()
                 for s in order}
        out = []
        for stem in order:
            _, front, body = found[stem].read_text(encoding="utf-8").split("---\n", 2)
            status = re.search(r"^status:\s*(.+)$", front, re.M)
            body = re.sub(r"\A\s*# .*\n", "", body)
            body = INTERNAL.sub("", body)
            if "internal -->" in body:      # an unmatched marker would publish what it was meant to hide
                raise SystemExit(f"methodology.py: {stem}.md has an internal marker without its pair")
            body = re.sub(r"\n{3,}", "\n\n", body)
            body = RULING.sub(" ", body)
            body = re.sub(r" +([.,;:])", r"\1", re.sub(r"(?<=\S) +$", "", body, flags=re.M))
            body = re.sub(r"^ +(?=[A-Z*`])", "", body, flags=re.M)
            body = re.sub(r"^ {3}(?=- )", "    ", body, flags=re.M)     # Python-Markdown nests at four spaces
            at = slug(heads[stem])
            body = re.sub(r"^(#{2,5}) (.+?)[ \t]*$",
                          lambda h: f"#{h[1]} {h[2]} {{#{at}-{slug(h[2])}}}", body, flags=re.M)
            for other in order:
                body = body.replace(f"`{other}.md`", f"[{heads[other]}](#{slug(heads[other])})")
            line = f"*Status: {status[1].strip()}.*\n\n" if status else ""
            out.append(f"## {heads[stem]}\n\n{line}{body.strip()}\n")
        return "\n".join(out)
    return NOTES.sub(draw, text)


def slug(heading: str) -> str:
    """The id the `toc` extension assigns — kept in step by test, not by import."""
    return re.sub(r"[^\w\s-]", "", heading.lower()).strip().replace(" ", "-")


def toc_bar(links: list[tuple[str, str]], label: str, current: str | None = None) -> str:
    """The site's one idiom for a jump bar — `.article-toc` in main.css: terracotta
    small caps separated by middots, closed below by a single rule (the bulletin's
    category bar is the sibling use). Links only, never a plain word: everything in
    the bar is styled by `.article-toc a`, so unlinked text sitting in it would come
    out as 18px body type beside 0.72rem mono. The link whose text is `current` is the
    page one is on, marked `aria-current` as the country reports mark theirs."""
    sep = '\n<span class="article-toc__sep" aria-hidden="true">&middot;</span>\n'
    mark = ' aria-current="true"'
    body = sep.join(f'<a href="{href}"{mark if text == current else ""}>{text}</a>'
                    for href, text in links)
    return f'<nav class="article-toc" aria-label="{label}">\n{body}\n</nav>\n'


# Pages the bar links that this script does not build, as site-root paths. The table
# metadata is built by `datasets.py` at `/datasets/metadata/`, where every dataset's
# Metadata button points, and is listed here as a methodology page (Bill, 2026-09-30);
# it carries the bar too (Bill, 2026-10-22). The Maturity Assessment's methodology is
# built by `maturity-site.py` and joined the set the same day.
ELSEWHERE = [("methodology/maturity/", "Maturity Assessment"),
             ("datasets/metadata/", "Table Metadata")]


def see_also(here: str) -> str:
    """Every page of the set, from `PAGES`, then `ELSEWHERE`, the one at `here` (its site-root
    path) included and marked current, as in the country reports (Bill, 2026-10-22)."""
    root = "../" * here.count("/")
    pages = [("methodology/" + (p["slug"] + "/" if p["slug"] else ""), p["nav"])
             for p in PAGES] + ELSEWHERE
    links = [("./" if path == here else root + path, nav) for path, nav in pages]
    return toc_bar(links, "Pages in this section",
                   current=next(nav for path, nav in pages if path == here))


def contents_strip(md_path: Path) -> str:
    """This page's own `##` sections, as anchors."""
    h2s = [ln[3:].strip() for ln in note_sections(md_path.read_text(encoding="utf-8")).splitlines()
           if ln.startswith("## ")]
    return toc_bar([(f"#{slug(h)}", h) for h in h2s], "Sections of this page")


def indent(html: str) -> str:
    return "\n".join("      " + ln if ln.strip() else ln for ln in html.splitlines())


# The hub and its four annexes. `slug` is both the content file's stem (minus the
# `methodology-` prefix the lookups file still carries) and the directory under
# `/methodology/`; `h1` is the page's own title and `nav` the label the see-also
# bar uses for it — the two differ where a heading wants sentence case and a nav
# label wants to name the page. `strip` asks for a contents bar. `body` is an extra
# class on `<article>`, for the one page with geometry of its own; the rules are in
# `methodology.css` and there is no second use of it yet.
PAGES = [
    dict(source="methodology.md", slug="", h1="Methodology",
         title="Methodology", nav="Methodology", strip=False, body="", tables=False,
         description=("How the Data Landscapers corpus is built: what is collected, "
                      "how it is classified, how figures are dated, and what the "
                      "repository does not claim.")),
    dict(source="document-lifecycle.md", slug="document-lifecycle",
         h1="The life of a document", title="Methodology — document lifecycle",
         nav="Document Lifecycle", strip=True, body="", tables=False,
         description=("One document's journey through Corpus, from a Somali news "
                      "site to three published reports: how it was found, screened, "
                      "classified, stored, and turned into a dated claim.")),
    # Plain English on how claims are kept true: sources, screening, the checks, the claim audit
    # and the editor's rulings (Bill, 2026-12-01).
    dict(source="quality-assurance.md", slug="quality-assurance",
         h1="Quality assurance", title="Methodology — quality assurance",
         nav="Quality Assurance", strip=True, body="", tables=False,
         description=("How Corpus keeps hallucinations and fake news off the site: published, "
                      "open sources for every claim, screened origins, checks before and after "
                      "publishing, nightly claim checking and human rulings.")),
    dict(source="process-inventory.md", slug="process-inventory",
         h1="Process inventory", title="Methodology — process inventory",
         nav="Process Inventory", strip=False, tables=False,
         body=" article-body--inventory",
         description=("Every procedure Corpus runs, in the order the work happens: "
                      "what each step does, and which instruction file or script "
                      "does it.")),
    dict(source="changelog.md", slug="changelog", h1="Change log",
         title="Methodology — change log", nav="Change Log", strip=False, body="",
         tables=False,
         description=("Changes to Corpus that affect readers, newest first: what "
                      "changed and what it means for you.")),
    # Charts and tables drawn at build time by `site_statistics.py` (Bill, 2026-11-23).
    dict(source="statistics.md", slug="statistics", h1="Statistics",
         title="Methodology — statistics", nav="Statistics", strip=True,
         body=" article-body--stats", tables=False, stats=True,
         description=("Documents added to the corpus by month, country and topic, "
                      "site use by week, and recent citations.")),
    dict(source="methodology-lookups.md", slug="lookups", h1="Process lookups",
         title="Methodology — process lookups", nav="Process Lookups",
         strip=True, body="", tables=True,
         description=("The fixed lists behind the corpus: country and region codes, "
                      "the topic taxonomy, the journals, newspapers, financiers "
                      "and institutions the sweeps search.")),
    dict(source="sector-systems.md", slug="sector-systems", h1="Sector systems",
         title="Methodology — sector systems", nav="Sector Systems",
         strip=True, body="", tables=False,
         description=("The rules behind the Sector systems dataset: what counts as a system, "
                      "the system types for each sector, and how status is decided.")),
]


def build(md_path: Path, out_dir: Path, *, h1: str, title: str, description: str,
          canonical: str, depth: int, bars: str = "", body_class: str = "",
          tables: bool = False, stats: bool = False) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    text = note_sections(indicators_lib.fill_counts(md_path.read_text(encoding="utf-8")))
    if tables:
        text = lookup_tables(text, out_dir)
    if stats:
        import site_statistics
        text = site_statistics.fill(text)
    # One ⓘ for every page in the section, from content/info.md (Bill, 2026-10-22).
    about, panel = info("Methodology")
    (out_dir / "index.html").write_text(external_links(PAGE.format(
        about=about, panel=panel,
        feedback=feedback(title, canonical),
        h1=h1, title=title, description=description, canonical=canonical,
        base=SITE_BASE, main=MAIN_SITE, body_class=body_class,
        chrome=chrome('methodology', depth=depth), foot=foot(depth=depth),
        styles=styles(depth, "methodology.css"), ga=ga(),
        bars=indent(bars), script=script("report-head.js", depth),
        body=indent(convert(md_path, text)),
        source=(NOTES.search(md_path.read_text(encoding="utf-8")) or [0, md_path.relative_to(CORPUS).as_posix()])[1],
        built=date.today().isoformat(),
    )), encoding="utf-8")
    return len(md_path.read_text(encoding="utf-8").split())


def main() -> int:
    for page in PAGES:
        src = CONTENT_DIR / page["source"]
        if not src.exists():
            raise SystemExit(
                f"methodology.py: content/{page['source']} is missing. The page is "
                f"that file; there is nothing to build without it.")

    for page in PAGES:
        src = CONTENT_DIR / page["source"]
        out = OUT / page["slug"] if page["slug"] else OUT
        depth = 2 if page["slug"] else 1
        url = f"/methodology/{page['slug']}/" if page["slug"] else "/methodology/"
        words = build(
            src, out, h1=page["h1"], title=page["title"],
            description=page["description"], canonical=f"{SITE_BASE}{url}",
            depth=depth, body_class=page["body"], tables=page["tables"],
            stats=page.get("stats", False),
            bars=see_also(url.lstrip("/"))
            + (contents_strip(src) if page["strip"] else ""))
        print(f"methodology: {words:,} words -> site{url}index.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
