#!/usr/bin/env python3
"""
report-render.py — standing. Renders a report from its ledger (`documentation/report-layer.md` §5).

**The script owns everything outside the narrative markers; the model owns everything inside
them.** A render rebuilds the front matter, the section tables and the gaps table from
`outputs/reports/{unit}/ledger.csv` and `gaps.csv`, and **carries every existing
`<!-- narrative: key -->` block across untouched**. That is what makes a format change cost a
render rather than a redraft.

**Two documents, one ledger** (`documentation/report-layer.md` §1). *Status* renders the current rows,
and *monthly* renders the rows whose `published` falls in the window. Both are sliced from the same
file. The progress report was a third, and retired on 2026-11-29 (R164): the maturity assessment
says what changed in each indicator's last twelve months, and the per-unit `indicators.csv` it
rendered from is frozen.

**The window closes on the day the document last changed, not on the month's last day and not on
the day the build ran** (§2). The base is swept nightly and that is what these reports are for; a
monthly covering July that stopped at 31 July would hold the first days of August back for a
month. There are no issues: each unit has one monthly, a living document whose window slides. **Selection always runs to today** — a record published this morning is in
scope — but a build that finds nothing new to say leaves the document, and the window it prints,
exactly where they were *(Bill, 2026-08-14)*. `period:` is therefore the window the document
draws on, `compiled:` the day it last changed, and the two always agree.

**One renderer, a profile per process.** A country unit takes its sections from the ten Level-1
chapters of `lookups/taxonomy.csv`, in that file's own order, and issues both documents;
an `X__` region unit reads `lookups/report-region-sections.csv`,
calls its objects bodies rather than systems, and issues **a monthly update only, never a status
report** (`REPORT-REGION.md`). Everything else — the ledger, the markers,
the windows, the checks — is the same code on the same schema.

Modes:
  --links     slug -> URL for every source slug in the ledger, resolved through `index/`.
              Unresolvable slugs are printed as UNRESOLVED and **must not be cited** — a URL
              reconstructed from a remembered pattern is indistinguishable from a real one.
  --render    write the document(s) named by --doc (default: status).
  --doc       status | monthly | all.
  --month     YYYY-MM — the month the monthly's window opens in. Default: the last closed month.
  --end       YYYY-MM-DD — close the window here rather than at today. For rebuilding a
              document to a stated date rather than to now.
  --absences  SLUGS — add the emitted absence block to these status sub-sections, or `all`.
              Every `--render` that reaches an initialised unit's status rewrites the blocks
              already there, from the maturity assessment (R151); nothing else in the baseline.
  --check     Checks G, I, J, L and M over every rendered document in the folder.
              G: every http(s) URL is held in `index/`. I: no status or movement value outside
              the closed vocabularies, and every ***Not held*** row present in `gaps.csv`.
              J: no document compiled before the ledger's newest source. L: no narrative block left unwritten. M: every row
              that states a position cites a source that resolves. Exits non-zero on a miss. A report that
              fails G or M is not published; one that fails L is not finished; one that fails J
              needs a re-render.

Usage:
  python scripts/report-render.py --unit DZA --links
  python scripts/report-render.py --unit DZA --render --doc all --month 2026-07
  python scripts/report-render.py --unit DZA --render [--today YYYY-MM-DD]
  python scripts/report-render.py --unit DZA --check
"""
import argparse
import collections
import csv
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import status_lib  # noqa: E402
import taxonomy_lib  # noqa: E402
import vault_lib  # noqa: E402
from copy_lib import copy_md  # noqa: E402

ROOT = vault_lib.ROOT
REPORTS = os.path.join(ROOT, "outputs", "reports")
COUNTRIES_CSV = os.path.join(ROOT, "lookups", "countries.csv")

# **One renderer, one profile per report process** (`documentation/report-layer.md` §5). What differs
# between a country report and a region one is its section map, what its object column is called,
# and which documents it issues — not the rendering. A region issued the **progress
# report only** until 2026-09-02 (`REPORT-REGION.md`); it now issues the monthly too, on the same
# renderer, because `render_monthly()` never assumed a taxonomy section map or a status report to
# defer to — it already read `sections(unit)` and `profile(unit)` for both. Only the status report
# stays refused: no region has ever had one to open, and asking for it is refused here rather than
# branched around by every caller, so `--doc all` still means *all of this unit's documents* and a
# region yields two rather than crashing on a third it does not have.
PROFILES = {
    # **A country progress report opens on its own numbers, with no preamble above them** *(Bill,
    # 2026-08-25)*. The paragraph that used to sit here said three things a reader either already
    # knew or could not use: that it was compiled from the base, that its sections follow the status
    # report, and that its window runs to the date of issue rather than the month's close — the
    # last of which is a note about how the window is cut, in the place where what the window
    # *found* belongs. A region keeps an opener because its sections are not the taxonomy's and
    # nothing else on the page says so.
    "country": {"sections": None,
                "object": "System or instrument", "objects": "systems and instruments",
                "docs": ("status", "monthly"),
                "sections_note": ""},
    "region": {"sections": "report-region-sections.csv",
               "object": "Body, instrument or system", "objects": "bodies, instruments and systems",
               "docs": ("monthly",),
               "sections_note": "Sections run from the region's institutions outwards to what "
                                "funds them."},
}


def profile(unit):
    return PROFILES["region" if unit.startswith("X") else "country"]


def initialised(unit):
    """True where this unit's status report was written by `STATUS-INIT` and is no longer a
    ledger render.

    **An initialised unit stops issuing a rendered status report** *(Bill, 2026-08-15)*. Once
    `STATUS-INIT` has run, `{unit}-status.md` is a narrative baseline compiled from the wiki, the
    AfDB dataset and the finance table — not a table of ledger rows — and re-rendering it from
    `ledger.csv` does not update it, it destroys it and reports a normal build. That is the one
    failure here with no warning attached: the render succeeds, the file is well-formed, and what
    it replaced is only in git.

    So the document set is narrowed rather than the renderer branched. `PROFILES[...]["docs"]`
    already models which documents a unit issues, and a region already refuses a document it does
    not issue rather than rendering it empty; an initialised country is the same shape of fact.
    Keeping `--doc all` meaning *all of this unit's documents* is what makes the existing callers
    — BUILD stage 4, `rebuild.py --reports` — safe without any of them knowing about this.

    The test itself is `status_lib.is_baseline()` — one implementation, because check G reads the
    same property per file and two copies of "is this a baseline" would eventually disagree about
    a document one of them then overwrites. It reads the frontmatter only, never the body: a status
    report that happens to mention the process by name in its prose is not thereby initialised."""
    return status_lib.is_baseline(os.path.join(REPORTS, unit, f"{unit}-status.md"))


def issues(unit):
    """The documents this unit issues today, and why any are missing from the profile's set."""
    docs = profile(unit)["docs"]
    if "status" in docs and initialised(unit):
        return tuple(d for d in docs if d != "status"), (
            "its status report is the STATUS-INIT baseline, which BUILD maintains section by "
            "section as new sources arrive and never re-renders from the ledger (BUILD.md "
            "-> Stage 4)")
    return docs, f"this unit issues {', '.join(docs)} only (REPORT-REGION.md)"

NOT_HELD = "Not held"
BASELINE_NOT_HELD = "Baseline not held"
NO_CHANGE = "No change"
# The ways a region ledger's `position_start` says it has none, lower-cased. Whole-cell matches
# only: a cell that explains *why* it has no start ("Not held: the 2022 edition is not…") keeps
# its explanation.
NO_BASELINE = {"not held", "baseline not held", "not previously held by this base",
               "not held in the base", "not previously held by this repository",
               "not held in the repository", "no account held"}
MARKER = re.compile(r"<!-- narrative: ([a-z0-9-]+) -->\n(.*?)\n<!-- /narrative -->", re.S)

# The two vocabularies, documentation/report-layer.md §3. They are STEMS: a value may be followed by a
# comma and a qualifying clause ("Implemented, under appeal"), and check I tests the stem.
STATUSES = ("Implemented", "Piloting", "In development", "Planned", "Discontinued", "Enacted",
            "Under review", NOT_HELD)
# `Movement` is accepted beside `Advanced` since 2026-09-11, when the region progress report (retired
# 2026-11-29, R164) printed the one as the other; ledgers written since may say either.
MOVEMENTS = ("Advanced", "Movement", "Stalled", "Regressed", "Closed", NO_CHANGE,
             BASELINE_NOT_HELD)


def stem(value):
    """The part of a status or movement value before its qualifying clause."""
    return (value or "").split(",")[0].strip()


# Both glossaries live in `content/document.md` now (Bill, 2026-08-19). They are markdown
# on the way into a markdown document, so `copy_md` rather than `copy`.
VOCAB = copy_md("document", "status-vocab")


