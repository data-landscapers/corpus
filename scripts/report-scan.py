#!/usr/bin/env python3
"""report-scan.py — the script gate of the report update (BUILD.md stage 4, REPORT-UPDATE.md).

Which initialised units hold sources the report pass has not yet looked at.

The unit of "new" is a **set difference, not a date window**: a source counts as unconsidered
until its slug appears in the unit's `considered.txt`. That makes an interrupted run repeat exactly
the work it did not finish, catches a source published years ago but ingested last night, and
leaves no clock to drift against — the same argument as `new/ -> raw/`.

**`considered.txt` alone is the test, not the ledger as well** *(housekeeping 30, 2026-10-23)*.
Counting a cited slug as considered made `--slugs` shrink as the run cited: a pass that cited first
and then ran `--mark UNIT $(--slugs UNIT)` skipped every slug it had just cited, leaving 7 CIV and 2
MRT slugs unmarked. So `--slugs` now lists the same set from the start of a pass to its end, and
`--mark` also records every slug the ledger cites, which keeps cited a subset of considered. A
source on `origin_status: hold` is listed nowhere: `--mark` cannot consume it, so listing it would
put it in front of every pass until the hold cleared, and it reappears on its own once it does.

    python scripts/report-scan.py                 # the work order, one line per unit
    python scripts/report-scan.py --json          # the same, machine-readable
    python scripts/report-scan.py --slugs NGA     # the unconsidered slugs for one unit
    python scripts/report-scan.py --mark NGA a b  # record slugs (and all the ledger cites) as considered
    python scripts/report-scan.py --sections NGA  # status sub-sections owed a whole re-read
    python scripts/report-scan.py --sections-read NGA  # stamp that re-read done today
    python scripts/report-scan.py --packet NGA --out F # everything stage 4 reads for a unit, one file

**`--packet`** *(housekeeping 261)*: stage 4's writers spent a quarter of their turns gathering
what this writes in one call — the new slugs with title, topics, hub line and body, then the
ledger's rows condensed (the first source only), then `gaps.csv`. Bodies are cut at `PACKET_BODY` characters; a record
needing more is opened at its path, which the packet prints.

**The set difference never looks back, so a count does it** *(strategic review 5, R76)*. A unit's
sources ingested since its last whole read that touch a status sub-section are counted; past
`REREAD_AFTER`, the sub-sections those sources' `topics:` name are owed a whole re-read in this
build. Only news counts, and nothing is owed within `REREAD_GAP` days of the last whole read
(`sections_owed`). The last whole read is the latest of the unit's review (`corpus-logs/unit-review.csv`), its last
sub-section re-read (`sections-read.txt`), its status initialisation
(`corpus-logs/status-init-progress.csv`) and `CLOCK_FLOOR`, so every whole read resets the clock and a
unit never re-reads the same pile twice.
"""
import argparse
import collections
import importlib.util
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vault_lib  # noqa: E402

# One definition of "initialised", imported rather than restated: a header-only shell is an
# interrupted run, not a done unit, and two copies of that test is how the two drift apart.
_spec = importlib.util.spec_from_file_location("rci", os.path.join(HERE, "report-country-init.py"))
_rci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_rci)

# The region scope rule, imported for the same reason: a nightly set difference taken over a
# different base than the initialisation read would leave a region's institutional sources
# permanently unconsidered (`REPORT-REGION.md` -> Scope).
_spec_r = importlib.util.spec_from_file_location("rri", os.path.join(HERE, "report-region-init.py"))
_rri = importlib.util.module_from_spec(_spec_r)
_spec_r.loader.exec_module(_rri)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPORTS = "outputs/reports"
ROOT = os.path.dirname(os.path.realpath(HERE))   # through the .workroot junction to Corpus
UNIT_REVIEW = os.path.join(ROOT, "corpus-logs", "unit-review.csv")
STATUS_INIT = os.path.join(ROOT, "corpus-logs", "status-init-progress.csv")
REREAD_AFTER = 15      # sources since the last whole read past which touched sub-sections are re-read
REREAD_LAG = 7         # days from publication to ingest within which a source counts: news, not a backfill
REREAD_GAP = 14        # days a whole read stands before another can be owed
# The clock never starts before the rule did. A pile that formed before 2026-09-25 is the
# monthly rotation's to clear: counted from the start, KEN, NGA and ZAF each owed 30-plus
# sub-sections, which is a unit review run inside the build, not a re-read.
CLOCK_FLOOR = "2026-09-24"
PACKET_BODY = 6000     # characters of each new record's body in --packet


def units():
    """Initialised units — the folder is the state, and the state is rows (REPORT-COUNTRY.md)."""
    if not os.path.isdir(REPORTS):
        return []
    return sorted(d for d in os.listdir(REPORTS)
                  if os.path.isdir(os.path.join(REPORTS, d)) and _rci.initialised(d))


