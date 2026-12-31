#!/usr/bin/env python3
r"""study_lib.py — what the maturity-study scripts share: the study's definition, its paths and its files.

`maturity/documentation/maturity-study-method.md` is the procedure. What leaves git, and the one
`facts.jsonl` a cell this module reads: `documentation/git-weight.md` (R173). A ladder as data
read by one entry point: `maturity/documentation/ladders-as-data.md` (R172). A study states its typology,
aspects and ladders in prose, in `maturity/{id}/maturity-study-{id}.md`; **what a script has to
count against is stated once more as data, in `maturity/{id}/study.json`**, and nowhere else:
subjects, the term list, the sub-indicators, the classes, each aspect with its role and closed
values, the cap rule and the flags. The ladder and the norm stay in the study file, and
`study-render.py` lifts them from there, so neither is written twice.

**A value is checked against the closed list, never interpreted.** An aspect declares `values`
(literals), `facets` (a `facet:value` pair per fact, one closed list per facet) or `pattern`. A
`multi` aspect holds several values joined by `;`. `values` may be a dict keyed by sub-indicator
where the two ladders use different words.

Paths resolve through `realpath`, so they are the same from the repo root and from
`scripts/.workroot/`, where the scripts that read `raw/` have to run.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.realpath(__file__))
CORPUS = os.path.dirname(HERE)
COUNTRIES_CSV = os.path.join(CORPUS, "lookups", "countries.csv")

STAGES = {1: "Absent", 2: "Nascent", 3: "Established", 4: "Operating", 5: "Mature"}
UNPLACED, NO_EVIDENCE = "unplaced", "no evidence"
NOT_STAGED = (UNPLACED, NO_EVIDENCE)

EVIDENCE_FIELDS = ["row_id", "iso3", "sub_indicator", "aspect", "value", "fact", "as_of",
                   "date_precision", "system", "class", "source_slug", "url"]
PROFILE_FIELDS = ["iso3", "sub_indicator", "aspect", "role", "value", "as_of", "sources",
                  "others", "gap"]
SYSTEMS_FIELDS = ["iso3", "system", "country_label", "class", "platform", "owner", "tiers",
                  "sources"]
READLIST_FIELDS = ["n", "slice", "pass", "tier", "iso3", "kind", "slug", "read", "path", "url", "title", "published", "places",
                   "why", "terms", "hits", "words"]
STAGED_FIELDS = ["file", "url", "iso3", "sub_indicator", "aspect", "title", "published"]
# What arrived after the study, and what reading it came to (`study-update.py`).
ARRIVAL_FIELDS = ["iso3", "n", "slug", "listed", "outcome", "closed"]
RETURNED_FIELDS = STAGED_FIELDS + ["outcome", "slug", "reason"]
PRECISIONS = ("day", "month", "year")
AS_OF = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

# A coverage fact older than this still places a country (method §3 rule 8); it is also what
# makes the aspect a gap to search for (§5).
COVERAGE_WINDOW_MONTHS = 36


class StudyError(Exception):
    """The study's own files are wrong: a missing key, an unknown aspect. Not a finding."""


# --------------------------------------------------------------------------- #
# The study
# --------------------------------------------------------------------------- #

def study_dir(study_id: str, root: str | None = None) -> str:
    return os.path.join(root or CORPUS, "maturity", study_id)


def out_dir(study_id: str, root: str | None = None) -> str:
    return os.path.join(root or CORPUS, "outputs", "maturity", study_id)


def load(study_id: str, root: str | None = None) -> dict:
    """`study.json`, checked for the keys every script reads."""
    path = os.path.join(study_dir(study_id, root), "study.json")
    try:
        with open(path, encoding="utf-8") as fh:
            study = json.load(fh)
    except OSError as e:
        raise StudyError(f"no study definition at {path}") from e
    for key in ("id", "subjects", "terms", "sub_indicators", "classes", "aspects", "flags"):
        if key not in study:
            raise StudyError(f"{path} has no `{key}`")
    if study["id"] != study_id:
        raise StudyError(f"{path} says id `{study['id']}`, asked for `{study_id}`")
    for a in study["aspects"]:
        if a.get("role") not in ("coverage", "qualifier"):
            raise StudyError(f"aspect `{a.get('key')}` has no role of coverage or qualifier")
        if not any(k in a for k in ("values", "facets", "pattern")):
            raise StudyError(f"aspect `{a['key']}` declares no values, facets or pattern")
    return study


