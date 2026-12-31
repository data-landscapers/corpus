#!/usr/bin/env python3
r"""lint-study.py — a maturity study's outputs say what its evidence says, in the shape the method sets.

    cd scripts/.workroot
    python scripts/lint-study.py health

`maturity/documentation/maturity-study-method.md` §8. It reads `outputs/maturity/{id}/` and the
evidence under `maturity/{id}/evidence/`, and holds them to what the method promises a reader:

- **A row for every cell.** 54 countries by the study's sub-indicators, each once, no others.
- **A stage or a reason.** `stage` is 1 to 5, `unplaced` or `no evidence`; a cell with no
  stage says what is not established in `gaps`.
- **Every source found.** A staged cell names its evidence rows in `stage_sources`; each is a
  row of that country's `evidence.csv` on that sub-indicator, and every evidence row's
  `source_slug` and `url` is held in `raw/`, or is a reference series in
  `reference/measures.csv`. Stage 1 is a claim like any other: it needs the cited absence.
- **The short summary inside its cap**: one line, 25 words at most, no link.
- **The cap rule applied wherever it fires.** A stage above the cap's line needs the
  governance values the study's `cap` names. Where they are missing the stage is the cap's
  line, `cap` records the rung coverage reached, and the flag is set. A `cap` or the flag
  on a cell the rule does not fire for fails too.
- **The long summaries.** `{ISO3}.md` carries a `## {label}` section per sub-indicator. For
  a staged cell: one paragraph per aspect, in the study's order, each opening with the
  aspect's name in bold and carrying a link; 120 to 250 words across them (no floor under
  `THIN` facts); then the two
  closing lines, ***Also on file*** and ***Not found***. Every link on the page is a
  URL held in `raw/`. A cell with no stage needs only its section and the closing lines.
- **The typology.** `systems.csv` has its columns, real countries and classes in the list.
- **The ids.** Each sub-indicator's id is the row it redraws (`adding-an-indicator.md` §2).
- **The ladder agrees** (housekeeping 73, 104). The study's ladder script gives each country the published stage, counted at the cell's own
  as-at, save the cells `LADDER_HELD` names with the ruling they stand on.

- **The stage 5 gate** (R211), once `lookups/maturity-stage-5.csv` says the study has adopted the
  standard: a stage 5 cell names two evidence rows from two addresses, one of them from a public
  authority, an international agency, a university, an NGO or a think tank, and the second drafter
  put it at 5 too in `agreement.csv`. A press release on an official site passes here; the stager
  judges whether the body speaking runs the thing it describes.

Prose quality is not counted here: `house-style.md` and `AI-speak.md` are a reader's job.

Runs from the workroot, because *held in `raw/`* is read from Corpus's own index.

Exit: 0 clean, 1 a breach, 2 the study or the index cannot be read.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maturity_words  # noqa: E402
import source_kind  # noqa: E402
import status_lib  # noqa: E402
import study_lib   # noqa: E402
import vault_lib   # noqa: E402

SHORT_CAP = 25
LONG_MIN, LONG_MAX = 120, 250
THIN = 3   # a cell holding fewer facts than this may run under LONG_MIN, never padded (housekeeping 65)
CLOSING = maturity_words.CLOSING
MD_LINK = re.compile(r"\[([^\]]*)\]\((?:<[^>]*>|[^)]*)\)")


def assessment_fields(study: dict) -> list[str]:
    return (["iso3", "indicator_id", "as_at", "stage"] + [a["key"] for a in study["aspects"]]
            + ["cap", "flags", "short", "stage_sources", "gaps"])


def _flags(row: dict) -> list[str]:
    return [f.strip() for f in (row.get("flags") or "").split(";") if f.strip()]


def cap_problem(study: dict, row: dict) -> str:
    """Why this row breaks the study's cap rule, or an empty string."""
    cap = study.get("cap")
    if not cap or not row["stage"].isdigit():
        return ""
    held = {v.strip() for v in (row.get(cap["aspect"]) or "").split(";")}
    met = set(cap.get("all", ())) <= held and (not cap.get("any") or bool(set(cap["any"]) & held))
    stage, capped, flagged = int(row["stage"]), (row.get("cap") or "").strip(), cap["flag"] in _flags(row)
    if stage > cap["above"] and not met:
        return (f"stage {stage} without {cap['aspect']} of {' and '.join(cap.get('all', []))} "
                f"and one of {cap.get('any', [])}: the cap holds it at {cap['above']}")
    if capped:
        if not (capped.isdigit() and int(capped) > cap["above"]):
            return f"`cap` is `{capped}`; it records the rung coverage reached, above {cap['above']}"
        if met:
            return f"`cap` is set but {cap['aspect']} meets the rule, so nothing caps it"
        if stage != cap["above"] or not flagged:
            return f"capped from {capped}: the stage is {cap['above']} and the flag `{cap['flag']}` is set"
    elif flagged:
        return f"flagged `{cap['flag']}` with no `cap`: the flag marks a stage the rule lowered"
    return ""