def sources_by_place():
    """{unit: {slug}} over raw/ — the places facet for a country, the scope rule for a region.

    A region's base is not its place tag alone: an ECOWAS decision reported from Abuja is tagged
    `NGA` and reaches the unit through the institution it names. `XSS` folds into `XAF` and `XGL`
    is not a unit, so neither is left in the map to be reported as a place awaiting a report."""
    rows = vault_lib.load_index()
    out = collections.defaultdict(set)
    for r in rows:
        d, fm = r.get("d") or {}, r.get("fm") or {}
        if d.get("kind") != "source" or d.get("folder") != "raw":
            continue
        slug = d.get("slug") or os.path.basename(r["path"])[:-3]
        for p in (fm.get("places") or []):
            out[str(p).strip()].add(slug)
    for code, slugs in _rri.scope(rows)[0].items():
        out[code] = set(slugs)
    for code in ("XSS", "XGL"):
        out.pop(code, None)
    return out


def cited(unit):
    """Slugs the ledger already carries."""
    path = os.path.join(REPORTS, unit, "ledger.csv")
    out = set()
    if not os.path.isfile(path):     # --slugs on a unit not yet initialised: everything is new
        return out
    import csv
    for row in csv.DictReader(io.open(path, encoding="utf-8", newline="")):
        if vault_lib.blank_csv_row(row):
            continue
        for s in (row.get("sources") or "").replace(";", "|").split("|"):
            if s.strip():
                out.add(s.strip())
    return out


def considered_path(unit):
    return os.path.join(REPORTS, unit, "considered.txt")


def considered(unit):
    p = considered_path(unit)
    if not os.path.isfile(p):
        return set()
    return {ln.strip() for ln in io.open(p, encoding="utf-8") if ln.strip()}


def held_slugs():
    """Slugs whose source is on `origin_status: hold` — read but not citable, so not considerable."""
    out = set()
    for r in vault_lib.load_index():
        d, fm = r.get("d") or {}, r.get("fm") or {}
        if d.get("kind") != "source" or d.get("folder") != "raw":
            continue
        if str(fm.get("origin_status") or "").strip().lower() == "hold":
            out.add(d.get("slug") or os.path.basename(r["path"])[:-3])
    return out


def unconsidered(unit, by_place, held=None):
    """The unit's sources not yet in `considered.txt`, cited or not, less those on hold."""
    held = held_slugs() if held is None else held
    return by_place.get(unit, set()) - considered(unit) - held


def mark(unit, slugs):
    """Record slugs as looked at — whether or not they moved a row. A source read once and found
    inert is never read again, which is what keeps the nightly cost proportional to the night.

    A source on `origin_status: hold` is the exception: it is unreadable, not inert, so marking it
    considered would consume it permanently and no pass would return to it once the hold cleared
    (post-run note 138 — 12 held sources across five units, and two RWA rows left unsettled).

    Every slug the ledger cites is marked with them: a cited source has been read, and `--mark
    UNIT` with no slugs is the backfill for a ledger cited before this rule (housekeeping 30)."""
    have = considered(unit) | held_slugs()
    # Strip before testing. A caller piping `--slugs` through a shell on Windows appends \r to
    # every argument, which matched nothing in `have`, wrote held sources into considered.txt and
    # left no trace — `considered()` strips on read, so the damage was invisible afterwards.
    clean = [s for s in (x.strip() for x in slugs) if s]
    clean += sorted(cited(unit) - set(clean))
    # Refuse a slug that is not in this unit's own source set. Parallel unit passes that stage
    # their slug list under a shared filename can overwrite each other, and a foreign slug written
    # here is silent and permanent: it consumes nothing visible, but the unit it *belongs* to never
    # sees it again. Membership is the only test that catches it.
    own = sources_by_place().get(unit, set())
    alien = [s for s in clean if s not in own and s not in cited(unit)]
    if alien:
        sys.stderr.write(f"{unit}: refused {len(alien)} slug(s) not in this unit's source set: "
                         + ", ".join(alien[:5]) + ("…" if len(alien) > 5 else "") + "\n")
    new = [s for s in clean if s in own and s not in have]
    if new:
        with io.open(considered_path(unit), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(new) + "\n")
    return len(new)


def sections_read_path(unit):
    return os.path.join(REPORTS, unit, "sections-read.txt")


def _dates_from(path, key, col):
    import csv
    if not os.path.isfile(path):
        return {}
    with io.open(path, encoding="utf-8-sig", newline="") as fh:
        return {r[key]: (r.get(col) or "").strip() for r in csv.DictReader(fh)}