def excluded(study: dict) -> set[str]:
    """Slugs the study has ruled out as evidence. Their rows are kept and never counted."""
    return {e["slug"] for e in study.get("exclude_sources", ())}


def reference_held() -> tuple[set[str], dict[str, str]]:
    """`({slug}, {slug: url})` for the reference series a study may cite as a source.

    A measure's reference figures are data in `reference/measures.csv`, not records in
    `raw/`, so a fact carried from one has no slug there. It is cited as
    `ref:{dataset}@{release}`, the form `maturity-assess.py` gives the frame, and its address
    is the dataset's in `maturity-render.py` → `DATASETS`, which is the one place it is kept."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("maturity_render", os.path.join(HERE, "maturity-render.py"))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:  # noqa: BLE001 - whatever stops the table being read stops the carry
        raise StudyError(f"maturity-render.py's DATASETS cannot be read ({e})") from e
    urls = {}
    for r in read_csv(os.path.join(CORPUS, "reference", "measures.csv")):
        url = mod.DATASETS.get(r["dataset"], ("", ""))[1]
        if url:
            urls[f"ref:{r['dataset']}@{r['release']}"] = url
    return set(urls), urls


def subs(study: dict) -> dict[str, dict]:
    return {s["key"]: s for s in study["sub_indicators"]}


def aspects(study: dict) -> dict[str, dict]:
    return {a["key"]: a for a in study["aspects"]}


def mint(subject: str, text: str) -> str:
    """`adding-an-indicator.md` §2: the id is the subject, `--`, and the slug of the full text."""
    return subject + "--" + re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def value_problem(aspect: dict, sub: str, value: str) -> str:
    """Why `value` is outside the aspect's closed list, or an empty string."""
    value = (value or "").strip()
    if not value:
        return "empty value"
    parts = [p.strip() for p in value.split(";")] if aspect.get("multi") or "facets" in aspect \
        else [value]
    if "facets" in aspect:
        for p in parts:
            facet, _, v = p.partition(":")
            if v not in aspect["facets"].get(facet, ()):
                return f"`{p}` is not one of the facets {sorted(aspect['facets'])} with a listed value"
        return ""
    if "pattern" in aspect:
        bad = [p for p in parts if not re.fullmatch(aspect["pattern"], p)]
        return f"`{bad[0]}` does not match {aspect['pattern']}" if bad else ""
    allowed = aspect["values"]
    if isinstance(allowed, dict):
        allowed = allowed.get(sub, ())
    bad = [p for p in parts if p not in allowed]
    return f"`{bad[0]}` is not one of {list(allowed)}" if bad else ""


# --------------------------------------------------------------------------- #
# Countries
# --------------------------------------------------------------------------- #

# What a document calls a country is not always what `countries.csv` does, and one name sits
# inside another. Both were found by drafters handed the wrong country's passages: Sudan's
# list carried paragraphs about South Sudan, and "DR Congo" matched almost nothing a document
# writes. `NOT_AFTER` and `NOT_BEFORE` are the words that make a match somebody else's.
ALIASES = {
    "COD": ["Democratic Republic of the Congo", "Democratic Republic of Congo", "DRC", "RDC",
            "République démocratique du Congo", "Congo-Kinshasa"],
    "COG": ["Republic of the Congo", "Republic of Congo", "République du Congo",
            "Congo-Brazzaville"],
    "CIV": ["Ivory Coast"],
    "CPV": ["Cabo Verde"],
    "SWZ": ["Swaziland"],
    "STP": ["São Tomé", "Sao Tome"],
    "CAF": ["République centrafricaine", "Centrafrique"],
    "GMB": ["The Gambia"],
}
NOT_AFTER = {
    "SDN": ["South ", "Southern "],
    "GIN": ["Equatorial ", "New "],
    "COG": ["DR ", "Democratic ", "Democratic Republic of the ", "Democratic Republic of ",
            "democratique du "],
}
NOT_BEFORE = {
    "GIN": ["-Bissau", " Bissau"],
    "NER": [" Delta", " State", " River"],
    "COG": ["-Kinshasa"],
}