def assessment_problems(study: dict, rows: list[dict], evidence: dict[str, list[dict]],
                        countries: dict, logged: set | None = None) -> list[str]:
    """`logged` is history.csv as (iso3, indicator_id, date): a cell `study-update.py log` reassessed carries
    that day as its as-at, later than the study's (MATURITY-UPDATE.md), and no other cell may differ."""
    out = []
    ids = {s["indicator_id"]: s for s in study["sub_indicators"]}
    asp = study_lib.aspects(study)
    if rows and list(rows[0]) != assessment_fields(study):
        out.append(f"assessment.csv columns are {list(rows[0])}; the study sets {assessment_fields(study)}")
        return out
    seen = {}
    for n, r in enumerate(rows, 2):
        key = (r["iso3"], r["indicator_id"])
        if key in seen:
            out.append(f"line {n}: {key[0]} {key[1]} is also on line {seen[key]}")
        seen[key] = n
        if r["iso3"] not in countries or r["indicator_id"] not in ids:
            out.append(f"line {n}: {key[0]} {key[1]} is not a cell of this study")
    for iso in sorted(countries):
        for iid in ids:
            if (iso, iid) not in seen:
                out.append(f"{iso} {iid}: no row")
    as_ats = {r["as_at"] for r in rows}
    if len(as_ats) > 1:
        base = min(as_ats)
        stray = sorted(f"{r['iso3']} {r['as_at']}" for r in rows if r["as_at"] != base
                       and (r["iso3"], r["indicator_id"], r["as_at"]) not in (logged or set()))
        if stray:
            out.append(f"more than one as-at, and no logged reassessment behind: {stray[:8]}")

    for n, r in enumerate(rows, 2):
        if r["indicator_id"] not in ids:
            continue
        sub = ids[r["indicator_id"]]["key"]
        where = f"line {n} ({r['iso3']} {sub})"
        stage = r["stage"].strip()
        staged = stage.isdigit() and int(stage) in study_lib.STAGES
        if not staged and stage not in study_lib.NOT_STAGED:
            out.append(f"{where}: stage `{stage}` is not 1 to 5, `unplaced` or `no evidence`")
            continue
        if not staged and not r["gaps"].strip():
            out.append(f"{where}: {stage} with no reason in `gaps`")
        for a in study["aspects"]:
            v = r[a["key"]].strip()
            bad = study_lib.value_problem(asp[a["key"]], sub, v) if v else ""
            if bad:
                out.append(f"{where}: {a['key']}: {bad}")
        for f in _flags(r):
            if f not in study["flags"]:
                out.append(f"{where}: flag `{f}` is not one of {study['flags']}")
        short = r["short"].strip()
        if not short:
            out.append(f"{where}: no short summary")
        elif "\n" in short or "](" in short or "http" in short:
            out.append(f"{where}: the short summary is one line with no link")
        elif len(short.split()) > SHORT_CAP:
            out.append(f"{where}: short summary is {len(short.split())} words; the cap is {SHORT_CAP}")
        mine = {e["row_id"] for e in evidence.get(r["iso3"], [])
                if e["sub_indicator"] == sub and e["source_slug"] not in study_lib.excluded(study)}
        named = [s.strip() for s in r["stage_sources"].split(";") if s.strip()]
        if staged and not named:
            out.append(f"{where}: stage {stage} with no `stage_sources`")
        for rid in named:
            if rid not in mine:
                out.append(f"{where}: stage_sources names `{rid}`, not a {sub} row of "
                           f"{r['iso3']}'s evidence.csv, or one from an excluded source")
        bad = cap_problem(study, r)
        if bad:
            out.append(f"{where}: {bad}")
    return out


