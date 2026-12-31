#!/usr/bin/env python3
"""build-catalogue.py — the public catalogue of everything held in `raw/`.

The website needs one thing the index cannot give it directly: a **committed,
self-contained, filterable list of the holdings**. `index/` is local scaffolding —
untracked, rebuilt, 14 MB of parser detail nobody outside a script should read.
This is the published view of it: one JSON file the site builds from, one CSV
anyone can download, and the facet counts a filter UI needs so it does not have to
scan the rows to build its own menus. A third file, `catalogue-internal.csv`, is the
download with the record key put back for the scripts that need it — see `CSV_COLS`
below, which is where the line between the two is drawn and argued.

It goes to `outputs/` because that is the folder the website serves, alongside
the finance exports, and it is **tracked** for the same reason they are — a
published artefact is part of the record, unlike the index it derives from.

**Metadata only, deliberately.** Title, publisher, date, facets, URL, and whether
a document is held — enough to filter, search and cite. It carries no body text:
the bodies are other people's words held for the wiki's own use, and a catalogue
is not a place to republish them. The `url` sends a reader to the publisher.

**`url_note` travels with a blank `url`, because the two together are a different
fact from an empty field.** `wiki/schemas.md` §4 admits a record with no URL where
`url_note:` states a dated, exhausted search — what was tried, when, and why the
absence is final — and the record itself, usually with an `artefact:` beside it,
*is* the source. Corpus read only the empty field and reported nine such records as
uncitable (`corpus-notes` 22); carrying the note is what lets the citation path
tell a documented absence from a missing value, which is why `status_lib` sends such
a citation to the catalogue entry rather than dropping the link. It is carried in
`catalogue-internal.csv` and not in the download: the note is written for our own
checks, and a reader meeting it in a column of facts about the document would read
it as one.

**`lens:` is read from nowhere, and that is now true of the key and not only of the
download.** It came out of `CSV_COLS` on 2026-09-09 as a classification the site no
longer shows, and OSINT retired it from the schema the day before (`wiki/schemas.md`
§4, Bill, 2026-09-08): nothing writes it, and the 15,363 `raw/` records still carrying
it are waiting on a strip pass. What stayed behind was a read — the key was still
lifted into `raw-catalogue.json`, still counted into a `lens` facet, still packed as a
row field the page never drew. A count of a key nothing writes is a menu that empties
itself the day the key goes, without a single error to say so, so the read goes first
and the strip follows it *(strategic review 4, R34a)*.

Usage:
  python scripts/build-catalogue.py                 write outputs/catalogue/
  python scripts/build-catalogue.py --check         report drift, write nothing
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_lib as V                                                # noqa: E402
import source_kind                                                   # noqa: E402
import record_language                                               # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

OUT_DIR = os.path.join(V.ROOT, "outputs", "catalogue")
JSON_PATH = os.path.join(OUT_DIR, "raw-catalogue.json")
CSV_PATH = os.path.join(OUT_DIR, "raw-catalogue.csv")
# The same rows with the slug on them, for the scripts that resolve a citation or key a
# store by it. Internal: nothing copies it into `site/` and nothing links it. See
# `INTERNAL_COLS` below for why it exists at all.
# Records by country, kind of source and year (review 9, R222): where the store is thin. Internal;
# the Statistics page draws its two margins, and the backfill queue (R226) reads the cells.
COVERAGE_PATH = os.path.join(OUT_DIR, "coverage.csv")
INTERNAL_CSV_PATH = os.path.join(OUT_DIR, "catalogue-internal.csv")
# What the catalogue was built from, so a later stage can tell whether it still holds.
# The report layer resolves its citations here rather than against `index/` (2026-08-14),
# and a resolution table nobody can date is one that goes stale in silence.
STAMP_PATH = os.path.join(OUT_DIR, "catalogue-stamp.json")

# Display names for the entity slugs a wikilink can point at, so `[[bill]]` in an author
# field publishes as "Bill Anderson" rather than as "bill". Corpus's own lookup, resolved
# from this file rather than from the working root: under the workroot `lookups/` is
# OSINT's, and a relative read would open the wrong file (`build-entity-names.py` carries
# the same warning for the write). It is a checked-in table like `taxonomy.csv`, not a
# build input — an absent or stale row costs the bare target and nothing else, which is
# what `dewiki` does without it.
# `realpath`, not `abspath`: `scripts/` is itself a junction in the workroot, so an
# unresolved parent lands on `scripts/.workroot/lookups`, which is OSINT's.
ENTITY_NAMES = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
                            "lookups", "entity-names.csv")


def entity_names():
    if not os.path.exists(ENTITY_NAMES):
        return {}
    with open(ENTITY_NAMES, encoding="utf-8-sig", newline="") as fh:
        return {r["slug"]: r["display"] for r in csv.DictReader(fh) if r.get("display")}


# **Two column sets, and the difference between them is the boundary between what is
# published and what is Corpus's own working detail** *(Bill, 2026-09-09)*.
#
# `CSV_COLS` is the download — `raw-catalogue.csv`, the country and region cuts, and the
# selection a reader cuts in the browser (`catalogue.py` -> `csv_cols()` reads this list
# by syntax tree, so the three cannot disagree). It carries what identifies and places a
# document: who published it, when, where it is about, and where to go and read it.
#
# Seven columns came out of it. `slug`, `lens`, `body_completeness`, `finance`,
# `artefact`, `words` and `url_note` are Corpus's and OSINT's handling notes about a
# record rather than facts about the document — a key into another repository's tree, a
# classification the site no longer shows, a completeness grade for our own copy, a
# filing flag, the names of files only we hold, a word count of a body the catalogue
# deliberately does not publish, and a note written for our own checks about why a
# record has no URL. `url_note` went on 2026-09-09 with the other six *(Bill)*: it reads
# as a lint's working note in a column a reader would expect to be about the document.
#
# `INTERNAL_COLS` is the same rows with `slug` and `url_note` restored, written beside it
# as `catalogue-internal.csv` and **never published**: the report layer resolves every
# citation through `slug -> url`, the bulletin keys its summary store on the slug, and
# `status_lib` sends a citation of a record with no URL to the catalogue entry instead,
# which is the one thing `url_note` is read for. The other five survive in
# `raw-catalogue.json`, which is the full record and is likewise internal. The rule is
# one line: **anything that needs the key reads the internal table; the download is the
# public one.**
# `source_kind` joined on 2026-11-25 *(Bill)*: the kind of source the record was read from
# (`source_kind.py`), published and a filter on the catalogue page. `language` joined on
# 2026-12-31 (review 9, R222): the language the held text is in (`record_language.py`).
CSV_COLS = ["title", "publisher", "author", "published", "date_precision",
            "places", "topics", "entities", "ingested", "url", "source_kind", "language"]

INTERNAL_COLS = ["slug"] + CSV_COLS + ["url_note"]


# **OECD CRS records are held but not listed** *(Bill, 2026-11-06)*. Their only `url` is a
# Data Explorer query for a whole donor-recipient-year (`DSD_CRS`), which opens a table of
# thousands of flows rather than the activity — not a link a reader can follow to the
# record. IATI records stay, because d-portal gives each activity a readable page; an IATI
# record whose only link is the CRS query goes with the CRS ones. Keyed on the URL, not the
# slug or `finance_origin`, because the URL is what makes a row unreadable.
# `catalogue-internal.csv` still carries every row: the citation paths resolve through it,
# and a CRS row cited by a finance table must keep resolving.
def listed(row) -> bool:
    u = row.get("url") or ""
    return not ("data-explorer.oecd.org" in u and "DSD_CRS" in u)


def items(rows):
    out = []
    langs = record_language.languages(rows)
    # Every free-text field a reader sees, de-wikilinked. Frontmatter is the wiki's own
    # prose and carries its cross-reference syntax; the catalogue is a published view and
    # must not (`vault_lib.dewiki`).
    names = entity_names()
    def txt(v):
        # An unquoted `author: [[bill]]` is YAML for a nested list, [["bill"]]: read it back as
        # the wikilink it was written as, or Bill's own pieces publish with no author (bill-notes 147).
        if isinstance(v, list) and len(v) == 1 and isinstance(v[0], list) and len(v[0]) == 1:
            v = f"[[{v[0][0]}]]"
        return V.dewiki(v, names) if isinstance(v, str) else ""
    artefacts = {r["path"].rsplit("/", 1)[-1]
                 for r in rows if r["d"].get("kind") == "artefact"}
    for r in rows:
        if not r["path"].startswith("raw/") or r["d"]["ext"] != ".md":
            continue
        fm, d = r["fm"], r["d"]
        held = [a for a in V.as_list(fm.get("artefact")) if a in artefacts]
        out.append({
            "slug": d["slug"],
            "path": r["path"],
            "title": txt(fm.get("title")) or d["slug"],
            # OSINT's one-line English subtitle for the record (`wiki/schemas.md` §4,
            # from 2026-09-05; `corpus-notes` 20). Records ingested before it carry
            # none and the catalogue renders nothing there - a backfill over them is
            # Bill's to commission. De-wikilinked like every other free-text field.
            "catalogue_hero": txt(fm.get("catalogue_hero")),
            "publisher": txt(fm.get("publisher")) or fm.get("publisher") or "",
            "author": txt(fm.get("author")),
            "published": fm.get("published") or "",
            "date_precision": fm.get("date_precision") or "",
            "url": fm.get("url") if isinstance(fm.get("url"), str) else "",
            # Only meaningful where `url` is blank, and only then does anything read it:
            # `wiki/schemas.md` §4's documented absence, carried so the citation path can
            # tell it from a field nobody filled in (see the module docstring).
            "url_note": txt(fm.get("url_note")),
            "source_kind": source_kind.classify(fm.get("url") if isinstance(fm.get("url"), str) else "")[0],
            "language": langs.get(d["slug"], ""),
            "places": V.as_list(fm.get("places")),
            "topics": V.as_list(fm.get("topics")),
            "entities": V.as_list(fm.get("entities")),
            "body_completeness": fm.get("body_completeness") or "",
            "finance": bool(fm.get("finance_origin")),
            "artefact": held,
            "words": d.get("words", 0),
            "ingested": fm.get("ingested") or "",
        })
    out.sort(key=lambda x: (x["published"], x["slug"]), reverse=True)
    return out


def unreadable(rows):
    """Records whose frontmatter the parser could not read — a shell in the catalogue.

    A record whose `---` block never closes parses to an empty frontmatter, and every field
    the catalogue takes from it falls back: `title` becomes the slug, `publisher`, `places`,
    `topics`, `published` and `url` are all blank. The row is written, counted, and published
    — and it appears on no country page, under no subject, with no link, while looking from
    the count like a record the catalogue holds. That is the catalogue answering wrongly
    rather than failing, so it is reported here.

    **It reports and does not fail.** The record is OSINT's, in a tree Corpus never writes to,
    so the repair is a note; stopping the build would hold every other output hostage to a
    file this side cannot mend.

    **The test is the effect, not the warning.** `vault_lib` raises `fm_warnings` for 77 records
    and 76 of them are fine — almost all are `unparsed-line`, a long `note:` the parser cannot
    split into a key and a value, on a record whose other fields read perfectly. Keying on the
    warning list would report those 76 every run until the noise was ignored along with the one.
    A missing `title` is the thing that makes a row a shell, and it is what the catalogue's own
    fallback to the slug keys on, so it stays true if the warning is ever renamed."""
    return sorted(r["d"]["slug"] for r in rows
                  if r["path"].startswith("raw/") and r["d"]["ext"] == ".md"
                  and not (r["fm"] or {}).get("title"))


def facets(rows):
    """Counts a filter UI can render its menus from without scanning the rows."""
    f = {}
    for key in ("places", "topics", "entities"):
        c = Counter(v for r in rows for v in r[key])
        # entities has a long single-reference tail by design (CLAUDE.md ->
        # Entities). This used to be capped at the top 200, for a filter menu
        # rendered as a list. The browse page renders the entity facet through
        # the same type-ahead it already uses for 62 places and 38 topics, so
        # the cap now only hides vocabulary from anyone reading this file —
        # including a reader checking whether a tag they searched for exists.
        # Uncapped 2026-08-24 (documentation/archived/catalogue-search.md, stage 1).
        f[key] = dict(c.most_common())
    f["publisher"] = dict(Counter(r["publisher"] for r in rows if r["publisher"]).most_common())
    f["year"] = dict(sorted(Counter(r["published"][:4] for r in rows if r["published"]).items()))
    f["body_completeness"] = dict(Counter(r["body_completeness"] for r in rows).most_common())
    return f


def write(all_rows, meta, stamp):
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = [r for r in all_rows if listed(r)]
    with open(STAMP_PATH, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"built": meta["built"],
                   "records": len(all_rows),          # catalogue-internal.csv's rows
                   "listed": len(rows),               # the published ones (`listed`)
                   "raw_md_files": stamp[0],
                   "raw_md_mtime_max": stamp[1]}, fh, indent=2)
        fh.write("\n")
    doc = {"built": meta["built"][:10],
           "count": len(rows),
           "note": "Catalogue of sources held in raw/. Metadata only — follow `url` "
                   "to the publisher. Derived by scripts/build-catalogue.py; do not edit.",
           "facets": facets(rows),
           "items": rows}
    # One item per line: this file is tracked and rebuilt often, so a pretty-printed
    # array would show a 7,700-row rewrite whenever one source changed, while a
    # single minified line would show a whole-file diff. A line per source diffs
    # like the vault does — one changed line per changed source.
    head = {k: v for k, v in doc.items() if k != "items"}
    with open(JSON_PATH, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("{\n")
        for k, v in head.items():
            fh.write(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},\n')
        fh.write(' "items": [\n')
        for n, item in enumerate(rows):
            fh.write(json.dumps(item, ensure_ascii=False, sort_keys=True))
            fh.write(",\n" if n < len(rows) - 1 else "\n")
        fh.write(" ]\n}\n")
    # `utf-8-sig` — a BOM, like every other CSV the site publishes *(2026-08-25)*. This
    # file is 26,000 non-ASCII characters of French, Portuguese and Arabic titles, and
    # Excel on Windows opens a BOM-less CSV in the ANSI codepage: `Republica` arrives as
    # `RepÃºblica` on the biggest download on the site while the finance CSVs beside it
    # open clean, because those have carried a BOM since they were written. Nothing was
    # wrong upstream — `lint-mojibake.py` is clean over inputs and derived alike — so the
    # fault was Excel guessing, and the BOM is how a file stops it guessing.
    #
    # The reader's filtered cut must carry one too, or it opens worse than the whole file
    # it was cut from. `catalogue.py` -> `toCSV` prepends it and
    # `test_catalogue_export.py` compares the bytes, so the two cannot drift apart in
    # silence. Every Python reader of this file already opens it `utf-8-sig`, which reads
    # both forms; `bulletin.py` and `lint-scope.py` were the two that did not and now do.
    #
    # Both CSVs are written from one pass over the same flattened rows, so the internal
    # table is the download plus a key rather than a second reading of the vault.
    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as pub, \
            open(INTERNAL_CSV_PATH, "w", encoding="utf-8-sig", newline="") as int_:
        wp = csv.DictWriter(pub, fieldnames=CSV_COLS, extrasaction="ignore")
        wi = csv.DictWriter(int_, fieldnames=INTERNAL_COLS, extrasaction="ignore")
        wp.writeheader()
        wi.writeheader()
        for r in all_rows:
            flat = dict(r)
            for k in ("places", "topics", "entities", "artefact"):
                flat[k] = "; ".join(flat[k])
            if listed(r):
                wp.writerow(flat)
            wi.writerow(flat)
    cells = Counter((p, r["source_kind"], (r["published"] or "")[:4]) for r in rows for p in set(r["places"]))
    with open(COVERAGE_PATH, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["place", "source_kind", "year", "records"])
        w.writerows([*k, n] for k, n in sorted(cells.items()))
    return doc


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="report how far the written catalogue is from the vault")
    a = ap.parse_args()

    # The stamp is read BEFORE the index is refreshed, deliberately. Anything that changes in
    # `raw/` between these two lines then makes the written stamp look *older* than the tree,
    # so the next run rebuilds — where the other order would stamp the catalogue newer than the
    # rows it actually contains and the staleness would never be noticed.
    stamp = V.raw_md_state()
    meta = V.ensure_fresh()
    index_rows = V.load_index(auto=False)
    rows = items(index_rows)
    shells = unreadable(index_rows)

    if a.check:
        if not os.path.exists(JSON_PATH):
            print(f"catalogue: not written yet ({len(rows):,} sources would be)")
            return 1
        held = json.load(open(JSON_PATH, encoding="utf-8"))
        rows = [r for r in rows if listed(r)]
        drift = len(rows) - held.get("count", 0)
        print(f"catalogue: {held.get('count', 0):,} rows written {held.get('built')}, "
              f"{len(rows):,} in the vault ({drift:+,})")
        return 0 if drift == 0 else 1

    doc = write(rows, meta, stamp)
    print(f"catalogue: {doc['count']:,} sources listed -> outputs/catalogue/ "
          f"({len(rows) - doc['count']:,} CRS records held for citation, not listed)")
    print(f"  raw-catalogue.json {os.path.getsize(JSON_PATH)/1e6:.1f} MB, "
          f"raw-catalogue.csv {os.path.getsize(CSV_PATH)/1e6:.1f} MB "
          f"({len(CSV_COLS)} columns, published), "
          f"catalogue-internal.csv {os.path.getsize(INTERNAL_CSV_PATH)/1e6:.1f} MB "
          f"({len(INTERNAL_COLS)} columns, not published)")
    print(f"  facets: {len(doc['facets']['places'])} places, "
          f"{len(doc['facets']['topics'])} topics, "
          f"{len(doc['facets']['publisher'])} publishers, "
          f"{len(doc['facets']['year'])} years")
    if shells:
        print(f"  {len(shells)} record(s) with unreadable frontmatter — catalogued as a shell "
              f"(slug for a title, no place, no subject, no link); OSINT's to fix, note it:")
        for s in shells:
            print(f"     {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