def last_whole_read(unit):
    """The date the unit's status was last read whole, never earlier than `CLOCK_FLOOR`."""
    dates = [CLOCK_FLOOR, _dates_from(UNIT_REVIEW, "unit", "last_reviewed").get(unit, ""),
             _dates_from(STATUS_INIT, "iso3", "compiled").get(unit, "")]
    p = sections_read_path(unit)
    if os.path.isfile(p):
        dates.append(io.open(p, encoding="utf-8").read().strip())
    return max(dates)


def status_sections(unit):
    """The sub-section ids the unit's status report carries, in document order."""
    import re
    p = os.path.join(REPORTS, unit, f"{unit}-status.md")
    if not os.path.isfile(p):
        return []
    return re.findall(r"^<!-- ([a-z]+\.[a-z]+) -->\s*$", io.open(p, encoding="utf-8").read(), re.M)


def _date(v):
    import datetime
    try:
        return datetime.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _is_news(published, ingested):
    """Published at most `REREAD_LAG` days before ingest; undated records are not news."""
    p, i = _date(published), _date(ingested)
    return bool(p and i and (i - p).days <= REREAD_LAG)


def _days_since(day):
    import datetime
    d = _date(day)
    return (datetime.date.today() - d).days if d else 10 ** 6


def sections_owed(unit, by_place=None, rows=None):
    """`(since, count, {section: sources})` — the re-read a unit owes; empty under the threshold.

    Only a source whose `topics:` name one of the unit's status sub-sections counts: a budget
    book tagged `finance.budget` alone touches nothing the status says. A record with no
    `ingested:` is not counted, since it cannot be placed after anything. Nor is a deal record
    (one carrying `deal_id:`): what it can change is the non-state count, which a derived
    paragraph states and check K holds to the table, so a dataset backfill of thousands of
    commitments does not make every sub-section it tags owe a whole re-read (2026-11-06).

    **Only news counts, and a whole read stands a fortnight** *(housekeeping 61, 2026-11-13)*. A
    source counts when it was published at most `REREAD_LAG` days before it was ingested: the
    maturity rebuild stages old documents by the hundred, and in the week to 2026-11-13 they were
    88% of what touched a status sub-section, so every unit crossed the threshold every night. And
    nothing is owed inside `REREAD_GAP` days of the last whole read, so a re-read falls on a unit
    about once a fortnight between unit reviews. A record with no `published:` date does not count."""
    by_place = sources_by_place() if by_place is None else by_place
    rows = vault_lib.load_index() if rows is None else rows
    since = last_whole_read(unit)
    mine = by_place.get(unit, set())
    have = set(status_sections(unit))
    touched = []
    for r in rows:
        d, fm = r.get("d") or {}, r.get("fm") or {}
        ing = str(fm.get("ingested") or "")[:10]
        if d.get("folder") != "raw" or not ing or ing <= since or fm.get("deal_id"):
            continue
        if (d.get("slug") or os.path.basename(r["path"])[:-3]) not in mine:
            continue
        if not _is_news(fm.get("published"), ing):
            continue
        secs = {str(t) for t in (fm.get("topics") or [])} & have
        if secs:
            touched.append(secs)
    owed = {}
    if len(touched) > REREAD_AFTER and _days_since(since) >= REREAD_GAP:
        for secs in touched:
            for s in secs:
                owed[s] = owed.get(s, 0) + 1
    return since, len(touched), owed


def _body(path):
    t = io.open(path, encoding="utf-8", errors="replace").read()
    if t.startswith("---"):
        end = t.find("\n---", 3)
        t = t[end + 4:] if end > 0 else t
    t = t.strip()
    return t if len(t) <= PACKET_BODY else t[:PACKET_BODY] + f"\n[... cut at {PACKET_BODY} of {len(t)} characters]"


