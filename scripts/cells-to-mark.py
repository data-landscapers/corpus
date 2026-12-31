#!/usr/bin/env python3
r"""cells-to-mark.py — twenty maturity cells a week for Bill to mark (R213, first asked for as R187).

    python scripts/cells-to-mark.py            # Mondays: log last week's marks, then write the new page
    python scripts/cells-to-mark.py --now      # the same on any day
    python scripts/cells-to-mark.py --take     # log the marks, leave the page

The page is `corpus-manage/cells-to-mark.md`. In order: cells that reached stage 5 in the past two weeks, stage 5
cells whose sources fail R211's gate, then cells with a figure or date `lint-concordance.py` could not find, or that
a register contradicts (`external-disagree.py`). Within each, the countries readers open most come first, three cells
a country at most. A marked cell never returns while its stage and sources stand.

Bill ticks `right` or `wrong` and may write after `why:`. A mark is a line of `corpus-logs/claim-audit.csv` with
`doc_type` `cell`, `supported` or `overstated`; `claim-audit.py rate` counts it apart. A `wrong` is worked by the
run that logs it: `--take` prints it, and the cell is restaged `--kind ruling`. An unmarked cell may return.
"""
import argparse, collections, csv, datetime as dt, hashlib, importlib.util, os, pathlib, re, sys

ROOT = pathlib.Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT / "scripts"))
_s = importlib.util.spec_from_file_location("lint_study", ROOT / "scripts" / "lint-study.py")
lint = importlib.util.module_from_spec(_s); _s.loader.exec_module(lint)
import study_lib  # noqa: E402

PAGE = ROOT / "corpus-manage" / "cells-to-mark.md"
LOG = ROOT / "corpus-logs" / "claim-audit.csv"
SITE = "https://corpus.data-landscapers.io/maturity/countries/"
N, EACH, NEW_DAYS = 20, 3, 14
CELL = re.compile(r"^## .*?<!-- (\w+) (\S+) (\S+) (\d) -->\n(.*?)(?=^## |\Z)", re.M | re.S)
sys.stdout.reconfigure(encoding="utf-8")


def rows(p):
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cid(iso, ind, stage, sources):
    return hashlib.sha256(f"{iso}|{ind}|{stage}|{sources}".encode()).hexdigest()[:10]


def studies():
    import json, glob
    out = {}
    for p in glob.glob(str(ROOT / "maturity" / "*" / "study.json")):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        for x in d["sub_indicators"]:
            out[x["indicator_id"]] = (d["id"], x)
    return out


def traffic():
    n = collections.Counter()
    for r in rows(ROOT / "corpus-logs" / "site-analytics-pages.csv"):
        m = re.search(r"/([a-z]{3})(?:/|\b)", " ".join(map(str, r.values())))
        if m:
            n[m.group(1).upper()] += sum(int(v) for v in r.values() if str(v).isdigit())
    return n