def held_problems(evidence: dict[str, list[dict]], slugs: set[str], urls: set[str]) -> list[str]:
    out = []
    for iso, rows in evidence.items():
        for e in rows:
            if e["source_slug"] not in slugs:
                out.append(f"{iso} {e['row_id']}: source `{e['source_slug']}` is not held in raw/")
            if vault_lib.normalise_url(e["url"]) not in urls:
                out.append(f"{iso} {e['row_id']}: url {e['url']} is not a held record's")
    return out


def _words(text: str) -> int:
    return len(MD_LINK.sub(r"\1", text).replace("*", " ").split())


def long_problems(study: dict, iso: str, text: str, staged: dict[str, bool],
                  urls: set[str], facts: dict[str, int] | None = None) -> list[str]:
    """`staged` is sub-indicator key -> whether the cell carries a stage; `facts` the evidence
    rows each holds. **A thin cell may run short** *(housekeeping 65, 2026-11-13)*: under `THIN`
    facts, 120 words could only be reached by narrating the evidence or repeating it, which the
    writer brief forbids, so the floor is waived and the ceiling stands."""
    out = []
    for url in sorted(status_lib.links(text)):
        if vault_lib.normalise_url(url) not in urls:
            out.append(f"{iso}.md: links {url}, which is not a held record's URL")
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    sections = {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}
    for sub in study["sub_indicators"]:
        where = f"{iso}.md {sub['label']}"
        if sub["label"] not in sections:
            out.append(f"{where}: no `## {sub['label']}` section")
            continue
        paras = status_lib.paragraphs(sections[sub["label"]])
        for line in CLOSING:
            if not any(p.startswith(line) for p in paras):
                out.append(f"{where}: no closing line {line}")
        if not staged.get(sub["key"]):
            continue
        body = [p for p in paras if not p.startswith(CLOSING)]
        names = [a["name"] for a in study["aspects"]]
        opens = [next((n for n in names if p.startswith(f"**{n}")), None) for p in body]
        if opens != names:
            out.append(f"{where}: paragraphs open {opens}; the study's order is {names}")
            continue
        for name, p in zip(names, body):
            if not status_lib.links(p):
                out.append(f"{where}: the paragraph on {name} carries no link")
        n = sum(_words(p) for p in body)
        floor = 0 if (facts or {}).get(sub["key"], THIN) < THIN else LONG_MIN
        if not floor <= n <= LONG_MAX:
            out.append(f"{where}: {n} words; the long summary is {LONG_MIN} to {LONG_MAX}")
    return out


def systems_problems(study: dict, rows: list[dict], countries: dict) -> list[str]:
    if not rows:
        return ["systems.csv is missing or empty"]
    if list(rows[0]) != study_lib.SYSTEMS_FIELDS:
        return [f"systems.csv columns are {list(rows[0])}; the method sets {study_lib.SYSTEMS_FIELDS}"]
    out = []
    for n, r in enumerate(rows, 2):
        if r["iso3"] not in countries:
            out.append(f"systems.csv line {n}: `{r['iso3']}` is not a country")
        if r["class"] and r["class"] not in study["classes"]:
            out.append(f"systems.csv line {n}: class `{r['class']}` is not in the typology")
        if not r["system"].strip():
            out.append(f"systems.csv line {n}: no system named")
    return out


