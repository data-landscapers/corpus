#!/usr/bin/env python3
"""whos-who-publish.py — the Who's Who page, its search data and its download.

    python scripts/whos-who-publish.py          -> outputs/whos-who/whos-who.csv
                                                   site/whos-who/index.html
                                                   site/whos-who/whos-who.csv, -metadata.csv
                                                   site/whos-who/data/index.json, src-NNN.json
    python scripts/whos-who-publish.py --check  # build in memory, report, write nothing

`documentation/whos-who.md` §8 and §8a are the design; stage 5 is this file. It reads
`build/whos-who/positions.csv` (written by `whos-who-people.py`) and the lookups beside it,
and runs after them in `rebuild.py` stage 2e.

**A published row is six fields** — `name`, `year`, `position`, `organisation`, `country`,
`source_url` — and this is the one place they are cut. `country` is the organisation's, never
the person's (Bill asked for it, 2026-11-20). `year` is the attested year, or
`2015–2019` where the source states a term. A `held` row without a stated term reads
*Minister of Finance (former)*, §5. Suppressed people and pairs are dropped here again,
whatever `positions.csv` holds.

**The page shows nothing until the reader searches** *(Bill, 2026-11-20)*, so the search
data is fetched on first use, not with the page. It is the catalogue's split:

- `data/index.json`, everything a search, a filter or a row needs except the source URL:
  people (published name and every alias), organisations (name, place, lineage group),
  positions, and the rows as columns of offsets.
- `data/src-NNN.json`, the source URLs, keyed by the catalogue's append-only document id
  in blocks of 1,000. A block changes only when a source in its range is first cited, so a
  nightly build rewrites one or two of them rather than all. The page fetches the blocks a
  row panel or a filtered download needs.

**No `person_id` reaches the site.** People are listed in name order and a row points at
a position in that list, which is renumbered by every build and means nothing outside it
(§8a). The chunk files are internal and carry no stability promise; `whos-who.csv` is the
supported download, undated and current-only, `design.md` §9's named exception.

**Launched 2026-11-25** *(Bill)*: indexed, in the sitemap and in the nav. It was live
unlinked and `noindex` from 2026-11-20.
"""
from __future__ import annotations

import argparse
import collections
import csv
import gzip
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import whos_who_lib as W  # noqa: E402
from chrome_lib import (MAIN_SITE, SITE_BASE, chrome, external_links, feedback,  # noqa: E402
                        feedback_href, foot, ga, info, info_entry, info_html, script, styles)

ROOT = W.ROOT
POSITIONS = ROOT / "build" / "whos-who" / "positions.csv"
PEOPLE = ROOT / "lookups" / "people.csv"
ALIASES = ROOT / "lookups" / "person-aliases.csv"
SUPPRESS = ROOT / "lookups" / "whos-who-suppress.csv"
DOC_IDS = ROOT / "outputs" / "catalogue" / "doc-ids.csv"
OUT = ROOT / "outputs" / "whos-who" / "whos-who.csv"
SITE = ROOT / "site" / "whos-who"
DATA = SITE / "data"

COLS = ["name", "year", "position", "organisation", "country", "source_url"]
BLOCK = 1000                       # source ids per src-NNN.json
SEP = "; "                         # between the source URLs of one published row
URL = f"{SITE_BASE}/whos-who/"
ROBOTS = ""                        # indexed since the launch, 2026-11-25

# What every view and the download say the rows are (§8a). One copy: the page, the
# metadata file and, at launch, the method section all quote it.
# The disclaimer is Bill's to edit, in `content/info.md` -> *Who's Who disclaimer*: set
# under the search at the table's width, and the metadata's `(all)` row as plain text.
CAUTION = " ".join(re.sub(r"[*_`]", "", info_entry("Who's Who disclaimer")).split())