def name_regex(iso: str, country: dict) -> re.Pattern:
    """The country named as a word, under any of its names, on folded text.

    An all-capitals alias (`DRC`) is matched as written; the rest ignore case."""
    alts = []
    for name in [country["name"]] + ALIASES.get(iso, []):
        f = re.escape(fold(name))
        alts.append(f if name.isupper() else f"(?i:{f})")
    behind = "".join(f"(?<!{re.escape(fold(w))})" for w in NOT_AFTER.get(iso, []))
    ahead = "".join(f"(?!{re.escape(fold(w))})" for w in NOT_BEFORE.get(iso, []))
    return re.compile(r"(?<![A-Za-z])" + behind + "(?:" + "|".join(alts) + ")"
                      + ahead + r"(?![A-Za-z])")


def countries(path: str = COUNTRIES_CSV) -> dict[str, dict]:
    """iso3 -> {name, regions}. The 54: every row of `countries.csv` that is not an `X` group.

    `regions` is what a regional or continental document carries in `places:` when it covers
    the country: its own region, Africa, and Sub-Saharan Africa outside North Africa."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            iso, region = r["iso-3"].strip(), r["Region"].strip()
            if iso.startswith("X"):
                continue
            regions = {region, "XAF"} | ({"XSS"} if region != "XNA" else set())
            out[iso] = {"name": r["country-name"].strip(), "regions": regions}
    return out


# --------------------------------------------------------------------------- #
# Text and dates
# --------------------------------------------------------------------------- #

def fold(text: str) -> str:
    """Accents and typographic apostrophes flattened, case kept: `Système` -> `Systeme`.

    Some captured bodies arrive with their accents already lost, so a term is matched on the
    folded form of both sides or it misses exactly those."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'").replace("‘", "'"))
    return "".join(c for c in text if not unicodedata.combining(c))


def term_regex(terms: list[str]) -> re.Pattern:
    """One alternation over the term list, on folded text.

    **A short all-capitals term is matched as written**: `SIS`, `EMR` and `EHR` are words, or
    parts of words, in three working languages once case is ignored. Everything else is
    case-insensitive. All are bounded so `HMIS` does not fire inside another token."""
    alts = []
    for t in terms:
        f = re.escape(fold(t.strip()))
        if not f:
            continue
        alts.append(f if (t.isupper() and len(t) <= 6) else f"(?i:{f})")
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(alts) + r")(?![A-Za-z0-9])")


def parse_as_of(s: str) -> dt.date | None:
    """`2024`, `2024-06` or `2024-06-30` as the last day it could mean, else None."""
    s = (s or "").strip()
    if not AS_OF.match(s):
        return None
    y, m, d = (s.split("-") + [None, None])[:3]
    try:
        if d:
            return dt.date(int(y), int(m), int(d))
        if m:
            nxt = dt.date(int(y) + (int(m) == 12), int(m) % 12 + 1, 1)
            return nxt - dt.timedelta(days=1)
        return dt.date(int(y), 12, 31)
    except ValueError:
        return None


def months_back(day: dt.date, months: int) -> dt.date:
    y, m = divmod(day.year * 12 + day.month - 1 - months, 12)
    return dt.date(y, m + 1, min(day.day, 28))


# --------------------------------------------------------------------------- #
# Page sentences (housekeeping 72)
# --------------------------------------------------------------------------- #
# A page describes the country, never its own evidence or method: an old fact carries its
# date in the sentence, not a tag about the window, and an empty aspect names a part of the
# nearest fact rather than pointing back at an earlier sentence.