def anchor(label):
    """A heading's id, the way `markdown`'s `toc` extension slugifies it.

    Kept identical because these ids are what the reports' contents bar links to and what
    `render.py` writes onto the `<h2>` — two slugifiers that agree today and drift tomorrow give a
    nav bar of dead links, which is exactly the failure `bulletin.py` avoids by importing the
    extension's own `slugify` rather than writing a second one. Here the labels are ten known
    strings from `taxonomy.csv` rather than arbitrary prose, so a five-line rule is enough and it
    costs the report layer no dependency on `markdown`; `test_report_sections.py` asserts the two
    agree over the whole vocabulary."""
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def sections(unit):
    """[(order, section, key)] in document order, and {subject: (section, key)}.

    **A country report's sections are the taxonomy's ten Level-1 chapters, in `lookups/
    taxonomy.csv`'s own sort order** *(Bill, 2026-08-25)*. `taxonomy_lib`'s docstring has been
    holding this open since 2026-08-19 — *"Labels here; ordering not yet … when he says, `sort_key`
    is what they should use"* — and he has now said, for all three documents at once.

    What it replaces is `lookups/report-country-sections.csv`, a second grouping of the same 38
    subjects into six sections of its own. Two groupings is one too many, and the cost was not
    only that the reports opened on a different chapter from the status baseline beside them: the
    two maps **disagreed about where a subject belonged**, so `gov.legislate` sat under
    *Infrastructure* and `dpi.govtech` under *Governance and regulation*, and a subject mapped into
    two sections printed its sub-heading twice in one document. Deriving the section from the row's
    own subject makes that unrepresentable — a subject has exactly one Level-1 parent, so it can
    reach exactly one chapter.

    A region still reads `report-region-sections.csv`, and should: its sections run from the
    region's institutions outwards to what funds them, which is a different document about
    different objects and not a view of the taxonomy at all."""
    spec = profile(unit)["sections"]
    if spec is None:
        by_key, subj = {}, {}
        for key in taxonomy_lib.keys():
            l1 = taxonomy_lib.level1(key)
            if l1 not in by_key:
                by_key[l1] = (len(by_key), anchor(l1))
            subj[key] = (l1, by_key[l1][1])
        return sorted((o, l1, k) for l1, (o, k) in by_key.items()), subj
    by_key, subj = {}, {}
    with open(os.path.join(ROOT, "lookups", spec), encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            by_key[r["section_key"]] = (int(r["section_order"]), r["section"])
            subj[r["subject"]] = (r["section"], r["section_key"])
    ordered = [(o, s, k) for k, (o, s) in by_key.items()]
    return sorted(ordered), subj


def section_of(r, subj):
    """The section a ledger row renders under — **derived from its subject, not read off the row**.

    `ledger.csv` still carries a `section` column and `normalise_ledger()` keeps it in step, but
    nothing renders from it any more. A row's subject is its classification; its section is a view
    of that classification, and a stored view is a copy that can disagree with what it is a view of.
    It did: 2026-08-25 found rows whose `section` named a chapter their subject does not belong to,
    which printed them under the wrong heading with no check able to see it."""
    hit = subj.get((r.get("subject") or "").strip())
    return hit[0] if hit else (r.get("section") or "").strip()


def by_subject(rows):
    """[(subject, [rows])], grouped and ordered by `taxonomy.csv`'s sort order (§1, §5).

    A subject with no rows is simply absent from the result — which is what keeps an
    empty subject from printing a sub-heading with nothing under it in either a table
    section (status, progress) or a narrative one (monthly)."""
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r.get("subject") or "").strip()].append(r)
    return sorted(groups.items(), key=lambda kv: taxonomy_lib.sort_key(kv[0]))


def normalise_ledger(path, subj):
    """Reorders `ledger.csv` in place by `taxonomy.csv` sort order, then name, and brings each
    row's `section` into step with its subject.

    The reorder is item 1 of the 2026-08-10 report-structure change: a row's position in the file
    should follow the taxonomy, not the order a run happened to add it in.

    **The `section` rewrite is new** *(2026-08-25)*, and it is a consequence of the column no longer
    being read. `section_of()` derives the chapter from the subject, so the stored value renders
    nothing — and a column that nothing reads is a column that quietly goes wrong, which is how
    rows came to carry a section their subject does not belong to. Writing the derived value back
    keeps the file readable on its own terms and makes the disagreement impossible rather than
    merely unlikely. A row whose subject the taxonomy does not carry is left exactly as it is: the
    fix there is the subject, and overwriting the section would hide it.

    Content, `row_id`s and the file's column order are otherwise untouched, and the file is only
    rewritten when something would actually change — a ledger already in order is not rewritten,
    so this never manufactures a diff."""
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = reader.fieldnames
        rows = [r for r in reader if not vault_lib.blank_csv_row(r)]
    if not rows:
        return False
    before = [dict(r) for r in rows]
    if "section" in (fieldnames or []):
        for r in rows:
            hit = subj.get((r.get("subject") or "").strip())
            if hit:
                r["section"] = hit[0]
    key = lambda r: (taxonomy_lib.sort_key((r.get("subject") or "").strip()),
                     (r.get("name") or "").lower())
    rows = sorted(rows, key=key)
    if rows == before:
        return False
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    return True