FIELDS = [
    ("name", "The person's name, in the fullest form the sources give."),
    ("year", "The year the source attests, or the term it states (2015–2019). "
             "Not a term of office."),
    ("position", "The title as the source gives it. (former) marks a source describing "
                 "a past holder. Journalist: wrote the source for the outlet. Contributing "
                 "author: wrote it as a guest, and it states no post."),
    ("organisation", "The organisation, under the name it had. Government bodies carry "
                     "their country."),
    ("country", "The organisation's country, or its region for a regional or global body. "
                "Not the person's nationality."),
    ("source_url", "The publisher's own pages making the statement, separated by '; '."),
]


def read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def year_of(r: dict) -> str:
    y, z = r["year"], r["year_to"]
    return f"{y}–{z}" if z and z != y else y


PIECES: set | None = None


def position_of(r: dict) -> str:
    global PIECES
    if PIECES is None:
        PIECES = W.contributed()
    p = W.shown_position(r["position"], r["source_url"], r["slug"], PIECES)
    return f"{p} (former)" if r["tense"] == "held" and not r["year_to"] else p


def position_key(p: str) -> str:
    """What two written forms of one title share: no case, accents, hyphens or extra spaces.
    *Secretary-General*, *Secretary General* and *secretary‑general* are one title;
    *secrétaire général* is French and stays its own (§5)."""
    return " ".join(re.sub(r"[-‐‑‒–—]", " ", W.fold(p)).split())


def lineage_groups(slugs: set[str]) -> dict[str, str]:
    """canonical slug -> the slug its lineage group is known by, so selecting any name a
    ministry has had selects them all (§8a). Union-find over `org-lineage.csv`."""
    parent = {s: s for s in slugs}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for r in read(W.LINEAGE):
        a, b = find(r["slug"]), find(r["successor_slug"])
        if a != b:
            parent[max(a, b)] = min(a, b)
    return {s: find(s) for s in slugs}


def build() -> dict:
    orgs = {r["slug"]: r for r in read(W.ORGS)}
    people = {r["person_id"]: r["name"] for r in read(PEOPLE) if r["name"]}
    aliases = collections.defaultdict(set)
    for r in read(ALIASES):
        aliases[r["person_id"]].add(r["alias"])
    gone_people, gone_pairs = set(), set()
    for r in read(SUPPRESS):
        (gone_pairs.add((r["person_id"], r["slug"])) if r["slug"]
         else gone_people.add(r["person_id"]))
    cat = W.catalogue()
    doc_id = {r["slug"]: int(r["id"]) for r in read(DOC_IDS)}
    places = {**W.countries(), "XGL": "International"}   # a UN agency, a global NGO
    person_names = {W.fold(n) for n in people.values()} | {W.fold(a) for s in aliases.values() for a in s}

    facts, dropped = [], collections.Counter()
    for r in read(POSITIONS):
        pid = r["person_id"]
        canon = orgs.get(r["slug"], {}).get("canonical_slug") or r["slug"]
        if pid in gone_people or (pid, r["slug"]) in gone_pairs or (pid, canon) in gone_pairs:
            dropped["suppressed"] += 1
            continue
        if pid not in people:
            dropped["no published name"] += 1
            continue
        if canon not in orgs:
            dropped["organisation not in organisations.csv"] += 1
            continue
        if W.fold(orgs[canon]["name"]) in person_names:
            dropped["organisation is a person's tag"] += 1      # *Abdelmadjid Tebboune*
            continue
        item = cat.get(r["source_url"])
        if not item or item.get("slug") not in doc_id:
            dropped["source not in the catalogue"] += 1
            continue
        facts.append((pid, canon, year_of(r), int(r["year"]), position_of(r),
                      r["source_url"], doc_id[item["slug"]]))

    # One row per person, position, organisation and year, its sources joined (Bill,
    # 2026-11-20). The cache and positions.csv stay one row a source, which is what ids
    # anchor on; only the published row is collapsed. Positions group on case, accents,
    # hyphens and spacing, and publish under the form the sources use most.
    grouped = collections.defaultdict(list)
    for f in facts:
        grouped[(f[0], f[1], f[2])].append(f)
    def best(forms, parts):
        """The form a row shows: never a bare abbreviation (*DG*, *CEO*) when a written-out
        form exists, then English, the most titles, the most qualifiers (*Vice-President for
        Private Sector*, not *Vice-President*), a capital, fewest abbreviations, the sources'
        commonest wording, the shorter."""
        def bare(t):
            ws = re.findall(r"[^\W\d_]+", t)
            return bool(ws) and all(w.isupper() or len(w) <= 3 for w in ws)
        return min(forms, key=lambda t: (
            bare(t), not W.is_english(t), -len(parts[t]),
            -sum(len(k.partition(" |")[2].split()) for k in parts[t]),   # the fuller title
            not t[:1].isupper(),
            sum(1 for w in re.findall(r"\w+", t) if len(w) > 1 and w.isupper()),
            -forms[t], len(t.split()), t))

    # One title reads one way across a person's years at an organisation (Bill, 2026-11-20:
    # Wale Ajisebutu was *chief executive officer*, *Chief Executive Officer* and *CEO* in
    # three years). Every written form is pooled under its exact set of parts; a row then
    # shows the pool's best form for its chosen title's parts.
    ows = {c: W.org_words(orgs[c]["name"]) for c in {f[1] for f in facts}}
    pool = collections.defaultdict(collections.Counter)
    for f in facts:
        k = W.title_parts(f[4], owords=ows[f[1]]) or frozenset({position_key(f[4])})
        pool[(f[0], f[1], k)][f[4]] += 1
    shown = collections.defaultdict(list)          # two titles that now read alike are one row
    for (pid, canon, year), fs in grouped.items():
        for fs, forms, parts in same_titles(fs, orgs[canon]["name"]):
            position = best(forms, parts)
            alike = pool[(pid, canon, parts[position])]
            # A form naming a country the year's own sources do not name is another year's
            # post, not this year's wording (claim audit 2026-12-07, c42c8bde5b: Guinea-Bissau's
            # 2023 *Representante* shown as *Zimbabwe Representative*).
            own = set().union(*(places_in(t) for t in forms))
            alike = collections.Counter({t: n for t, n in alike.items() if places_in(t) <= own})
            if len(alike) > 1:
                position = best(alike, {t: parts[position] for t in alike})
            shown[(pid, canon, year, position)].extend(fs)
    rows = [row_of(pid, canon, year, position, fs, people, orgs, places)
            for (pid, canon, year, position), fs in shown.items()]
    rows.sort(key=lambda x: (W.fold(x["name"]), x["y0"], W.fold(x["organisation"]),
                             W.fold(x["position"])))
    return finish(rows, people, aliases, orgs, places, dropped)