# Cells whose published stage stands on a ruling the ladder script does not count, or waits on
# one (housekeeping 73). A held cell the script now agrees with fails as stale: strike it here.
LADDER_HELD = {
    ("revenuecollection", "BEN"): "R210: judged 5 on 77% of tax revenue; the count wants one row naming customs",
    ("revenuecollection", "MAR"): "R210: judged 5 on 91.4% of tax revenue, with customs payable online (MAR-018)",
    ("revenuecollection", "MRT"): "message 136: separate sources add up, taxes in MRT-012 and customs in MRT-013",
    ("civilregister", "CPV"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("digitalskills", "NGA"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("domesticfinancing", "ZAF"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("metsatellite", "CIV"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("taxadmin", "SLE"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("businesspayments", "ETH"): "R210, 31 December 2026: the blind second reader puts it at 4; the count reads a figure, not whether it passes",
    ("g2ppayments", "LBY"): "Bill, message 199: a stage 4 resting on salaries needs a social protection register in service; LBY's is at 2",
    ("civilserviceskills", "CMR"): "Bill, message 32: a programme open to all civil servants reaches across government",
    ("educationexchange", "SEN"): "Bill, message 68: SEN unplaced",
    ("disabilityaccess", "BEN"): "Bill, message 144: a service delivered counts; staged 2 stands",
    ("disabilityaccess", "CPV"): "Bill, message 144: a service delivered counts; staged 2 stands",
    ("disabilityaccess", "LSO"): "Bill, message 144: a service delivered counts; staged 2 stands",
    ("disabilityaccess", "SWZ"): "Bill, message 144: a service delivered counts; staged 2 stands",
    ("disabilityaccess", "TUN"): "Bill, message 144: a service delivered counts; staged 2 stands",
    ("revenuecollection", "NAM"): "Bill, message 136: separate sources add up; a main-taxes row also shows some taxes paid electronically",
    ("aistrategy", "ERI"): "stage 1 needs a source saying none is being written; the one row says only there is none",
    ("aistrategy", "GNB"): "stage 1 needs a source saying none is being written; the one row says only there is none",
    ("aistrategy", "MLI"): "stage 1 needs a source saying none is being written; the one row says only there is none",
    ("cloudstrategy", "MWI"): "stage 1 needs a source saying none is being written; the one row says only that none is enacted",
    ("publicconsultation", "CAF"): "a workshop of officials, donors and consultants does not reach stage 2",
    ("datagovernance", "MAR"): "lowered on age, 2026-10-28 (MATURITY-UPDATE step 3)",
    ("interoperability", "BDI"): "a notice seeking a consultant, no drafting begun, is not a framework being written",
    ("interoperability", "BEN"): "Bill, message 50: the agency's conditions for connecting answer question 3",
    ("interoperabilitylaw", "GIN"): "a law for one sector places nothing (rebuild of 2026-11-10)",
    ("interoperabilitylaw", "MUS"): "a law for one sector places nothing (rebuild of 2026-11-10)",
    ("paymentslaw", "SOM"): "message 35: a provider licensing regime answers question 3",
    ("refugees", "LSO"): "Bill, 2026-12-14, when in doubt go low: the refugee ID-card freeze in force since July 2025 holds Lesotho at 1",
}


def judged(sid: str, got: str, pub: str) -> bool:
    """A study on the stage 5 standard counts to 4 and judges 5 *(R210)*: 4 and 5 agree here, and
    `gate_problems` holds the 5."""
    return {got, pub} <= {"4", "5"} and study_lib.stage_five(sid) is not None


def own_ladder_problems(sid: str, path: str, rows: list[dict]) -> list[str]:
    """The same check for a study whose script counts on its own, one cell a country, through
    `correct(rows, fixes)` and `stage(rows, as_at)` (housekeeping 103: four access to
    information cells had drifted from it unseen). A script of another shape is not checked."""
    import datetime as dt
    import importlib.util
    import inspect
    spec = importlib.util.spec_from_file_location("ladder_" + sid, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn, fix = getattr(mod, "stage", None), getattr(mod, "correct", None)
    if not (fn and fix) or len(inspect.signature(fn).parameters) != 2:
        return []
    dates = [r["as_at"] for r in rows if r.get("as_at")]
    if not dates:
        return []
    as_at = dt.date.fromisoformat(min(dates))
    here = study_lib.study_dir(sid)
    fixes = study_lib.read_csv(os.path.join(here, "corrections.csv"))
    out = []
    for iso in sorted(study_lib.countries()):
        ev, _ = fix(study_lib.read_csv(os.path.join(here, "evidence", iso, "evidence.csv")),
                    [f for f in fixes if f["iso3"] == iso])
        sp = os.path.join(here, "evidence", iso, "stage.json")
        cells = study_lib.held_cells(sp)
        if len(cells) != 1:
            continue
        cell = next(iter(cells.values()))
        got = str(fn(ev, study_lib.counted_at(sp, as_at))["stage"])
        pub = str(cell.get("stage", "(none)"))
        held = LADDER_HELD.get((sid, iso))
        if judged(sid, got, pub):
            continue
        if got != pub and not held:
            out.append(f"{iso}: the ladder counts {got}, the page says {pub}")
        elif got == pub and held:
            out.append(f"{iso}: held in LADDER_HELD ({held}) but the ladder now agrees; strike it")
    return out


def ladder_problems(sid: str, study: dict, rows: list[dict]) -> list[str]:
    """**The ladder agrees with the page** (housekeeping 73): where the study's ladder counts by
    `study_first_ladder` (its `study.json` → `ladder` names `first`, or an `own` script calls it), its stage for each country, counted at the cell's own as-at, is the
    published one. A disagreement means a row valued against its fact, a rule the script lacks or
    a published cell that is wrong, and a full ladder run would silently move it."""
    import datetime as dt
    import importlib.util
    import study_first_ladder as sfl
    block = study.get("ladder") or {}
    if block.get("counter") == "first":
        sub, gaps, empty, unplaced, stager = (block["sub"], block["gaps"], block["empty"],
                                              block["unplaced"], sfl.stage)
    elif block.get("counter") == "own":
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"study-ladder-{sid}.py")
        try:
            src = open(path, encoding="utf-8").read()
        except OSError:
            return []
        if "study_first_ladder" not in src:
            return own_ladder_problems(sid, path, rows)
        spec = importlib.util.spec_from_file_location("ladder_" + sid, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        stager = getattr(mod, "stage", None) if "stager=stage" in src else sfl.stage
        sub, gaps, empty, unplaced = mod.SUB, mod.GAPS, mod.EMPTY, mod.UNPLACED
    else:
        return []
    dates = [r["as_at"] for r in rows if r.get("as_at")]
    if not dates:
        return []
    as_at = dt.date.fromisoformat(min(dates))   # the study's own; a logged cell carries a later one
    here = study_lib.study_dir(sid)
    fixes = study_lib.read_csv(os.path.join(here, "corrections.csv"))
    out = []
    for iso in sorted(study_lib.countries()):
        ev, _ = sfl.correct(study_lib.read_csv(os.path.join(here, "evidence", iso, "evidence.csv")),
                            [f for f in fixes if f["iso3"] == iso])
        sp = os.path.join(here, "evidence", iso, "stage.json")
        cell = study_lib.held_cells(sp).get(sub)
        at = study_lib.counted_at(sp, as_at, sub)
        got = str(stager(study, sfl.carried(ev, cell), at, gaps, empty, unplaced)["stage"])
        pub = str((cell or {}).get("stage", "(none)"))
        held = LADDER_HELD.get((sid, iso))
        if judged(sid, got, pub):
            continue
        if got != pub and not held:
            out.append(f"{iso} at {at}: the ladder counts {got}, the page says {pub}")
        elif got == pub and held:
            out.append(f"{iso}: held in LADDER_HELD ({held}) but the ladder now agrees; strike it")
    return out


STANDARD = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "lookups", "maturity-stage-5.csv")
WEIGHTY = {"government", "igo", "academic", "ngo", "thinktank"}   # kinds in `publications.csv`


def gate_problem(row: dict, evidence: list[dict]) -> str:
    """Why a stage 5 cell's sources do not carry it, or an empty string."""
    at = {r["row_id"]: r["url"] for r in evidence}
    urls = {at[i] for i in (s.strip() for s in row["stage_sources"].split(";")) if i in at}
    if len(urls) < 2:
        return "one source"
    if not any(source_kind.publisher_kind(source_kind.split(u)[0]) in WEIGHTY for u in urls):
        return "no official or independent source"
    return ""


def gate_problems(sid: str, rows: list[dict], evidence: dict[str, list[dict]]) -> list[str]:
    adopted = {r["indicator_id"] for r in study_lib.read_csv(STANDARD) if r["study"] == sid and r["adopted"]}
    second = {(r["iso3"], r["indicator_id"]): r["second_stage"]
              for r in study_lib.read_csv(os.path.join(study_lib.study_dir(sid), "agreement.csv"))}
    out = []
    for r in rows:
        if r["stage"] != "5" or r["indicator_id"] not in adopted:
            continue
        why = gate_problem(r, evidence.get(r["iso3"], []))
        if not why and second.get((r["iso3"], r["indicator_id"])) != "5":
            why = "the second drafter has not put it at 5"
        if why:
            out.append(f"{r['iso3']} {r['indicator_id']}: stage 5 on {why}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="A maturity study's outputs, held to the method.")
    ap.add_argument("study")
    a = ap.parse_args(argv)

    try:
        study = study_lib.load(a.study)
        index = vault_lib.load_index()
    except (study_lib.StudyError, vault_lib.ForeignIndex, vault_lib.EmptyIndex) as e:
        print(f"lint-study: {e}")
        return 2
    raw = [r for r in index if r["d"].get("folder") == "raw" and r["d"].get("ext") == ".md"]
    slugs = {r["d"]["slug"] for r in raw}
    urls = {r["d"]["url_norm"] for r in raw if r["d"].get("url_norm")}
    # A reference series is held as data, not in raw/ (`study_lib.reference_held`).
    try:
        ref_slugs, ref_urls = study_lib.reference_held()
    except study_lib.StudyError as e:
        print(f"lint-study: {e}")
        return 2
    slugs |= ref_slugs
    urls |= {vault_lib.normalise_url(u) for u in ref_urls.values()}

    countries, evidence = study_lib.countries(), study_lib.evidence(a.study)
    out_dir = study_lib.out_dir(a.study)
    rows = study_lib.read_csv(os.path.join(out_dir, "assessment.csv"))
    problems = []
    # A sub-indicator is its row's id; only a study splitting one row into several mints from the
    # text (Bill, 2026-10-19: health clinics' HMIS and EMR are the case).
    split = len(study["sub_indicators"]) > len(study["redraws"])
    for s in study["sub_indicators"]:
        want = study_lib.mint(s["subject"], s["text"]) if split else None
        if split and want != s["indicator_id"]:
            problems.append(f"study.json: `{s['indicator_id']}` is not what its text mints, `{want}`")
        elif not split and s["indicator_id"] not in study["redraws"]:
            problems.append(f"study.json: `{s['indicator_id']}` is not the id of a row it redraws, "
                            f"{study['redraws']}")
    for iso, ev in evidence.items():
        problems += study_lib.evidence_problems(study, iso, ev)
    problems += held_problems(evidence, slugs, urls)
    if not rows:
        problems.append("assessment.csv is missing or empty")
    else:
        logged = {(h["iso3"], h["indicator_id"], h["date"])
                  for h in study_lib.read_csv(os.path.join(out_dir, "history.csv"))}
        problems += assessment_problems(study, rows, evidence, countries, logged)
    ids = {s["indicator_id"]: s["key"] for s in study["sub_indicators"]}
    for iso in sorted(countries):
        try:
            with open(os.path.join(out_dir, iso + ".md"), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            problems.append(f"{iso}.md: no long summaries")
            continue
        staged = {ids[r["indicator_id"]]: r["stage"].strip().isdigit()
                  for r in rows if r["iso3"] == iso and r["indicator_id"] in ids}
        held = {}
        for r in evidence.get(iso, []):
            held[r.get("sub_indicator", "")] = held.get(r.get("sub_indicator", ""), 0) + 1
        problems += long_problems(study, iso, text, staged, urls, held)
    problems += systems_problems(study, study_lib.read_csv(os.path.join(out_dir, "systems.csv")),
                                 countries)
    problems += ladder_problems(a.study, study, rows)
    problems += gate_problems(a.study, rows, evidence)

    for p in problems:
        print(f"lint-study: FAIL - {p}")
    if problems:
        print(f"lint-study: {a.study} - {len(problems)} breach(es).")
        return 1
    print(f"lint-study: ok - {a.study}: {len(rows)} cells, {sum(map(len, evidence.values()))} "
          f"facts, every source found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