def packet(unit, out, by_place):
    """Write stage 4's reading for `unit` to `out`: new sources, the ledger, the gaps."""
    import csv
    want = unconsidered(unit, by_place)
    recs = {}
    for r in vault_lib.load_index():
        d = r.get("d") or {}
        slug = d.get("slug") or os.path.basename(r["path"])[:-3]
        if slug in want and d.get("folder") == "raw" and r["path"].endswith(".md"):
            recs[slug] = r
    w = []
    w.append(f"# Stage 4 packet: {unit}, {len(want)} new slug(s)\n")
    for slug in sorted(want):
        r = recs.get(slug)
        if not r:
            w.append(f"## {slug}\n(not found in the index)\n")
            continue
        fm = r.get("fm") or {}
        w.append(f"## {slug}\npath: {r['path']}\ntitle: {fm.get('title', '')}\n"
                 f"published: {fm.get('published', '')}  type: {fm.get('type', '')}  "
                 f"topics: {', '.join(map(str, fm.get('topics') or []))}\n"
                 f"hub_line: {fm.get('hub_line', '')}\n\n{_body(r['path'])}\n")
    led = os.path.join(REPORTS, unit, "ledger.csv")
    w.append("# Ledger: row_id | status | movement | published | name | sources cited (newest first)\n")
    if os.path.isfile(led):
        for row in csv.DictReader(io.open(led, encoding="utf-8", newline="")):
            if vault_lib.blank_csv_row(row):
                continue
            src = [x for x in (row.get("sources") or "").replace(";", "|").split("|") if x.strip()]
            w.append(" | ".join([*(row.get(k, "") or "" for k in
                                   ("row_id", "status", "movement", "published", "name")),
                                 f"{len(src)}: {src[0] if src else '-'}"]))
    gaps = os.path.join(REPORTS, unit, "gaps.csv")
    w.append("\n# Gaps: row_id | name | what would settle it\n")
    if os.path.isfile(gaps):
        for row in csv.DictReader(io.open(gaps, encoding="utf-8", newline="")):
            if vault_lib.blank_csv_row(row):
                continue
            w.append(" | ".join(row.get(k, "") or "" for k in ("row_id", "name", "what_would_settle_it")))
    io.open(out, "w", encoding="utf-8", newline="\n").write("\n".join(w) + "\n")
    return len(want)


def main():
    sys.stdout.reconfigure(newline="\n")  # --slugs is piped; a Windows \r breaks slugs and paths
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--slugs", metavar="UNIT")
    ap.add_argument("--mark", nargs="+", metavar=("UNIT", "SLUG"),
                    help="record slugs as considered; every slug the ledger cites is recorded too")
    ap.add_argument("--seed", metavar="UNIT",
                    help="mark every source the unit currently holds as considered — what "
                         "initialisation owes, because it has already read the base")
    ap.add_argument("--sections", metavar="UNIT",
                    help=f"status sub-sections owed a whole re-read (past {REREAD_AFTER} news sources "
                         f"and {REREAD_GAP} days since the unit's last whole read)")
    ap.add_argument("--sections-read", metavar="UNIT",
                    help="stamp today as the unit's last sub-section re-read")
    ap.add_argument("--packet", metavar="UNIT", help="write stage 4's reading for a unit to --out")
    ap.add_argument("--out", metavar="FILE")
    ap.add_argument("--today", default=None)
    a = ap.parse_args()

    if a.mark:
        print(f"{a.mark[0]}: {mark(a.mark[0], a.mark[1:])} slug(s) marked considered")
        return
    if a.seed:
        held = sorted(sources_by_place().get(a.seed, set()))
        print(f"{a.seed}: seeded {mark(a.seed, held)} of {len(held)} held source(s)")
        return
    if a.sections_read:
        day = a.today or __import__("datetime").date.today().isoformat()
        io.open(sections_read_path(a.sections_read), "w", encoding="utf-8", newline="\n").write(day + "\n")
        print(f"{a.sections_read}: sub-sections re-read {day}")
        return
    if a.sections:
        if not status_sections(a.sections):
            print(f"{a.sections}: no status report")
            return
        since, n, owed = sections_owed(a.sections)
        head = f"{a.sections}: {n} news source(s) since the last whole read ({since or 'never'})"
        if not owed:
            print(f"{head}; owed past {REREAD_AFTER} and {REREAD_GAP} days: none")
            return
        print(f"{head}; re-read these {len(owed)} sub-section(s) whole:")
        order = status_sections(a.sections)
        for sec in sorted(owed, key=order.index):
            print(f"  {sec}  {owed[sec]}")
        return
    by_place = sources_by_place()
    done = units()
    if a.packet:
        if not a.out:
            ap.error("--packet needs --out FILE")
        n = packet(a.packet, a.out, by_place)
        print(f"{a.packet}: packet of {n} new slug(s) written to {a.out}")
        return
    if a.slugs:
        left = sorted(unconsidered(a.slugs, by_place))
        print("\n".join(left))
        return

    work, skipped = [], []
    held = held_slugs()
    for u in done:
        n = len(unconsidered(u, by_place, held))
        if n:
            work.append({"unit": u, "unconsidered": n})
    for p, s in sorted(by_place.items()):
        if p not in done and len(s):
            skipped.append({"place": p, "sources": len(s)})

    if a.json:
        print(json.dumps({"work": work, "uninitialised": skipped}, indent=1))
        return
    print(f"initialised units with unconsidered sources: {len(work)}")
    for w in sorted(work, key=lambda w: -w["unconsidered"]):
        print(f"  {w['unit']}  {w['unconsidered']}")
    print(f"uninitialised places holding sources: {len(skipped)}"
          + (" — " + ", ".join(f"{s['place']} {s['sources']}" for s in
                               sorted(skipped, key=lambda s: -s["sources"])[:8]) if skipped else ""))


if __name__ == "__main__":
    main()