def places_in(t: str) -> set[str]:
    """The country words a written position names (`title_parts` drops them)."""
    return {w for w in re.findall(r"\w+", W.fold(t)) if w in W.CTOK}


def same_titles(fs: list, organisation: str):
    """Split one person's facts at one organisation in one year into titles: two written
    positions are one title when they share a part (`W.title_parts`), and the sharing
    chains, so *DG* and *CEO* meet through *Director General and CEO*. Yields each title's
    facts, its written forms counted, and each form's parts."""
    ow = W.org_words(organisation)
    forms = collections.Counter(f[4] for f in fs)
    parts = {t: W.title_parts(t, owords=ow) or frozenset({position_key(t)}) for t in forms}
    up = {t: t for t in forms}

    def find(t):
        while up[t] != t:
            t = up[t]
        return t
    owner = {}
    for t in sorted(forms):
        for k in parts[t]:
            if k in owner:
                a, b = find(owner[k]), find(t)
                if a != b:
                    up[max(a, b)] = min(a, b)
            else:
                owner[k] = t
    # A title and a fuller form of it are one: *Principal Secretary*, *Principal Secretary
    # for ICT* (Bill, 2026-11-20). A rank word differs in the title words, so *Deputy
    # Governor* never meets *Governor*.
    ts = sorted(forms)
    for i, t in enumerate(ts):
        for u in ts[i + 1:]:
            if any(W.same_title(a, b) for a in parts[t] for b in parts[u]):
                a, b = find(t), find(u)
                if a != b:
                    up[max(a, b)] = min(a, b)
    groups = collections.defaultdict(list)
    for f in fs:
        groups[find(f[4])].append(f)
    for g in groups.values():
        fc = collections.Counter(f[4] for f in g)
        yield g, fc, {t: parts[t] for t in fc}