def place_name(code):
    with open(COUNTRIES_CSV, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if (r.get("iso-3") or "").strip() == code:
                return (r.get("country-name") or code).strip()
    return code


def read_csv(path):
    """Reads a report-layer CSV (ledger, gaps) — utf-8-sig so a BOM-written file
    never turns its first column name into `\\ufeffrow_id` and silently drops every
    keyed lookup on it (fixed 2026-08-10, token review task 7, note 199 — SLE's
    ledger carried a BOM and `--check` died on `KeyError: 'row_id'`)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return [r for r in csv.DictReader(fh) if not vault_lib.blank_csv_row(r)]



CATALOGUE = os.path.join(ROOT, "outputs", "catalogue", "catalogue-internal.csv")
CATALOGUE_STAMP = os.path.join(ROOT, "outputs", "catalogue", "catalogue-stamp.json")
SITE_BASE = "https://corpus.data-landscapers.io"

_CATALOGUE = None


def catalogue_rows():
    """`outputs/catalogue/catalogue-internal.csv`, read once per run and checked against `raw/`.

    **The report layer resolves its citations against the catalogue, not against
    `index/`** *(Bill, 2026-08-14)*. The catalogue is Corpus's own committed artefact — a
    `slug -> url` table for every record in `raw/`, built by stage 2 of the same run — and the
    index is local scaffolding that stage 2 happens to build it from. Citing the published view
    rather than the scaffolding means what a document links to is the rows a reader can
    download and check. Verified 2026-08-14 that the two agree exactly: 9,404 URLs each,
    identical maps, over all 5,189 slugs the 57 ledgers cite.

    **It reads the internal table rather than `raw-catalogue.csv` as of 2026-09-09**, because
    the slug came out of the download that day (`build-catalogue.py` -> `CSV_COLS`): a key into
    OSINT's tree is a handling detail rather than a fact about the document. Same rows, same
    build, one column more — what a reader downloads is still this table's public columns.

    **Resolution only.** The shape check (§7) still reads the index, because it asks a different
    question — how many sources the base holds per month, and for a region which slugs are in
    scope at all, which is a traverse of `wiki/` the catalogue does not carry. Checks G and M,
    and every link `cite()` writes into a document, come from here.

    What that trades is a cache that checked its own freshness for one that has to be checked,
    which is what the stamp below is for. A stale resolution table is not a crash but a wrong
    answer — an old URL printed with confidence, or a retired slug still resolving — so it is
    read as an error and not a warning.

    One deliberate narrowing: the catalogue lists **records**, so the 217 artefacts under `raw/`
    (PDFs and spreadsheets beside their record) are no longer slugs check M will accept. That is
    the right reading of §8 — an artefact is not a citable record, which is exactly what note 7
    of `osint-notes.md` says about the Comoros budget documents — and no ledger cites one."""
    global _CATALOGUE
    if _CATALOGUE is not None:
        return _CATALOGUE
    if not os.path.exists(CATALOGUE) or not os.path.exists(CATALOGUE_STAMP):
        raise vault_lib.StaleCatalogue(
            f"no catalogue at {CATALOGUE} — the report layer resolves every citation through it, "
            f"so there is nothing to render or check against. Run stage 2 first: "
            f"`python scripts/build-catalogue.py` (or `rebuild.py --catalogue`).")
    with open(CATALOGUE, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("slug") or "").strip()]
    if not rows:
        raise vault_lib.StaleCatalogue(
            f"{CATALOGUE} holds no records — refusing to render or check against it, because "
            f"every citation would resolve to nothing, `cite()` would fall back to plain text, "
            f"and check G would then *pass* with no links left to check.")
    _assert_catalogue_current(len(rows))
    _CATALOGUE = rows
    return _CATALOGUE


def _assert_catalogue_current(records):
    """Refuse a catalogue that `raw/` has moved past. About a second, once per run.

    The index paid for itself by rebuilding when the base moved underneath it; the catalogue
    cannot, because building it is stage 2's job and this is stage 4 or 5. So the freshness has
    to be *asserted* instead — the same walk, the same two numbers, but the answer is stop rather
    than rebuild, since rebuilding here would put a stage's output in another stage's hands.

    Counted as well as timed: a deleted record moves no mtime, and a catalogue still carrying it
    resolves a slug the base no longer holds — a citation that publishes and then breaks, which
    is the failure `osint-notes.md`'s slug-permanence constraint exists to prevent.

    **A record that arrived after the catalogue was built is ignored, and that is the whole of
    what changed on 2026-09-08** *(Bill's call: a cycle ignores what OSINT sends after it has
    started)*. The three ways `raw/` can move are not one thing:

    - a record **deleted** — the catalogue resolves a slug the base no longer holds. Stop.
    - a record **changed** — the catalogue's URL for it may be wrong, and a stale table does not
      fail, it answers wrongly. Stop.
    - a record **added** — the catalogue does not list it, so nothing resolves through it, and
      **nothing in `outputs/` can cite a source that did not exist when the prose was written.**
      Harmless.

    The old test compared a count and a high-water mtime, which conflated all three: one file
    landing in `raw/` stopped a run it could not have affected. Since OSINT works in its own
    session on its own drive and mirrors after every commit, that made any daytime cycle a race —
    the run took 50 minutes and lost it more often than not.

    **The catalogue is the pin.** Counting only records at or below the stamp's own high-water
    mark answers the question exactly: a deletion or a change moves a record out of that
    population and the count falls short; an addition never enters it. No new state, no second
    clock to keep, and the pin cannot drift from the thing it pins because it *is* that thing."""
    stamp = json.load(open(CATALOGUE_STAMP, encoding="utf-8"))
    pinned = stamp.get("raw_md_mtime_max", 0)
    files, newest, added = vault_lib.raw_md_state(since=pinned)
    if not files and not added:                         # no raw/ under ROOT at all
        raise vault_lib.StaleCatalogue(
            f"no records under {os.path.join(ROOT, 'raw')} — this run is rooted somewhere the "
            f"base does not live, so the catalogue cannot be checked against it. Run from "
            f"scripts/.workroot/, where raw/ resolves to OSINT through the junctions.")
    if files != stamp.get("raw_md_files"):
        raise vault_lib.StaleCatalogue(
            f"{CATALOGUE} is behind raw/ — {files:,} of the {stamp.get('raw_md_files', 0):,} "
            f"records it was built from are still there unchanged, so "
            f"{stamp.get('raw_md_files', 0) - files:,} have been deleted or edited since "
            f"{stamp.get('built', 'the build')}. Refusing to resolve citations against it: a "
            f"stale table does not fail, it answers wrongly. Run stage 2 first: "
            f"`python scripts/build-catalogue.py`."
            + (f" (The catalogue also holds {records:,} rows, which is not the count above.)"
               if records != stamp.get("records") else ""))
    if added:
        # Said out loud rather than passed over, because "the site is a cycle behind" and "the
        # check is broken" look identical from the outside and only this line tells them apart.
        print(f"catalogue: {added:,} record(s) have arrived in raw/ since the catalogue was "
              f"built — not in this render, and not a reason to stop it")


def raw_slugs():
    """Every source slug the base holds, whether or not it carries a citable URL.

    Kept apart from `slug_urls()` because the two absences are different defects and belong to
    different people. A slug the base does not hold at all is a mistake in the ledger — a typo, or
    a record retired since the row was written. A slug the base holds but which carries no `url:`
    and no `url_note:` is an uncitable record, which is OSINT's to fix and travels there as a note
    (§8); one carrying a `url_note:` is a documented absence and resolves through
    `slug_offline()`."""
    return {r["slug"].strip() for r in catalogue_rows()}


def slug_urls():
    """slug -> url for every record the catalogue holds.

    **A resolution table that resolves nothing is refused, not read**, in `catalogue_rows()`
    above. It is the one failure here worse than a crash: `row_url()` finds no resolvable slug,
    `cite()` falls back to plain text, and the render strips the hyperlink off every status cell
    in every document while reporting a normal build — and check G then *passes*, because a
    document with no links left has none missing. The check that exists to catch broken citations
    would certify the run that removed them all."""
    return {r["slug"].strip(): r["url"].strip()
            for r in catalogue_rows() if (r.get("url") or "").strip()}


def slug_offline():
    """slug -> the catalogue entry, for records held with a documented absence of a URL.

    **A blank `url:` with a `url_note:` is not a missing field; it is a finding** *(OSINT,
    `corpus-notes` 22, resolved 2026-09-07)*. `wiki/schemas.md` §4 admits a record whose
    URL is blank where the note states a dated, exhausted search — what was tried, when, and
    why the absence is final — and the record itself, usually with an `artefact:` file beside
    it, is then the source. Corpus read the empty field alone, so every one of these resolved
    to nothing: `cite()` dropped the link, check M called the record uncitable and OSINT's to
    fix, and the fact was quietly left out of the report. Nothing false was published — the
    failure was lossy, not wrong — but nine records' worth of evidence was invisible, and any
    future record built this deliberate, spec-compliant way would have gone the same way.

    **What it resolves to is Corpus's own catalogue, not the artefact.** Three routes were
    open. Serving the held file is refused by `design.md` §8 — `outputs/` carries metadata and
    compiled prose, never a verbatim source body — and republishing a third party's document
    is a licensing exposure this side does not get to take on its own. A page per record is a
    new page type on the site, and not one built for this. What is left is
    the route that already exists: the catalogue page reads `#q=` off the fragment and
    prefills its search, so `/catalogue/#q={slug}` lands a reader on the record's own row —
    title, publisher, date, and the `url_note` itself in the CSV beside it. The reader gets
    the evidence trail; the claim keeps a link it can be checked through; and nothing is
    invented to make that true.

    **That search had to be taught the slug**, which was not in the page's search blob before
    2026-09-07 (`catalogue.py`, field 7): the link would have landed on an empty result, which
    is worse than no link at all. It is a substring search and stays one, so a slug that is a
    prefix of another lands on both — one of the nine, `…-nigeria-national-digital-cloud-policy`,
    shares its opening with the announcement record beside it. Two adjacent rows for the same
    policy is a reader finding the record, not failing to; an exact-match syntax to reduce it to
    one would be a page feature bought for a single case.

    Kept apart from `slug_urls()` because the two are different claims. A `slug_urls()` entry
    says *the publisher has this at that address*; this says *we hold it, nobody publishes it,
    and here is what was searched*. Both belong in check G's held set, and `check_links()` adds
    this one there explicitly — the target is a page of Corpus's own catalogue, so it is held by
    construction."""
    return {r["slug"].strip(): f"{SITE_BASE}/catalogue/#q={urllib.parse.quote(r['slug'].strip())}"
            for r in catalogue_rows()
            if not (r.get("url") or "").strip() and (r.get("url_note") or "").strip()}


def slug_titles():
    """title -> the slugs of the records carrying it, for check M's title-form refusal.

    **A title-shaped slug is a slug** *(housekeeping 36, 2026-10-26)*. About 1,600 records in
    this base are keyed by `YYYY-MM-DD {title}` rather than a hyphenated stem, because the slug is
    the record's file name and OSINT names some files that way; 1,485 indicator citations in 54
    units use them and every one resolves. What is a defect is a citation by the record's *title*
    — the `title` column, which differs from the slug by the date prefix or by its wording — and
    that is a target the base does not hold. This table lets check M say which record was meant
    rather than calling it a mistyped slug."""
    out = {}
    for r in catalogue_rows():
        t, s = (r.get("title") or "").strip(), r["slug"].strip()
        if t and t != s:
            out.setdefault(t, []).append(s)
    return out


def citable():
    """Every slug a document may link, and where to. The renderer's table, and check M's.

    The publisher's own address wherever there is one, and the catalogue entry for the records
    that documented having none. A slug in both would be a contradiction the catalogue cannot
    produce — `slug_offline()` selects on `url` being blank — so the merge order does not
    matter and the publisher's address is put second to say which one wins if it ever does."""
    return {**slug_offline(), **slug_urls()}


def ledger_slugs(rows):
    seen = []
    for r in rows:
        for s in (r.get("sources") or "").split("|"):
            s = s.strip().strip("[]")
            if s and s not in seen:
                seen.append(s)
    return seen


def existing_blocks(path):
    if not os.path.exists(path):
        return {}
    return {m.group(1): m.group(2) for m in MARKER.finditer(open(path, encoding="utf-8").read())}


def link_target(url):
    """A URL safe to put inside `[text](...)`.

    A literal parenthesis closes the markdown link early, so `…XRoad%20BJ%20(1).pdf` renders as a
    dead link to `…XRoad%20BJ%20(1` and reads to check G as a URL the index does not hold. Percent-
    encoding the parens is lossless and the only difference from the held URL, so `check` compares
    against both forms rather than treating this as a missing link."""
    return url.replace("(", "%28").replace(")", "%29")


def row_url(r, urls):
    """The URL the row's current position rests on — its first resolvable source slug.

    Sources are listed with the one that establishes the present status first, so the first
    that resolves is the citation for the status cell."""
    for s in (r.get("sources") or "").split("|"):
        s = s.strip().strip("[]")
        if s and s in urls:
            return link_target(urls[s])
    return ""


def cite(value, r, urls):
    """A status cell, hyperlinked to the source it rests on.

    **The link goes on the status, not on the name.** The name is the object; the status is the
    claim, and the claim is what a reader wants to check. A ***Not held*** row carries no link
    because there is nothing behind it to link to — which is the point of the marker."""
    text = mark(value)
    if stem(value) in (NOT_HELD, BASELINE_NOT_HELD) or not value:
        return text
    url = row_url(r, urls)
    return f"[{text}]({url})" if url else text


SLUG_CITE = re.compile(r"\[([^\]]+)\]\(((?:[^()]|\([^()]*\))*)\)")
"""A citation in drafted prose: a label, and a target that should be a catalogue slug.

**The target deliberately admits spaces, and balanced parentheses, because this base's slugs
carry both.** A slug is a record's own title — `2025-11-08 Digital 2026 Eritrea (DataReportal)`
is one of 364 in the catalogue holding a bracketed qualifier — so a pattern stopping at the
first `)` would cite half of one and leave `)` printing as text. Admitting spaces has a second
purpose: a tighter pattern would simply fail to match an ill-formed
citation, and an unmatched one is not caught — it passes through
untouched and prints in the document as literal `[label](not a slug)`, which is markdown's own
behaviour for a target with a space in it. Matching it is what lets `cite_prose()` drop the dead
link and report it, and what lets check M name it. Found on a ZAF row whose `sources` field
holds a book chapter's title rather than a slug."""


def cite_prose(text, urls, unresolved):
    """Drafted indicator prose with its citations resolved from slugs to URLs.

    **The prose cites the base, not the web** *(`progress-report-redesign.md` §2)*. A drafter
    writes `[the roadmap was gazetted](2026-07-24-sa-dcdt-roadmap)` — a catalogue slug, the same
    identifier the ledger's `sources` field carries — and the slug becomes a URL here, at render
    time, exactly as `cite()` has always done for a status cell. Writing the URL directly would
    pin the document to an address the catalogue may later correct, and would let prose cite
    something the base does not hold at all.

    An unresolvable target keeps its label and loses its link, and is counted into `unresolved`
    so the run says so. That fallback is the trap `slug_urls()` names — a document with no links
    left has none missing, so check G would certify the render that stripped them — which is why
    check M tests every citation in this prose against the base independently, and fails.
    """
    def sub(m):
        label, target = m.group(1), m.group(2)
        if target.startswith(("http://", "https://", "#")):
            return m.group(0)          # left alone; check M refuses a raw URL in this prose
        if target in urls:
            return f"[{label}]({link_target(urls[target])})"
        unresolved.append(target)
        return label
    return SLUG_CITE.sub(sub, text or "")


def cell(text):
    """Prose made safe to sit in a markdown table cell.

    A literal pipe ends the cell and shifts every column after it; a newline ends the row. Both
    are silent — the table still renders, with the wrong shape — so they are removed here rather
    than checked for. The entity is what a reader sees either way.
    """
    return " ".join((text or "").replace("|", "&#124;").split())


def status_table(rows, urls, label="System or instrument"):
    # "Milestone", not "As at" *(2026-08-14)*. The column has always printed the milestone — the
    # event that fixed the position, "Gazetted 2026-07-24" — and "As at" mislabelled it as a bare
    # date. Since the ledger's `as_at` is now `published`, the old header also named a field that
    # no longer exists. Safe for RENDER: `render.py`'s `classify_table()` keys on the *second*
    # header starting "status", not on this one, whatever its docstring says.
    out = [f"| {label} | Status | Milestone |", "|---|---|---|"]
    for r in sorted(rows, key=lambda r: (stem(r["status"]) == NOT_HELD, r["name"].lower())):
        # No fallback to `published` *(2026-08-14)*. This column prints **the event that fixed the
        # position** (§1), and `published` is the date a source reported it — a different fact. The
        # old `as_at` fallback held an event date so it could stand in; printing a publication date
        # here would put "the report said so on the 22nd" where "gazetted on the 15th" belongs,
        # which is the currency error the wiki's rules exist to prevent. 85% of rows carry a
        # milestone; the rest print an em-dash and say nothing rather than something untrue.
        at = (r.get("milestone") or "").strip() or "—"
        out.append(f"| {r['name']} | {cite(r['status'], r, urls)} | {at} |")
    return "\n".join(out)


def mark(value):
    """The not-held markers are bold italic so they read as a different kind of value (§3)."""
    return f"***{value}***" if stem(value) in (NOT_HELD, BASELINE_NOT_HELD) else (value or "—")


def month_bounds(month, window=1, end=None):
    """('YYYY-MM-DD', 'YYYY-MM-DD') — the window of `window` months ending with `month`.

    `end` carries the window past the month's last day to the day the issue is cut. The base is
    swept nightly, so a report that stops at the calendar close throws away its freshest evidence
    — the run that issues July's monthly on 4 August already holds the first four days of August
    and would otherwise hold them back a month."""
    y, m = (int(x) for x in month.split("-"))
    close = (datetime.date(y + (m == 12), (m % 12) + 1, 1) - datetime.timedelta(days=1)).isoformat()
    sm = m - window + 1
    sy = y + (sm - 1) // 12
    sm = (sm - 1) % 12 + 1
    return datetime.date(sy, sm, 1).isoformat(), max(end or close, close)


def month_span(start, end, short=False):
    """"July – August 2026" for a window that crosses a month boundary, "July 2026" for one that
    does not; the year is printed once where both months share it.

    This is the monthly's title, and it is a description of the window rather than a name for an
    issue — there are no issues (see below). It follows the window, so it changes of its own accord
    at the turn of a month, and the change is a real change to the document rather than a rebuild
    artefact: a report that now reaches into September is not the report that stopped in August."""
    a = datetime.date.fromisoformat(start)
    b = datetime.date.fromisoformat(end)
    m = "%b" if short else "%B"   # the place monthly's title: "Sep – Oct 2026" (Bill, 2026-10-16)
    if (a.year, a.month) == (b.year, b.month):
        return a.strftime(f"{m} %Y")
    if a.year == b.year:
        return f"{a.strftime(m)} – {b.strftime(f'{m} %Y')}"
    return f"{a.strftime(f'{m} %Y')} – {b.strftime(f'{m} %Y')}"


"""**There is no such thing as a July issue** *(Bill, 2026-08-14)*.

There is one monthly report per unit and one progress report, each a living document whose window
slides: the monthly covers this month and last, the progress report the twelve months behind it.
Nothing is cut, replaced or superseded, so nothing is read back off the previous version — there
is no previous version, only an earlier state of the same document, which is what git is for.
`period:` is therefore always recomputed from the window the document now covers.

Everything that used to guard the boundary between issues is gone with the boundary: no
`same_issue()`, no period read-back, no blanking of narrative. Narrative always carries across,
and BUILD edits it — removing what has aged out, writing in what has arrived."""


def compiled_date(path):
    """The compiled date an existing document carries, or None."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        for line in fh.read().split("\n")[:12]:
            m = re.match(r"compiled:\s*(\d{4}-\d{2}-\d{2})\s*$", line)
            if m:
                return m.group(1)
    return None


def last_closed_month(today):
    d = datetime.date.fromisoformat(today).replace(day=1) - datetime.timedelta(days=1)
    return d.isoformat()[:7]


def in_window(date, start, end):
    return bool(date) and start <= date[:10] <= end


SLUG_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def slug_date(slug):
    """The publication date at the front of a source slug.

    **`raw/` names every source by its publication date**, so the prefix and the record's own
    `published:` field are the same date *(Bill, 2026-08-14)*. Where they differ it is only
    precision — `published: 2015` against a slug padded to `2015-01-01` — and the slug carries the
    padded form the windows need. Reading the prefix therefore costs nothing and needs no index."""
    hit = SLUG_DATE.match(slug or "")
    return hit.group(1) if hit else ""


def moved_in(rows, start, end):
    """The rows in scope for the window.

    **A report is a curated selection of `raw/` records, period-selected by their published date**
    *(Bill, 2026-08-14)*. A row is in scope when its `published` — the date of the most recent
    record it cites — falls inside the window, and it ages out when the window moves past it. At
    month turnover, records published outside the new scope are simply excluded, and because the
    date sits on the row, **the ledger is what ages both the monthly and the progress report**.

    This replaced selection on `as_at`, which was the event date a *position* was asserted from:
    the right field for dating a claim and the wrong one for choosing what a period covers. 744
    rows carried none at all and so fell out of every window however recently they were reported,
    and a row citing a July source about a February event was filed under February."""
    return [r for r in rows if in_window(r.get("published"), start, end)]


def front(title, today, unit, ledger_rows, not_held, period=None, extra=None):
    """The document's front matter. `extra` carries fields only one document has.

    **No count of what the frame found goes in here** *(`progress-report-redesign.md` §4)*. The
    progress report publishes no no-evidence count, and metadata is not a loophole in that: a
    field is a number a consumer will eventually put on a page, which is the thing §4 decided
    against. `indicators` — how many questions were asked — is a property of the frame, the same
    for every country, and says nothing about what any one of them holds."""
    fm = ["---", f"title: {title}", f"compiled: {today}"]
    if period:
        fm.append(f"period: {period}")
    fm += [f"place: {unit}", f"ledger_rows: {ledger_rows}", f"not_held: {not_held}"]
    fm += [f"{k}: {v}" for k, v in (extra or {}).items()]
    fm += [
           # The content digest `compiled:` is judged against — see write(). Filled in on write,
           # because it is a hash of the finished document.
           PENDING, "---", ""]
    return fm


LEGACY_SECTION_KEY = {
    "infrastructure": "ict-infrastructure",
    "ai-tech": "technology",
}
"""The two section keys that changed name when country reports moved onto the taxonomy's Level-1
chapters *(2026-08-25)*, so that the prose written under the old heading arrives under the new one.

`dpi`, `governance`, `inclusion` and `finance` are not here because their keys did not move; they
are the four chapters `report-country-sections.csv` and the taxonomy already agreed about.

**The four genuinely new chapters — Data, Digitalisation, Capacity, Geopolitics — start empty, and
that is right rather than a gap.** Their subjects used to be filed inside *Digital public
infrastructure*, *Governance and regulation*, *Inclusion and capacity* and *AI and the technology
sector*, so what was written about them is a paragraph *about a different chapter that mentions
them*, and there is no honest way to cut such a paragraph in two. Carrying the whole of it into
both places would publish the same prose twice under two headings; carrying it into neither would
throw away writing. So it stays where it was written and the new chapters open unwritten, which is
a state BUILD already knows how to close and check L already counts."""


def migrate_keys(keep, subj):
    """Existing narrative blocks, re-keyed onto the section scheme this render uses.

    A subject-keyed block (`{section}--{subject}`, the monthly's) carries its subject in the key,
    so its new home is computable and exact: the subject decides the chapter, and the chapter is
    the only part of the key that moved. A section-level block (the status report's and the
    progress report's) carries no subject and is re-keyed by the table above or not at all.

    Migration is additive and never overwrites: a document that already holds a block under the new
    key keeps it, so re-running this on an already-migrated file does nothing. It returns the
    retired keys as well, so `dropped()` does not report a block that was carried across under a
    different name as writing this build destroyed."""
    out, retired = dict(keep), set()
    for k, v in keep.items():
        if "--" in k:
            head, _, tail = k.partition("--")
            hit = subj.get(tail.replace("-", ".", 1))
            new = f"{hit[1]}--{tail}" if hit else k
        else:
            new = LEGACY_SECTION_KEY.get(k, k)
        if new != k:
            out.setdefault(new, v)
            retired.add(k)
    return out, retired


def blocker(path, subj=None):
    """Carry every existing narrative block across by marker id; mint empty ones for the rest.

    **An unwritten block is emitted empty, never with placeholder text** *(Bill, 2026-08-14)*.
    The renderer previously minted `_(narrative not yet written)_`, which is readable prose in a
    document a reader may download — a note-to-self that had escaped into the deliverable. An
    empty marker pair says the same thing to a drafter and to `--check`, and says nothing at all
    to a reader or to the PDF. The condition should not arise in the first place: BUILD does not
    release a document with an unwritten block (REPORT-UPDATE.md -> Narrative integrity), and `--check`
    counts them so BUILD can see what is left to write."""
    keep = existing_blocks(path)
    retired = set()
    if subj is not None:
        keep, retired = migrate_keys(keep, subj)
    used = set(retired)

    def block(key):
        used.add(key)
        return (f"<!-- narrative: {key} -->\n"
                f"{keep.get(key, '')}\n<!-- /narrative -->")

    def dropped():
        """Blocks that held prose and were not asked for — authored writing this build discards.

        A section with nothing in it is no longer printed, and selection moved to `published`, so
        a rebuild can legitimately drop a section that had prose under it. Legitimate is not the
        same as invisible: this is the one operation in the layer that destroys writing, and it
        used to be reported as `N narrative block(s) carried across` — counting the blocks *found*
        rather than the blocks *kept*, so a build that discarded a paragraph said it had preserved
        it. The prose is in git either way; knowing it went is the point."""
        return sorted(k for k, v in keep.items() if v.strip() and k not in used)

    return block, keep, dropped


def gaps_table(gaps, label="System or instrument"):
    out = [f"| {label} | What would settle it | Last probed |", "|---|---|---|"]
    for g in gaps:
        out.append(f"| {g['name']} | {g.get('what_would_settle_it') or '—'} | "
                   f"{g.get('probe_at') or 'not yet probed'} |")
    return out


NOT_A_DOCUMENT = ("progress-narrative-archive.md",)
"""Markdown in a unit's folder that is working material rather than a rendered document.

`progress-narrative-archive.md` holds the per-Level-1 narrative the progress report carried until
the indicator frame replaced it (`progress-report-redesign.md` §1, review item 4). It is kept as
source material for the indicator drafting pass and is published nowhere, so the document checks
have no business testing it: check G would fail a unit over a link in prose no reader can reach,
and it would do so increasingly often, since the archive is historical by design and the
catalogue moves on."""


def documents(folder):
    """The rendered documents in a unit's folder — the files the checks are about."""
    return [fn for fn in sorted(os.listdir(folder))
            if fn.endswith(".md") and fn not in NOT_A_DOCUMENT]


FOLDED = "folded"
FOLDED_RE = re.compile(r"folded into ([A-Z_]{3}-[a-z0-9.]+-[a-z0-9-]+)")


def live(rows):
    """Drops `kind: folded` rows — a duplicate kept only so its published id still resolves
    (`report-layer.md` §1). Its position and sources live on the row its `note` names."""
    return [r for r in rows if (r.get("kind") or "").strip() != FOLDED]


def load(unit):
    folder = os.path.join(REPORTS, unit)
    ledger_path = os.path.join(folder, "ledger.csv")
    normalise_ledger(ledger_path, sections(unit)[1])
    return (folder,
            live(read_csv(ledger_path)),
            read_csv(os.path.join(folder, "gaps.csv")))


COMPILED_RE = re.compile(r"^(compiled: |\*Compiled )\d{4}-\d{2}-\d{2}", re.M)
RECORD_RE = re.compile(r"^record: [0-9a-fx]+\n", re.M)
PERIOD_CLOSE_RE = re.compile(r"^period: \d{4}-\d{2}-\d{2} to (\d{4}-\d{2}-\d{2})\s*$", re.M)
PENDING = "record: xxxxxxxxxxxx"

CLOSE = "@@CLOSE@@"
"""**The window's closing date is rendered as a sentinel and substituted on write.**

The close is not content: it is a fact about the build. It appears in `period:`, in the title, in
the H1, in the opening paragraph and — in the progress report — in every movement table's header,
and masking `period:` alone left the other five copies to move the digest every day. The document
is therefore *built* with this token wherever the close is printed, digested in that form, and the
real date substituted only when the file is actually written. Nothing is masked and nothing is
lost: two builds a week apart are byte-identical up to this one token, so they digest alike, and
a genuine change still moves the digest whatever date it carries.

`start` is a real date throughout. A window that has slid onto a new month is a different document
and should say so — which is also what pulls the printed close back into line at each turnover."""


def _canonical(text):
    """The document's content, with the two fields that describe it rather than belong to it taken
    out — the compiled date masked, the digest line removed.

    The window's close needs no masking here: it is already a sentinel in any text this sees from a
    render (see `CLOSE`). Only the *stored* copy on disk carries a real close, and `write()` puts
    that same date back into the render before comparing the two.

    The digest line is **removed** rather than masked, because a hash cannot cover the line that
    carries it, and because a document written before the field existed must canonicalise the same
    way as one written after it — otherwise the first build after the field arrives would compare
    two things that differ only in whether the field was there."""
    return RECORD_RE.sub("", COMPILED_RE.sub(r"\g<1>DATE", text))


def period_close(text):
    """The closing date a document on disk prints, or None.

    **This is not the period read-back that went with the issue model.** Nothing is rendered to it
    and nothing is decided by it: a document whose content has not changed keeps the window it
    prints by not being rewritten at all, and this reads it back only so the run can report which
    window that was."""
    m = PERIOD_CLOSE_RE.search(text)
    return m.group(1) if m else None


def digest(text):
    return hashlib.sha1(_canonical(text).encode("utf-8")).hexdigest()[:12]


def stored_digest(path):
    """The digest an existing document carries, or None if it predates the field."""
    if not os.path.exists(path):
        return None
    for line in open(path, encoding="utf-8").read().split("\n")[:12]:
        m = re.match(r"record:\s*([0-9a-f]{12})\s*$", line)
        if m:
            return m.group(1)
    return None


def note_drop(dropped, unit):
    """The write note's narrative half, plus a loud line when prose is being discarded."""
    gone = dropped()
    if gone:
        print(f"  !! {unit}: {len(gone)} narrative block(s) with prose DROPPED — their section no "
              f"longer renders: {', '.join(gone[:6])}{' ...' if len(gone) > 6 else ''}")
    return f"{len(gone)} block(s) of prose dropped" if gone else "narrative carried across"


# Set by `would_change()` to a dict: `write()` then records whether the render matches the stored
# digest and returns without touching the file.
_DRY = None


def would_change(unit, fn, today):
    """Would a render now change `fn`? Asked by check J before it fails a document.

    `write()` leaves `compiled:` alone when a render reproduces the stored digest, and it is right
    to: the date means *when this document last changed*. But a row can take a later `published`
    without changing what a document prints — Liberia's Cybercrime Act row moved from its signing
    to its first enforcement notice, and the monthly already carried it under the same subject —
    so the date test alone failed a document no render could alter, and its stated repair
    ("re-render") could never clear it (2026-09-21). Rendering dry settles it: if the output
    matches the stored digest, the document already shows every row it can show."""
    global _DRY
    import contextlib
    import io
    _DRY = {}
    try:
        month = last_closed_month(today)
        with contextlib.redirect_stdout(io.StringIO()):
            if fn.endswith("-monthly.md"):
                render_monthly(unit, today, month)
            else:
                return True
        path = os.path.normcase(os.path.abspath(os.path.join(load(unit)[0], fn)))
        return not _DRY.get(path, False)
    finally:
        _DRY = None


def write(path, out, unit, note, today=None, close=None):
    """Write the document — but **only stamp a new compiled date if the record changed**
    *(Bill, 2026-08-14)*.

    `compiled:` has to mean *the date this document last changed*, not *the date the renderer last
    ran*. Those were the same thing while every render rewrote every file, which put 165 files into
    every diff and left the date unable to answer the only question it is asked.

    **The comparison is against a stored digest, not against the file.** Comparing the render to
    the file on disk looks right and is wrong, because the renderer *carries the narrative across
    from that same file*: a drafter who writes prose into a block and re-renders produces output
    identical to what is already there, so a file-to-render diff sees nothing and the date stands
    still while the document changes. That is the failure `render.py` records against 2026-08-13,
    when 116 dated PDFs were overwritten in place because bodies moved and `compiled:` did not.
    A digest of the last-written content cannot miss it: the prose is in the content, so adding
    prose changes the digest whoever wrote it and however it got there.

    A re-render that genuinely changes nothing leaves the file untouched — the old date stands, the
    mtime does not move, and **the document keeps the window it already prints** *(Bill,
    2026-08-14)*. A stated window that has fallen behind the build is acceptable, because the close
    is a property of the last change and `compiled:` says when that was. It can only ever
    understate: the close never claims evidence the document does not hold, and the next thing that
    actually moves brings both dates forward together.

    **A document with no stored digest is stamped today** *(Bill, 2026-08-14)*. There was briefly a
    migration path here that kept the existing date where the render matched the file, so that
    adding the field would neither back- nor forward-date anything. It could not work, and it
    failed in the one direction that matters: with no digest to compare against it fell back to
    comparing the render with the file, which is the exact mistake the paragraph above exists to
    reject — the renderer carries the prose across *from that file*, so a hand-written block
    reproduces itself and the comparison sees nothing. It was demonstrated on `SLE-progress.md`,
    whose prose was edited and which kept a compiled date four days older than its content, and
    it would have swallowed BUILD's whole drafting backlog, since writing prose into a block is
    precisely the change it cannot see. Stamping today is exact from the next build onward and
    wrong only in the safe direction, on the one build where the field arrives."""
    new = "\n".join(out)
    fresh = digest(new)
    stamp = close
    if _DRY is not None:  # check J asking whether a render would change this file; write nothing
        _DRY[os.path.normcase(os.path.abspath(path))] = stored_digest(path) == fresh
        return 0
    if today:
        held = stored_digest(path)
        if held == fresh:
            print(f"{unit}: {os.path.relpath(path, ROOT)} unchanged — "
                  f"compiled date left at {compiled_date(path) or 'unknown'}"
                  + (f", window still to {period_close(open(path, encoding='utf-8').read())}"
                     if close else ""))
            return 0
    new = new.replace(PENDING, f"record: {fresh}")
    if close:
        new = new.replace(CLOSE, stamp or close)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    print(f"{unit}: wrote {os.path.relpath(path, ROOT)} — {note}")
    return 0


def render(unit, today):
    """Status — state only, no chronology. The current rows, section by section."""
    # Belt and braces on the one operation here that cannot be undone in place. `issues()` already
    # keeps `--doc all` and `--doc status` off an initialised unit, so this should be unreachable
    # from the CLI — but it guards the function rather than the caller, because the cost of a
    # caller added later that does not know the rule is a baseline overwritten by a build that
    # reports success. Skipping, not failing: a unit whose status is maintained elsewhere has not
    # gone wrong, and a non-zero here would stop the monthly and progress renders behind it.
    if initialised(unit):
        print(f"{unit}: status is the STATUS-INIT baseline — not re-rendered from the ledger")
        return 0
    folder, ledger, gaps = load(unit)
    if not ledger:
        print(f"{unit}: ledger is empty — nothing to render")
        return 1
    ordered, subj = sections(unit)
    # A measure moves but has no current state to inventory (§1), so the status report omits it.
    ledger = [r for r in ledger if (r.get("kind") or "instrument") != "measure"]
    path = os.path.join(folder, f"{unit}-status.md")
    block, keep, dropped = blocker(path, subj)
    not_held = sum(1 for r in ledger if stem(r["status"]) == NOT_HELD)
    name = place_name(unit)
    # **The status report is titled `{name}: status report`** *(Bill, 2026-09-09)*. The long
    # form named the whole subject of the site in every page title, tab and share card, and
    # the body heading below has said the short form since it was written; the two now agree.
    out = front(f"{name}: status report",
                today, unit, len(ledger), not_held) + [
        f"# {name}: status report",
        "",
        f"*Compiled {today} by Claude from the documents in the Corpus repository, from "
        f"`outputs/reports/{unit}/ledger.csv` "
        f"({len(ledger)} systems and instruments, {not_held} of them ***Not held***). Each section opens with "
        f"its ledger; specific events are covered in the monthly updates. Figures are dated because most are "
        f"time-varying.*",
        "",
        VOCAB,
        "",
        "## Summary of position",
        "",
        block("summary"),
    ]
    urls = citable()
    for _, section, key in ordered:
        rows = [r for r in ledger if section_of(r, subj) == section]
        out += ["", f"## {section}", ""]
        if rows:
            for subject, srows in by_subject(rows):
                out += [f"### {taxonomy_lib.label(subject)}", "", status_table(srows, urls), ""]
        else:
            out += [f"_The base holds no {section.lower()} rows for {name}. A thin evidence base is a "
                    f"finding, not a gap in this document._", ""]
        out.append(block(key))
    if gaps:
        out += ["", "## Gaps to fill", ""] + gaps_table(gaps) + ["", block("gaps")]
    out.append("")
    return write(path, out, unit, f"{len(ledger)} rows, {not_held} not held, "
                 f"{note_drop(dropped, unit)}", today)


# ── the monthly's items ────────────────────────────────────────────
#
# **The monthly is the bulletin's format over one place and a month and a half** *(Bill,
# 2026-10-16)*. It carried a narrative block per subject until then; it now carries the bulletin's
# item cards — headline, publisher, date, summary — with no prose of its own. Two things are the
# monthly's rather than the bulletin's:
#
# - **What is in it is the ledger's choice, not the catalogue's.** The items are the in-window
#   sources of the rows that moved in the window, so the monthly still reports *what moved* — the
#   catalogue tags Kenya on 348 records in September and October, the ledger moved on 193.
# - **The ledger row is the story.** Sources cited by one row are reports of one development, so
#   they sit together under the row's name, oldest first, and stories run in order of their first
#   report. That grouping costs no model work: BUILD already made it when it attached each source
#   to its row.
#
# A summary comes from the bulletin's store where the bulletin wrote one, and otherwise from the
# record's own `catalogue_hero` line, which every record in `raw/` carries. An item cited by two
# rows is written out once, under the first, and signposted from the second — the bulletin's rule.

_BULLETIN = None


def bulletin():
    """`bulletin.py`, imported on first use: it is the one implementation of an item card."""
    global _BULLETIN
    if _BULLETIN is None:
        import bulletin as mod
        _BULLETIN = mod
    return _BULLETIN


def catalogue_items():
    """{slug: record} from the published catalogue, with `hero` beside the catalogue columns."""
    path = os.path.join(str(bulletin().CORPUS), "outputs", "catalogue", "raw-catalogue.json")
    with open(path, encoding="utf-8") as fh:
        items = json.load(fh)["items"]
    out = {}
    for i in items:
        out[i["slug"]] = {
            "slug": i["slug"], "title": i.get("title") or i["slug"],
            "publisher": i.get("publisher") or "", "published": str(i.get("published") or ""),
            "places": "; ".join(i.get("places") or []), "topics": "; ".join(i.get("topics") or []),
            "url": i.get("url") or "", "hero": (i.get("catalogue_hero") or "").strip()}
    return out


# The place's other reports, above the title, are `render.py`'s (`report_family`): the status
# report is authored by hand and every report passes through there.


def jump_bar(labels, cls, aria):
    """A row of in-page links in the house jump-nav (`.article-toc`, main.css)."""
    slug = lambda label: bulletin().slugify(label, "-")
    sep = '<span class="article-toc__sep" aria-hidden="true">&middot;</span>'
    links = f"\n{sep}\n".join(f'<a href="#{slug(lbl)}">{lbl}</a>' for lbl in labels)
    return [f'<nav class="article-toc {cls}" aria-label="{aria}">', links, "</nav>", ""]


# **The contents run in three tiers, each where it is used** *(Bill, 2026-10-16)*: the place's
# other reports, ruled off; the sections on one line beneath; and each section's subjects on a
# line under its own heading, not stacked at the top of the page.
def topic_toc(tree):
    return jump_bar([section for section, _ in tree], "monthly-toc", "Sections in this report")


def row_sources(r, start, end):
    """The row's sources published inside the window, deduplicated, in the row's own order."""
    seen = []
    for s in (r.get("sources") or "").split("|"):
        s = s.strip()
        if s and s not in seen and in_window(slug_date(s), start, end):
            seen.append(s)
    return seen


def monthly_sources(today):
    """{slug: [units]} — every source a place monthly cuts on `today` would print.

    The bulletin's `--scan --monthly` reads this to ask for the summaries the monthlies lack, so
    the selection has one implementation. Read straight off each ledger, without `load()`'s
    normalising write: a work order should not touch the files it reports on."""
    start, end = month_bounds(last_closed_month(today), 1, today)
    out = collections.defaultdict(list)
    for unit in sorted(os.listdir(REPORTS)):
        path = os.path.join(REPORTS, unit, "ledger.csv")
        if not os.path.exists(path):
            continue
        for r in moved_in(live(read_csv(path)), start, end):
            for s in row_sources(r, start, end):
                if unit not in out[s]:
                    out[s].append(unit)
    return dict(out)


def monthly_body(unit, changed, ordered, subj, start, end):
    """(lines, items written out) — the contents bars, then sections of story-grouped cards."""
    bul = bulletin()
    cat, store, names = catalogue_items(), bul.load_store(), bul.place_names()

    def story(r):
        items = [cat[s] for s in row_sources(r, start, end) if s in cat]
        return sorted(items, key=lambda i: (slug_date(i["slug"]), i["title"].lower()))

    tree, plan = [], []
    for _, section, _key in ordered:
        subjects = []
        for subject, rows in by_subject([r for r in changed if section_of(r, subj) == section]):
            stories = [(r, story(r)) for r in rows]
            stories = sorted(((r, i) for r, i in stories if i),
                             key=lambda ri: (slug_date(ri[1][0]["slug"]), ri[0]["name"].lower()))
            if stories:
                subjects.append((taxonomy_lib.label(subject), stories))
        if subjects:
            tree.append((section, [lbl for lbl, _ in subjects]))
            plan.append((section, subjects))

    def card(item, home):
        row = dict(item, places="; ".join(c for c in bul.facets(item["places"]) if c != unit))
        cls = "bulletin-item" if home is None else "bulletin-item bulletin-item--xref"
        if len(item["published"]) == 10:
            head = bul.head_line(row, names)
        else:   # a month- or year-precision record prints the precision it has, not a padded day
            head = (f"**[{bul.md_escape(row['title'])}]({link_target(row['url'])})** — {row['publisher']}, "
                    f"{row['published']} {bul.place_boxes(row, names)}").rstrip()
        out = [f'<div class="{cls}" markdown="1">', "", head, ""]
        if home is not None:
            out += [f"Summarised under {bul.link_to(home)}.", ""]
        else:
            text = (store.get(item["slug"]) or {}).get("summary") or item["hero"]
            if text and text[-1] not in ".!?":
                text += "."     # a hero line is written as a caption; on the page it is a sentence
            if text:
                out += [text, ""]
        return out + ["</div>", ""]

    lines = topic_toc(tree)
    placed = {}
    for section, subjects in plan:
        lines += [f"## {section}", ""]
        lines += jump_bar([label for label, _ in subjects], "monthly-subnav",
                          f"Topics under {section}")
        for label, stories in subjects:
            lines += [f"### {label}", ""]
            for r, items in stories:
                lines += ['<div class="monthly-story" markdown="1">', "",
                          f'<p class="monthly-story__name">{bul.md_escape(r["name"])}</p>', ""]
                for item in items:
                    lines += card(item, placed.get(item["slug"]))
                    placed.setdefault(item["slug"], label)
                lines += ["</div>", ""]
    return lines, len(placed)


def render_monthly(unit, today, month, end=None):
    """Monthly — what moved in the window, dated. No maturity verdicts; those are the status's.

    **A month in which nothing moved still issues a report, and the report says so** *(Bill,
    2026-08-14)*. The run used to record `nil, unchanged` and stop, which was right while a monthly
    was a dated issue nobody had to cut. It is wrong for a living document: stopping leaves the
    previous month's update on disk under its old heading, so a quiet place silently publishes a
    stale page instead of the finding that it was quiet. An absence of movement is a finding, and
    the renderer states it in its own voice — no narrative block, because there is no empty box to
    hand a drafter (REPORT-UPDATE.md -> Narrative integrity)."""
    folder, ledger, _ = load(unit)
    if not ledger:
        print(f"{unit}: ledger is empty — nothing to render")
        return 1
    path = os.path.join(folder, f"{unit}-monthly.md")
    start, end = month_bounds(month, 1, end or today)
    changed = moved_in(ledger, start, end)
    ordered, subj = sections(unit)
    not_held = sum(1 for r in ledger if stem(r["status"]) == NOT_HELD)
    name = place_name(unit)
    # **The title names both months the window covers** *(Bill, 2026-08-25)*. A monthly opens on
    # the first of last month and runs to the day it is cut, so "July 2026" on a document issued on
    # 25 August named the smaller half of its own window and read as an out-of-date page. Where the
    # window has not yet crossed a month boundary — a report cut inside the month it opens in —
    # `span()` prints the single month, because "July – July 2026" is a range of one.
    # **The page title drops the place** *(Bill, 2026-10-16)*: the heading above it names it. The
    # frontmatter title keeps it, because it is the browser tab, the PDF and the search result.
    pretty = month_span(start, end, short=True)
    if not changed:
        out = front(f"{name} — News, {pretty}", today, unit, 0, not_held,
                    period=f"{start} to {CLOSE}") + [
            f"# News, {pretty}",
            "",
            f"*Nothing moved. No system or instrument on {name}'s ledger took a new position from "
            f"a source published between {start} and {CLOSE}. An absence of movement is a finding "
            f"and is reported as one: the current position of each system and instrument is in "
            f"the status report, and where each indicator stands in the maturity assessment.*",
            "",
        ]
        return write(path, out, unit, f"nil — no row moved in {start} to {end}", today, end)
    # No table and no prose: the bulletin's cards, grouped by the ledger row they moved
    # (`monthly_body()` above, *Bill, 2026-10-16*). A section with nothing in it is not printed
    # at all *(Bill, 2026-08-14)*: the monthly reports what moved, and a heading over nothing is
    # a finding about the window rather than the place.
    body, items = monthly_body(unit, changed, ordered, subj, start, end)
    out = front(f"{name} — News, {pretty}", today, unit, len(changed), not_held,
                period=f"{start} to {CLOSE}") + [
        f"# News, {pretty}",
        "",
        # **The window is described, not dated** *(Bill, 2026-08-25)*: the dates are already in
        # the title and `period:`, and this is the sentence the country page's blurb agrees with.
        "*Developments reported in sources published between the beginning of last month and "
        "today, grouped by story, oldest first.*",
        "",
    ] + body
    return write(path, out, unit, f"{len(changed)} row(s), {items} item(s) in {start} to {end}",
                 today, end)


def check(unit):
    """Check G — every URL in the rendered documents resolves — and checks I, J, L and M.

    I, L and M each run twice for a country: once over the ledger, once over the indicator layer
    (`check_indicators`, `check_indicator_prose`, `check_indicator_sources`). The rules are the
    same rules — a closed vocabulary, nothing published unwritten, every claim sourced — asked of
    the second file the progress report rested on; those halves retired with it (R164).

    **The status baseline is tested against a wider set, and only the baseline** *(Bill,
    2026-08-15)*. A document compiled from the wiki may cite only what the catalogue holds, which
    is the whole of what BUILD read. `STATUS-INIT` also read the AfDB dataset and the finance
    table, deliberately and by design — a baseline has to be able to say that a 1990 law is in
    force, from a source the wiki will never hold — so testing its links against the catalogue
    alone would fail a correct report on about 250 links per country and make the check useless
    where it is most needed.

    Widening the set does not weaken the test, because set membership is the property that matters:
    a URL synthesised from a remembered pattern is not in *any* of the three, and is indistinguish-
    able from a real one by inspection, which is the only reason this check exists. What would
    weaken it is applying the wider set to the monthly and the progress report, so the widening is
    per file and keyed on the document actually being a baseline."""
    held = set(slug_urls().values())
    # A record that documented having no URL links to its own row in Corpus's catalogue
    # (`slug_offline()`). Those targets are held by construction — the catalogue this check
    # resolves against is the thing being linked to — and they are added rather than exempted
    # so the property stays "every URL in the document is one the catalogue accounts for".
    held |= set(slug_offline().values())
    held |= {link_target(u) for u in held}
    bad = 0
    folder = os.path.join(REPORTS, unit)
    wider = None
    for fn in documents(folder):
        path = os.path.join(folder, fn)
        text = open(path, encoding="utf-8").read()
        urls = set(re.findall(r"\]\((https?://[^)\s]+)\)", text))
        this = held
        if fn.endswith("-status.md") and status_lib.is_baseline(path):
            if wider is None:                       # loaded lazily: 17 MB, and only a baseline needs it
                wider = held | status_lib.extra_urls()
            this = wider
        miss = [u for u in urls if u not in this]
        note = " (baseline set)" if this is wider else ""
        print(f"  {fn}: {len(urls)} links, {len(miss)} NOT HELD{note}")
        for u in miss:
            print("     NOT HELD:", u)
        bad += len(miss)
    print(f"check G: {'PASS' if not bad else 'FAIL — ' + str(bad) + ' link(s) not in index/'}")
    return ((1 if bad else 0) | check_vocab(unit) | check_asof(unit)
            | check_narrative(unit) | check_sourced(unit)
            # The indicator halves of I, L and M went with the progress report (R164, 2026-11-29):
            # the per-unit indicators.csv is frozen and nothing publishes its prose.
            # N to S, the maturity assessment's (`lint-maturity.py`), over the unit's snapshot
            # editions and the stage columns of the same indicators.csv. They skip a unit with no
            # snapshot, as the three above skip one with no mapping.
            | _maturity_lint().check_unit(unit))


def _maturity_lint():
    spec = importlib.util.spec_from_file_location(
        "lint_maturity", os.path.join(os.path.dirname(os.path.abspath(__file__)), "lint-maturity.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_narrative(unit):
    """Check L — no document carries an unwritten narrative block *(Bill, 2026-08-14)*.

    `_(narrative not yet written)_` is not acceptable, and nor is the empty block that replaced
    it: both mean a section was published with nothing said about it. REPORT-UPDATE.md -> Narrative
    integrity gives the two ways out — remove the section, or write the sentence explaining why
    there is no narrative.

    **This counts; it does not police.** The renderer never deletes a block body, because removing
    an author's content is not a script's decision, so the count is simply how BUILD sees the size
    of the job in front of it. It exits non-zero because an unwritten block is not a judgement call
    the way a register hit is — there is no reading of it under which the document is finished —
    and a number BUILD can act on is more use than a number it has to go looking for."""
    bad = []
    folder = os.path.join(REPORTS, unit)
    for fn in documents(folder):
        text = open(os.path.join(folder, fn), encoding="utf-8").read()
        for m in MARKER.finditer(text):
            key, body = m.group(1), m.group(2).strip()
            if not body:
                bad.append(f"{fn}: narrative block {key!r} is empty")
            elif "narrative not yet written" in body:
                bad.append(f"{fn}: narrative block {key!r} still carries the placeholder")
    for line in bad:
        print("     ", line)
    print(f"check L: {'PASS' if not bad else 'FAIL — ' + str(len(bad)) + ' unwritten block(s)'}")
    return 1 if bad else 0


def check_vocab(unit):
    """Check I — the two vocabularies are closed, and every Not held row is in gaps.csv."""
    _, ledger, gaps = load(unit)
    bad = []
    # A row whose subject this unit's map does not carry renders nowhere at all — the section loop
    # filters on equality, so it silently drops out of the document rather than failing.
    #
    # **The test is on `subject`, not on `section`** *(2026-08-25)*. It used to check the stored
    # section against the map, which could only catch a typo; the section is now derived from the
    # subject, so the subject is the field a mistake can be made in and the only one worth
    # checking. For a country that means the taxonomy — a subject outside `taxonomy.csv` has no
    # Level-1 parent — and for a region, the region's own section map.
    _, subj = sections(unit)
    for r in ledger:
        if (r.get("subject") or "").strip() not in subj:
            bad.append(f"{r['row_id']}: subject {r.get('subject')!r} is not in this unit's "
                       f"vocabulary — the row would render in no section")
        if (r.get("kind") or "instrument") == "measure":
            continue
        if stem(r["status"]) not in STATUSES:
            bad.append(f"{r['row_id']}: status {r['status']!r} is outside the vocabulary")
        move = (r.get("movement") or "").strip()
        if move and stem(move) not in MOVEMENTS:
            bad.append(f"{r['row_id']}: movement {move!r} is outside the vocabulary")
        if stem(r["status"]) != NOT_HELD and not (r.get("milestone") or "").strip():
            bad.append(f"{r['row_id']}: no milestone — the status table would print a bare date")
    gap_ids = {g["row_id"] for g in gaps}
    for r in ledger:
        if stem(r["status"]) == NOT_HELD and r["row_id"] not in gap_ids:
            bad.append(f"{r['row_id']}: Not held, but no gaps.csv line")
    # A folded row must name the live row that carries its position, or its id resolves nowhere.
    live_ids = {r["row_id"] for r in ledger}
    for r in read_csv(os.path.join(REPORTS, unit, "ledger.csv")):
        if (r.get("kind") or "").strip() != FOLDED:
            continue
        m = FOLDED_RE.search(r.get("note") or "")
        if not m or m.group(1) not in live_ids:
            bad.append(f"{r['row_id']}: folded, but its note names no live row ('folded into {{row_id}}')")
    for line in bad:
        print("     ", line)
    print(f"check I: {'PASS' if not bad else 'FAIL — ' + str(len(bad)) + ' problem(s)'}")
    return 1 if bad else 0


def check_asof(unit):
    """Check J — as-of honesty: a document must show what the ledger holds, and say what it rests on.

    **The failing half is staleness, and it is the one that changes what a reader sees.** A document
    compiled before the newest `published` on its ledger is rendering a position the base has
    already moved past — BUILD moved a row and did not rebuild. It is the same question OSINT's
    check C asks of a hub ("has the page been compiled since the records moved?"), asked of a
    report, and it is answered against the data rather than a file mtime, which does not survive a
    clone. The fix is a re-render, which is why this fails rather than reports.

    **The other direction is reported, not failed** *(2026-08-14)*. §6 was written as "no document
    dated ahead of its newest source", against the old behaviour where every build stamped
    `compiled:` with the render date, so a document could claim today while holding nothing since
    July, and the gap grew by a day every day. The window-close rule fixed that at the cause: the
    close and the date now move only when the document does. What remains is a genuine lag — a
    document can change for a structural reason without new evidence — and it is disclosed rather
    than judged, because a window running to a quiet tail is a true statement about a real period,
    and any threshold on it would be invented."""
    folder, ledger, _ = load(unit)
    pubs = [(r.get("published") or "").strip() for r in ledger]
    newest = max([p for p in pubs if p] or [""])
    # **A monthly is dated against the rows a monthly carries** *(2026-09-16)*. A `kind: measure`
    # row belongs to the progress report only (`report-layer.md` §1), so moving one leaves the
    # monthly's content untouched and its `compiled:` where it was — correct, and yet a ledger-wide
    # `newest` then failed the monthly for not showing a row it is not allowed to show, with a
    # re-render as the stated repair that could not clear it. The progress report keeps the
    # ledger-wide date, because measures are its business.
    pubs_doc = [(r.get("published") or "").strip() for r in ledger
                if (r.get("kind") or "instrument").strip() != "measure"]
    newest_monthly = max([p for p in pubs_doc if p] or [""])
    if not newest:
        print("check J: PASS (no dated source on this ledger)")
        return 0
    bad = []
    init = initialised(unit)
    for fn in documents(folder):
        # The STATUS-INIT baseline is not derived from this ledger, so the ledger cannot date it
        # *(2026-08-15)*. The test reads "the document does not yet show it, re-render" — and both
        # halves are wrong here: the baseline draws on sources the wiki does not hold, and there is
        # no render to run. Its own currency is a different question, asked of the sources BUILD
        # reads against it, and answered by BUILD revising the section.
        if init and fn.endswith("-status.md"):
            continue
        # The finance report is not a rendering of this ledger either *(2026-10-17)*: it is
        # `finance-report.py`'s, built from the budget and deal tables at RENDER, so a ledger
        # move cannot date it and no run of this renderer can clear the failure it raised.
        if fn.endswith("-finance.md"):
            continue
        text = open(os.path.join(folder, fn), encoding="utf-8").read()
        m = re.search(r"^compiled:\s*(\d{4}-\d{2}-\d{2})", text, re.M)
        against = newest_monthly if fn.endswith("-monthly.md") else newest
        if m and against and m.group(1) < against and not would_change(
                unit, fn, datetime.date.today().isoformat()):
            print(f"      {fn}: compiled {m.group(1)}, before a source published {against} that "
                  f"it already shows — a render changes nothing, so the date stands")
        elif m and against and m.group(1) < against:
            bad.append(f"{fn}: compiled {m.group(1)}, but the ledger cites a source published "
                       f"{against} — the document does not yet show it, re-render")
    for line in bad:
        print("     ", line)
    print(f"check J: {'PASS' if not bad else 'FAIL — ' + str(len(bad)) + ' problem(s)'}")
    return 1 if bad else 0


def check_sourced(unit):
    """Check M — **every piece of evidence has a source** *(Bill, 2026-08-14)*.

    This is not a lint on the ledger, it is the rule the layer rests on, enforced. A row states a
    position; a position with nothing behind it is not evidence, and the base publishes nothing it
    cannot show the reader where it got.

    ***Not held*** is the single exemption, and it is not really one: the marker's whole meaning is
    that the base holds no position, so there is nothing to cite and the row carries no link for
    exactly that reason. Everything else is in scope, **measures included** — a figure is evidence
    like any other claim, and a `kind: measure` row is skipped by check I only because it has no
    status to check against a vocabulary, not because it may float free of a source.

    What made this reachable is that the gap was invisible to the other two. Check I asks whether a
    status is *inside* the closed vocabulary, and an unsourced `Implemented` is. Check G asks
    whether the links a document *carries* are held in `index/`, and a row with no source produces
    no link, so it passes by contributing nothing to the test. The result renders as a bare status
    with no hyperlink — indistinguishable from ***Not held***, while asserting its opposite, which
    is the one confusion the marker exists to prevent.

    **A source has to resolve, not merely be typed** *(Bill, 2026-08-14)*. Testing the field for
    emptiness was the same mistake one level down: on 2026-08-14 this passed a row citing
    `…mwango-brain-brain-base-nacional-dados`, a slug with a doubled word that the base does not
    hold, and the row rendered exactly as an unsourced one would — no link for check G to test, a
    populated `sources` field for this check to be satisfied by. So each slug must be a source the
    base actually holds, and at least one must carry a URL a reader can follow. The two failures
    are reported apart because they belong to different people: a slug the base does not hold is a
    mistake in the ledger, while a slug held without a `url:` **and without a `url_note:`** is an
    uncitable record and OSINT's to fix (§8).

    **The qualifier is the whole of `corpus-notes` 22, and it narrows this check.** A record
    whose `url:` is blank *and* whose `url_note:` states a dated, exhausted search is admissible
    under `wiki/schemas.md` §4 — the absence is the finding, not the omission — and it resolves
    here through `slug_offline()` to its own catalogue entry. Nine such records were reported as
    OSINT's defect on 2026-09-04 and none of them was one; the reading path was. What still fails
    is a blank `url:` with nothing said about it, which is the case the rule was written for."""
    _, ledger, _ = load(unit)
    urls, held = citable(), raw_slugs()
    offline = slug_offline()
    bad = []
    for r in ledger:
        if stem(r["status"]) == NOT_HELD:
            continue
        what = stem(r["status"]) or r.get("kind") or "row"
        cited = [s.strip().strip("[]") for s in (r.get("sources") or "").split("|") if s.strip()]
        if not cited:
            bad.append(f"{r['row_id']}: {what} with no source — {r['name']}")
            continue
        for s in cited:
            if s not in held:
                bad.append(f"{r['row_id']}: cites {s!r}, which the base does not hold — "
                           f"a mistyped or retired slug, not a source")
        if not any(s in urls for s in cited):
            bad.append(f"{r['row_id']}: states {what!r} with no cited source carrying a URL, so "
                       f"it publishes a claim a reader cannot follow — {r['name']}")
    for line in bad:
        print("     ", line)
    print(f"check M: {'PASS' if not bad else 'FAIL — ' + str(len(bad)) + ' problem(s)'}")
    # Stated, not counted into the verdict: these rows pass, and a reader of the run should
    # still see how many of its citations rest on a documented absence rather than a publisher.
    rests = sum(1 for r in ledger
                if any(s.strip().strip("[]") in offline
                       for s in (r.get("sources") or "").split("|")))
    if rests:
        print(f"      {rests} row(s) cite a record held with a documented absence of a URL "
              f"(`wiki/schemas.md` §4) — resolved to the catalogue entry, not a failure")
    return 1 if bad else 0


def absences(unit, add=()):
    """Rewrite the closing absence blocks of an initialised unit's status baseline (R151).

    **The one write this renderer makes to an authored baseline**, and it is confined to the text
    between `<!-- absences -->` markers, which no hand edits: `status_lib.refresh_absences()` emits
    it from the maturity assessment, so the status report and the assessment state one position.
    `add` puts the markers on sub-sections that do not carry them yet."""
    path = os.path.join(REPORTS, unit, f"{unit}-status.md")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    new = status_lib.refresh_absences(text, unit, add)
    if new != text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    marked = len(status_lib.ABSENCE_BLOCK.findall(new))
    print(f"{unit}: absence lines {'rewritten' if new != text else 'unchanged'} "
          f"in {marked} marked sub-section(s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", required=True)
    ap.add_argument("--links", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--doc", choices=("status", "monthly", "all"), default="status")
    ap.add_argument("--month", help="YYYY-MM (default: the last closed month)")
    ap.add_argument("--end", metavar="YYYY-MM-DD",
                    help="select against this date instead of today. A document whose content "
                         "does not change keeps the window it already prints, whatever is passed "
                         "here")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--today")
    ap.add_argument("--absences", metavar="SLUGS",
                    help="add the emitted absence block to these status sub-sections (comma-"
                         "separated slugs, or `all`) of an initialised unit; R134 and the R137 "
                         "rotation pass it as they bring a section to the sheet")
    args = ap.parse_args()
    unit = args.unit.upper()
    # Slugs, URLs and the em dash below are not cp1252 — a Windows console kills the run on
    # the first Arabic URL otherwise, which is a reporting failure, not a rendering one.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

    if args.links:
        urls = citable()
        rows = read_csv(os.path.join(REPORTS, unit, "ledger.csv"))
        for s in ledger_slugs(rows):
            print(f"{s}\t{urls.get(s, 'UNRESOLVED — do not cite')}")
        return 0
    rc = 0
    if args.render:
        today = args.today or datetime.date.today().isoformat()
        month = args.month or last_closed_month(today)
        docs, why = issues(unit)
        # `--doc all` means all of this unit's documents. A region issues a monthly update only,
        # never a status; an initialised country no longer issues a rendered
        # status report either. Naming a document a unit does not issue is refused rather than
        # rendered — the caller that asked for it (REPORT-MONTHLY over every initialised unit) is
        # right to ask.
        want = docs if args.doc == "all" else (args.doc,)
        for skipped in [d for d in want if d not in docs]:
            print(f"{unit}: no {skipped} report — {why}")
        if "status" in want and "status" in docs:
            rc |= render(unit, today)
        if args.doc in ("status", "all") and initialised(unit):
            absences(unit)
        if "monthly" in want and "monthly" in docs:
            rc |= render_monthly(unit, today, month, args.end)
    if args.absences:
        absences(unit, tuple(s.strip() for s in args.absences.split(",") if s.strip()))
    if args.check:
        rc |= check(unit)
    if not (args.render or args.check or args.absences):
        ap.print_help()
    return rc


if __name__ == "__main__":
    sys.exit(main())