_MONTHS = ("January February March April May June July August September October November December").split()
_LOWER = {"the", "a", "an", "this", "these", "that", "those", "its", "their", "some", "all", "over",
          "more", "about", "each", "every", "most", "several", "both", "no", "one", "two", "three"}


def dated(sentence: str, as_of: str) -> str:
    """`sentence` with its date in it: *In 2021 the agency …*. Left alone if it already names the year."""
    year = as_of[:4]
    if not year.isdigit() or year in sentence:
        return sentence
    when = year
    if len(as_of) >= 7 and as_of[5:7].isdigit() and 1 <= int(as_of[5:7]) <= 12:
        when = f"{_MONTHS[int(as_of[5:7]) - 1]} {year}"
    first = sentence.split(" ", 1)[0]
    if first.lower() in _LOWER and first[:1].isupper() and first[1:].islower() or first in ("A", "An"):
        sentence = sentence[:1].lower() + sentence[1:]
    return f"In {when} {sentence}"


def part(fact: str) -> str:
    """The first sentence of a cleaned fact (parts joined by `; `), for an empty aspect that
    restates the nearest fact already given whole on the page."""
    return fact.split("; ", 1)[0]


# --------------------------------------------------------------------------- #
# Files
# --------------------------------------------------------------------------- #

def read_csv(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def write_csv(path: str, fields: list[str], rows: list[dict]) -> None:
    """LF line endings always: a CSV rewritten with the platform's is a diff of every line."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# --------------------------------------------------------------------------- #
# A cell's facts: one `facts.jsonl`, and an inbox of part files (R173, housekeeping 91)
# --------------------------------------------------------------------------- #
# A drafter, a carry or a fan writes one document's facts as `evidence/{ISO3}/facts/{n}.json`,
# `n` its number in the reading list, as it always has. `study-profile.py --merge` takes them into
# `evidence.csv` and then folds them into `evidence/{ISO3}/facts.jsonl`, one line a document,
# `{"n": ..., "slug": ..., "facts": [...], ...}`, and deletes the part files: 148,373 files became
# one a cell. A part file not yet folded wins over its folded line, so a re-read is never lost.

FACTS_JSONL = "facts.jsonl"


def _num(n) -> str:
    return str(n).lstrip("0") or "0"


def folded_facts(edir: str) -> dict[str, dict]:
    """`{n: document}` from a cell's `facts.jsonl`; empty when there is none."""
    out: dict[str, dict] = {}
    try:
        with open(os.path.join(edir, FACTS_JSONL), encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    doc = json.loads(line)
                    out[_num(doc.pop("n"))] = doc
    except OSError:
        pass
    return out


def facts_parts(edir: str) -> dict[str, dict]:
    """`{n: document}`: every document's facts the cell holds, folded or still a part file. A part
    file that is not UTF-8 JSON raises `ValueError`, naming it."""
    out = folded_facts(edir)
    folder = os.path.join(edir, "facts")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
        if name.endswith(".json"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as fh:
                    out[_num(name[:-5])] = json.load(fh)
            except (OSError, ValueError) as e:
                raise ValueError(f"facts/{name}: not readable UTF-8 JSON ({e})") from e
    return out


def has_facts(edir: str, n) -> bool:
    """Whether document `n` of the cell's reading list has been answered, folded or not."""
    return (os.path.exists(os.path.join(edir, "facts", f"{n}.json"))
            or _num(n) in folded_facts(edir))


def part_taken(path: str) -> bool:
    """Whether the document a part-file path names is already answered: a writer's test before it
    writes `evidence/{ISO3}/facts/{n}.json`, folded or not."""
    return has_facts(os.path.dirname(os.path.dirname(path)), os.path.basename(path)[:-5])


def answered(edir: str) -> set[str]:
    """The document numbers the cell holds facts for, folded or not."""
    folder = os.path.join(edir, "facts")
    parts = {_num(f[:-5]) for f in os.listdir(folder) if f.endswith(".json")} if os.path.isdir(folder) else set()
    return parts | set(folded_facts(edir))


def write_folded(edir: str, docs: dict[str, dict]) -> None:
    """Write `facts.jsonl` from `{n: document}`, in document order, LF, one line a document."""
    path = os.path.join(edir, FACTS_JSONL)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for n in sorted(docs, key=lambda k: (len(k), k)):
            fh.write(json.dumps({"n": int(n) if n.isdigit() else n, **docs[n]}, ensure_ascii=False) + "\n")


def put_facts(edir: str, n, doc: dict) -> None:
    """Replace document `n`'s facts where they live: its part file if one is waiting, else its line."""
    part = os.path.join(edir, "facts", f"{n}.json")
    if os.path.exists(part):
        with open(part, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        return
    docs = folded_facts(edir)
    docs[_num(n)] = doc
    write_folded(edir, docs)


def fold_facts(edir: str) -> int:
    """Fold the cell's part files into `facts.jsonl` and delete them; the number folded."""
    folder = os.path.join(edir, "facts")
    if not os.path.isdir(folder):
        return 0
    docs = facts_parts(edir)
    names = [f for f in os.listdir(folder) if f.endswith(".json")]
    if not names:
        return 0
    write_folded(edir, docs)
    for f in names:
        os.remove(os.path.join(folder, f))
    if not os.listdir(folder):
        os.rmdir(folder)
    return len(names)


LADDER_NOTE = re.compile(r"counted from the four questions by ", re.I)


def held_cells(path: str) -> dict[str, dict]:
    """sub-indicator -> the cell `stage.json` holds."""
    try:
        with open(path, encoding="utf-8") as fh:
            return {c.get("sub_indicator"): c for c in json.load(fh).get("cells", [])}
    except (OSError, ValueError, AttributeError):
        return {}


def by_hand(cell: dict | None) -> bool:
    """A cell a reader staged: it carries a note, and not a ladder's own."""
    note = ((cell or {}).get("note") or "").strip()
    return bool(note) and not LADDER_NOTE.search(note)


def counted_at(path: str, as_at: dt.date, sub: str | None = None) -> dt.date:
    """The date a ladder counts a country at: the study's as-at, or the cell's own where
    `study-update.py log` stamped a later one. Counted at the study's, a rerun drops the facts
    a night's arrivals added and restages the country back (14 cells did on 2026-10-18)."""
    held = held_cells(path)
    cell = held.get(sub) if sub else next(iter(held.values()), None)
    own = parse_as_of((cell or {}).get("as_at") or "")
    return max(own, as_at) if own else as_at


STAGE_FIVE = os.path.join("lookups", "maturity-stage-5.csv")


def stage_five(study_id: str) -> dict | None:
    """The study's row in `lookups/maturity-stage-5.csv` where it has taken the new stage 5
    question *(R210)*, or None: not adopted, or its old question stood."""
    root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))  # the workroot's lookups are OSINT's
    rows = [r for r in read_csv(os.path.join(root, STAGE_FIVE)) if r["study"] == study_id]
    return rows[0] if rows and rows[0]["adopted"] and rows[0]["test"] != "stands" else None


def five_gap(criterion: str) -> str:
    """What a cell at 4 has not shown: the stage 5 question's first sentence, said as missing."""
    first = criterion.split(". ")[0].rstrip(".")
    if first.startswith("An official or independent report shows "):
        return "No official or independent report found shows " + first.split(" shows ", 1)[1] + "."
    if first[1:2].islower() and not first.startswith("African"):
        first = first[0].lower() + first[1:]
    return f"No source found shows that {first}."


def judged_five(path: str, cells: list[dict]) -> list[dict]:
    """**A ladder never counts a cell to 5 in a study on the stage 5 standard** *(R210)*: 5 is
    judged from two sources and a blind second reader, and stands in `stage.json` as a hand stage.
    A count of 4 or 5 is written as 4, with the new question as its gap."""
    parts = os.path.normpath(os.path.abspath(path)).split(os.sep)
    row = stage_five(parts[-4]) if len(parts) > 4 else None
    if not row:
        return cells
    return [{**c, "stage": "4", "gaps": five_gap(row["criterion"])}
            if str(c.get("stage")) in ("4", "5") else c for c in cells]


def write_stage(path: str, iso: str, cells: list[dict]) -> None:
    """A ladder's `stage.json`. A cell's `as_at` is carried over from the file it replaces:
    `study-update.py log` stamps it, and a rerun of the ladder is not a reassessment. **A cell
    staged by hand is kept as it stands** (`by_hand`), and named where the count differs; so is
    a logged cell the count leaves at the same stage, whose sources a reassessment chose. A file
    whose cells come out unchanged keeps its bytes."""
    held = held_cells(path)
    out = []
    for c in judged_five(path, cells):
        h = held.get(c.get("sub_indicator"))
        same = h is not None and str(h.get("stage")) == str(c.get("stage"))
        if by_hand(h):
            if not same:
                print(f"study-ladder: {iso} {c.get('sub_indicator')} staged by hand at {h.get('stage')}; "
                      f"counted {c.get('stage')}, left")
            out.append(h)
        elif h and h.get("as_at") and same:
            out.append(h)
        elif h and h.get("as_at") and "as_at" not in c:
            out.append({**c, "as_at": h["as_at"]})
        else:
            out.append(c)
    cells = out
    if held and list(held.values()) == cells:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"iso3": iso, "cells": cells}, ensure_ascii=False, indent=1) + "\n")