def row_of(pid, canon, year, position, fs, people, orgs, places) -> dict:
    src = sorted({(f[6], f[5]) for f in fs})
    return {"pid": pid, "org": canon, "name": people[pid], "year": year,
            "y0": fs[0][3], "position": position,
            "organisation": orgs[canon]["name"],
            "country": places.get(orgs[canon]["place"], orgs[canon]["place"]),
            "source_url": SEP.join(u for _, u in src), "sids": [i for i, _ in src],
            "urls": dict(src)}


def finish(rows, people, aliases, orgs, places, dropped) -> dict:
    # People in name order; the index is all a row carries, and it is renumbered every build.
    pids = sorted({x["pid"] for x in rows}, key=lambda p: (W.fold(people[p]), p))
    p_ix = {p: i for i, p in enumerate(pids)}
    org_slugs = sorted({x["org"] for x in rows}, key=lambda s: (W.fold(orgs[s]["name"]), s))
    o_ix = {s: i for i, s in enumerate(org_slugs)}
    group = lineage_groups(set(org_slugs))
    abbrev = collections.defaultdict(list)            # searched, never shown
    for r in W.read_csv(W.ABBREV, W.ABBREV_COLS):
        c = orgs.get(r["slug"], {}).get("canonical_slug", r["slug"])
        if r["abbreviation"] not in abbrev[c]:
            abbrev[c].append(r["abbreviation"])
    positions = sorted({x["position"] for x in rows}, key=W.fold)
    t_ix = {p: i for i, p in enumerate(positions)}
    used_places = sorted({orgs[s]["place"] for s in org_slugs if orgs[s]["place"]},
                         key=lambda c: places.get(c, c))
    unnamed = [c for c in used_places if c not in places]
    if unnamed:                                  # a bare code reads as a defect on the page
        raise SystemExit(f"whos-who: no country name for {', '.join(unnamed)}; "
                         "add it to FOREIGN in whos_who_lib.py")

    index = {
        "block": BLOCK,
        "places": {c: places.get(c, c) for c in used_places},
        "orgs": [[orgs[s]["name"], orgs[s]["place"], o_ix.get(group[s], o_ix[s])]
                 + ([abbrev[s]] if abbrev.get(s) else []) for s in org_slugs],
        "people": [[people[p], sorted(a for a in aliases[p] if a != people[p])] for p in pids],
        "positions": positions,
        "rows": {"p": [p_ix[x["pid"]] for x in rows], "o": [o_ix[x["org"]] for x in rows],
                 "t": [t_ix[x["position"]] for x in rows], "y": [x["year"] for x in rows],
                 "s": [x["sids"] for x in rows]},
        "count": len(rows),
    }
    blocks = collections.defaultdict(dict)
    for x in rows:
        for sid, url in x["urls"].items():
            blocks[sid // BLOCK][str(sid)] = url
    return {"rows": rows, "index": index, "blocks": blocks, "dropped": dropped,
            "people": len(pids), "orgs": len(org_slugs), "sources": len({i for x in rows for i in x["sids"]})}


def csv_text(cols, rows) -> str:
    import io
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    w.writerows(rows)
    return "\ufeff" + buf.getvalue()              # every site CSV carries a BOM (chrome_lib.with_bom)


def write_if_changed(path: Path, text: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Who's Who — Data Landscapers</title>
<meta name="description" content="Who held which position at which organisation in Africa's digital public sector, with the source that says so.">
<link rel="canonical" href="{url}">
{robots}{styles}
<link rel="icon" href="{main}/assets/favicon.svg" type="image/svg+xml">
{ga}
</head>
<body>
<div class="site-wrap">

{chrome}

  <main id="main">
  <div class="container whos-who">
    <!-- The whole head stays put while the rows scroll: title, search, status and
         disclaimer (Bill, 2026-11-20). The table parks its header beneath it
         (`data-dt-above`, datatable v6). -->
    <div class="ww-bar" data-dt-above>
    <header class="article-header">
      {feedback}
      <div class="ww-head">
        <h1 class="article-header__title">Who's Who{info_btn}</h1>
        <p class="ww-stats">{people:,} people · {orgs:,} organisations · {count:,} rows · {sources:,} sources</p>
      </div>
    </header>
    {info_panel}

    <form class="ww-search dt-controls" role="search" onsubmit="return false">
      <input type="search" id="ww-q" class="dt-search" placeholder="Name, position or organisation" aria-label="Search names, positions and organisations" autocomplete="off">
      <select id="ww-place" aria-label="Country"><option value="">All countries</option>{place_opts}</select>
      <input type="search" id="ww-org" list="ww-orgs" placeholder="Organisation" aria-label="Organisation" autocomplete="off">
      <datalist id="ww-orgs"></datalist>
      <a class="btn btn--sm" href="whos-who.csv" download>&darr; All rows</a>
      <button type="button" class="btn btn--sm" id="ww-dl" disabled>&darr; These rows</button>
      <a class="btn btn--sm" href="whos-who-metadata.csv" download>&darr; Metadata</a>
    </form>

    <p class="ww-status" id="ww-status" aria-live="polite">Search at least three letters, or choose a country or an organisation.</p>

    <div class="ww-caution">{caution}</div>
    </div>
    <div id="ww-results" class="ww-results"></div>

    <p class="ww-correct">Something wrong, or a row about you that you want removed? <a href="{correct}">Write to us</a>.</p>

    <noscript><p>The search needs JavaScript. Every row is in the <a href="whos-who.csv">full download</a>.</p></noscript>
  </div>
  </main>

{foot}

{datatable_js}
{whos_who_js}
</div>
</body>
</html>
"""


def page(b: dict) -> str:
    opts = "".join(f'<option value="{html.escape(c)}">{html.escape(n)}</option>'
                   for c, n in b["index"]["places"].items())
    return external_links(PAGE.format(
        url=URL, robots=ROBOTS, styles=styles(1, "datatable.css", "whos-who.css"),
        main=MAIN_SITE, ga=ga(), chrome=chrome("Who's Who", depth=1),
        feedback=feedback("Who's Who", URL), caution=info_html("Who's Who disclaimer"),
        info_btn=info("Who's Who")[0], info_panel=info("Who's Who")[1],
        people=b["people"], orgs=b["orgs"], count=len(b["rows"]), sources=b["sources"],
        place_opts=opts,
        correct=feedback_href("Who's Who correction or removal", URL),
        foot=foot(depth=1), datatable_js=script("datatable.js", 1),
        whos_who_js=script("whos-who.js", 1)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="build in memory and report")
    a = ap.parse_args(argv)
    b = build()
    out = csv_text(COLS, [[x[c] for c in COLS] for x in b["rows"]])
    idx = json.dumps(b["index"], ensure_ascii=False, separators=(",", ":"))
    print(f"whos-who-publish: {len(b['rows']):,} rows, {b['people']:,} people, "
          f"{b['orgs']:,} organisations, {b['sources']:,} sources; "
          f"index {len(gzip.compress(idx.encode())):,} bytes compressed")
    for why, n in b["dropped"].most_common():
        print(f"  dropped {n:,}: {why}")
    if a.check:
        return 0
    meta = csv_text(["field", "meaning"], FIELDS + [("(all)", CAUTION)])
    wrote = [p for p, t in ((OUT, out), (SITE / "whos-who.csv", out),
                            (SITE / "whos-who-metadata.csv", meta),
                            (DATA / "index.json", idx), (SITE / "index.html", page(b)))
             if write_if_changed(p, t)]
    keep = set()
    for k, urls in b["blocks"].items():
        p = DATA / f"src-{k:03d}.json"
        keep.add(p.name)
        if write_if_changed(p, json.dumps(dict(sorted(urls.items(), key=lambda kv: int(kv[0]))),
                                          ensure_ascii=False, separators=(",", ":"))):
            wrote.append(p)
    for p in DATA.glob("src-*.json"):
        if p.name not in keep:
            p.unlink()
            wrote.append(p)
    print(f"  wrote {len(wrote)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