def take():
    if not PAGE.exists():
        return 0
    text, log, done, new = PAGE.read_text(encoding="utf-8"), rows(LOG), set(), []
    known = {r["claim_id"] for r in log if r["doc_type"] == "cell"}
    for iso, ind, key, stage, body in CELL.findall(text):
        right, wrong = (re.search(rf"- \[[xX]\] {w}", body) for w in ("right", "wrong"))
        if key in known or bool(right) == bool(wrong):
            continue
        why = re.search(r"why:[ \t]*(.*)", body)
        why = why.group(1).strip() if why else ""
        said = re.search(r"^> (.*)$", body, re.M)
        new.append({"date": dt.date.today().isoformat(), "claim_id": key, "doc_type": "cell", "language": "en",
                    "where": f"maturity {iso} {ind} stage {stage}", "url": SITE + iso.lower() + "/", "claim": said.group(1) if said else "",
                    "verdict": "supported" if right else "overstated", "reason": ("Bill: " + why) if why else "Bill",
                    "cause": "" if right else "other", "repaired": ""})
        if wrong:
            print(f"WRONG {iso} {ind} at {stage}: {why or 'no reason given'}")
    if new:
        with open(LOG, "a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, log[0].keys(), lineterminator="\n").writerows(new)
    print(f"{len(new)} mark(s) logged")


def pick():
    known, seen = studies(), {r["claim_id"] for r in rows(LOG) if r["doc_type"] == "cell"}
    flagged = collections.defaultdict(list)
    for r in rows(ROOT / "corpus-logs" / "concordance.csv"):
        m = re.match(r"maturity/([^/]+)/([A-Z]{3})", r["where"])
        if m:
            flagged[m.group(2), m.group(1)].append(f"“{r['missing']}” is not found in a source it links")
    for r in rows(ROOT / "corpus-logs" / "external-disagreements.csv"):
        flagged[r["iso3"], r["study"]].append(f"{r['source']} says: {r['register']} {r['name']}".strip())
    since = (dt.date.today() - dt.timedelta(days=NEW_DAYS)).isoformat()
    reads, found = traffic(), []
    for sid in sorted({s for s, _ in known.values()}):
        base = ROOT / "outputs" / "maturity" / sid
        ev = study_lib.evidence(sid) if (base / "assessment.csv").exists() else {}
        rose = {(r["iso3"], r["indicator_id"]) for r in rows(base / "history.csv")
                if r["date"] >= since and r["to"] == "5" and r["from"] != "5"}
        for r in rows(base / "assessment.csv"):
            key = cid(r["iso3"], r["indicator_id"], r["stage"], r["stage_sources"])
            if r["stage"] not in ("4", "5") or key in seen:
                continue
            bad = lint.gate_problem(r, ev.get(r["iso3"], [])) if r["stage"] == "5" else ""
            flags = flagged.get((r["iso3"], sid), [])
            rank, why = ((0, "New at stage 5") if (r["iso3"], r["indicator_id"]) in rose else (1, "Stage 5 on " + bad) if bad
                         else (2, flags[0]) if flags else (9, ""))
            if rank < 9:
                at = {e["row_id"]: e for e in ev.get(r["iso3"], [])}
                src = [at[i.strip()] for i in r["stage_sources"].split(";") if i.strip() in at]
                found.append((rank, -reads[r["iso3"]], r, known[r["indicator_id"]][1], why, src, key))
    found.sort(key=lambda f: (f[0], f[1], f[2]["indicator_id"]))
    per, out = collections.Counter(), []
    for f in found:
        if per[f[2]["iso3"]] < EACH and len(out) < N:
            per[f[2]["iso3"]] += 1
            out.append(f)
    return out, len(found)


def write():
    cells, waiting = pick()
    names = {k: v["name"] for k, v in study_lib.countries().items()}
    out = ["---", "type: checklist", "title: Cells to mark", f"last_reviewed: {dt.date.today()}", "---", "", "# Cells to mark", "",
           f"*(CC → Bill. {len(cells)} of {waiting} waiting. Tick `right` or `wrong`; a word after `why:` helps. Logged and replaced on Monday. "
           "`scripts/cells-to-mark.py`.)*", ""]
    for n, (_, _, r, sub, why, src, key) in enumerate(cells, 1):
        title = sub["text"].split(":")[0]
        out += [f"## {n}. {names[r['iso3']]}: {title}, stage {r['stage']} <!-- {r['iso3']} {r['indicator_id']} {key} {r['stage']} -->", "",
                f"**Stage {r['stage']} asks:** {sub['criteria'][int(r['stage']) - 1]}", "", f"> {r['short']}", "",
                f"**Why it is here:** {why}. [Country page]({SITE}{r['iso3'].lower()}/)", "", "**What it rests on:**", ""]
        out += [f"- {e['fact']} ({e['as_of']}) [source](<{e['url']}>)" for e in src[:4]]
        out += ["", "- [ ] right", "- [ ] wrong", "", "why:", ""]
    PAGE.write_text("\n".join(out), encoding="utf-8")
    print(f"{PAGE.name}: {len(cells)} cells, {collections.Counter(c[0] for c in cells)}, {waiting} waiting")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--take", action="store_true")
    a = ap.parse_args()
    if a.take or a.now or dt.date.today().weekday() == 0:
        take()
        if not a.take:
            write()
    else:
        print("not Monday")