def evidence(study_id: str, root: str | None = None) -> dict[str, list[dict]]:
    """iso3 -> the rows of `maturity/{id}/evidence/{ISO3}/evidence.csv`."""
    base = os.path.join(study_dir(study_id, root), "evidence")
    out = {}
    if os.path.isdir(base):
        for iso in sorted(os.listdir(base)):
            rows = read_csv(os.path.join(base, iso, "evidence.csv"))
            if rows:
                out[iso] = rows
    return out


def evidence_problems(study: dict, iso: str, rows: list[dict]) -> list[str]:
    """What is wrong with one country's `evidence.csv`, as it stands on disk."""
    out, seen = [], set()
    sub_keys, asp, classes = subs(study), aspects(study), set(study["classes"])
    for n, r in enumerate(rows, 2):
        where = f"{iso} evidence.csv line {n}"
        rid = (r.get("row_id") or "").strip()
        if not rid.startswith(iso + "-"):
            out.append(f"{where}: row_id `{rid}` does not open `{iso}-`")
        if rid in seen:
            out.append(f"{where}: row_id `{rid}` is used twice")
        seen.add(rid)
        if r.get("iso3") != iso:
            out.append(f"{where}: iso3 `{r.get('iso3')}` in {iso}'s file")
        sub, a = r.get("sub_indicator", ""), r.get("aspect", "")
        if sub not in sub_keys:
            out.append(f"{where}: sub_indicator `{sub}` is not one of {list(sub_keys)}")
        if a not in asp:
            out.append(f"{where}: aspect `{a}` is not one of {list(asp)}")
        else:
            bad = value_problem(asp[a], sub, r.get("value", ""))
            if bad:
                out.append(f"{where}: {a}: {bad}")
        if r.get("class") and r["class"] not in classes:
            out.append(f"{where}: class `{r['class']}` is not in the typology")
        if parse_as_of(r.get("as_of", "")) is None:
            out.append(f"{where}: as_of `{r.get('as_of')}` is not YYYY, YYYY-MM or YYYY-MM-DD")
        if r.get("date_precision") not in PRECISIONS:
            out.append(f"{where}: date_precision `{r.get('date_precision')}` is not one of {PRECISIONS}")
        for col in ("fact", "source_slug", "url"):
            if not (r.get(col) or "").strip():
                out.append(f"{where}: no {col}")
    return out
