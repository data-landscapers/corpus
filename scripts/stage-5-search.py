#!/usr/bin/env python3
r"""stage-5-search.py — search every cell at stage 4 or 5 on the new stage 5 question, by country (R210).

    python scripts/stage-5-search.py packets            # prep/stage-5/{PACKET}/questions.md, about 15 cells each
    python scripts/stage-5-search.py fetch NGA-1        # a searcher runs this on its own leads.json
    python scripts/stage-5-search.py stage [--dry]      # the selections into C:\OSINT\prepared\maturity-study-stage5\
    python scripts/stage-5-search.py ready --lint "..."

`lookups/maturity-stage-5.csv` holds the question and what it is counted against. `test` is `share`, `law` (four
cases or an official count) or `stands`, where the rung already met the standard; `adopted` is the date the study
took it. One searcher takes one country's cells across every study, so a count of banks or ministries is looked for
once. Fetching, screening and staging are `study-stage.py`'s own. A packet also gets `answers.csv`, which the
restage reads: study, answer (yes, no or not found), figure, out_of, as_at, source_url, official.
"""
import argparse, collections, csv, datetime as dt, glob, importlib.util, json, os, pathlib, sys

ROOT = pathlib.Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT / "scripts"))
import status_lib, study_lib
_s = importlib.util.spec_from_file_location("study_stage", ROOT / "scripts" / "study-stage.py")
st = importlib.util.module_from_spec(_s); _s.loader.exec_module(st)

BASE = ROOT / "prep" / "stage-5"
SIZE = 15
sys.stdout.reconfigure(encoding="utf-8")


def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


QUESTIONS = {r["indicator_id"]: r for r in rows(ROOT / "lookups" / "maturity-stage-5.csv") if r["test"] != "stands"}


def studies():
    """indicator_id -> (study.json, its sub-indicator)."""
    out = {}
    for p in glob.glob(str(ROOT / "maturity" / "*" / "study.json")):
        d = json.load(open(p, encoding="utf-8"))
        out.update({x["indicator_id"]: (d, x) for x in d["sub_indicators"]})
    return out


def packets():
    known, cells = studies(), collections.defaultdict(list)
    for p in glob.glob(str(ROOT / "outputs" / "maturity" / "*" / "assessment.csv")):
        for r in rows(p):
            if r["indicator_id"] in QUESTIONS and r["stage"] in ("4", "5"):
                cells[r["iso3"]].append(r)
    n = 0
    for iso, rs in sorted(cells.items()):
        rs.sort(key=lambda r: (QUESTIONS[r["indicator_id"]]["denominator"], r["indicator_id"]))
        parts = max(1, round(len(rs) / SIZE))
        for i in range(parts):
            d = BASE / f"{iso}-{i + 1}"
            (d / "decisions").mkdir(parents=True, exist_ok=True)
            out = [f"# {iso}-{i + 1}: {study_lib.countries()[iso]['name']}", ""]
            for r in rs[i * len(rs) // parts:(i + 1) * len(rs) // parts]:
                q = QUESTIONS[r["indicator_id"]]
                out += [f"## {q['study']} (now at {r['stage']})", f"- About: {known[r['indicator_id']][1]['text']}",
                        f"- Question: {q['criterion']}", f"- Counted against: {q['denominator'] or 'cases'}",
                        f"- On record: {r['short']}", f"- Missing before: {r['gaps']}", ""]
            (d / "questions.md").write_text("\n".join(out), encoding="utf-8")
            n += 1
    print(f"{sum(map(len, cells.values()))} cells, {n} packets")


def patch():
    """Point study-stage at the packets: a packet stands where a country stood, a study where a sub-indicator did."""
    known = studies()
    topic = {q["study"]: known[i][0].get("stage_topic", "") for i, q in QUESTIONS.items()}
    st.search_dir = lambda study_id, iso="": str(BASE / iso)
    names = sorted(p.parent.name for p in BASE.glob("*/questions.md"))
    study_lib.countries = lambda *a: {n: {} for n in names}
    plain = st.candidate

    def candidate(study, d, places, body, today):
        return plain({**study, "stage_topic": topic[d["sub_indicator"]]}, d, list(dict.fromkeys(p[:3] for p in places)), body, today)
    st.candidate = candidate
    return {"id": "stage5", "sub_indicators": [{"key": s} for s in topic], "aspects": [{"key": "figure"}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("packets", "fetch", "stage", "ready"))
    ap.add_argument("packet", nargs="?")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--lint", default="")
    a = ap.parse_args()
    if a.command == "packets":
        return packets()
    study = patch()
    if a.command == "fetch":
        for r in st.fetch("stage5", a.packet):
            print(f"  {r['k']:3d}  {r['status']:11s} {int(r['words']):7d} words  {r['cache'] or r['detail']}")
    elif a.command == "stage":
        return st.stage(study, "stage5", status_lib.HANDOVER, dt.date.today().isoformat(), a.dry)
    else:
        return st.ready(study, "stage5", status_lib.HANDOVER, a.lint)


if __name__ == "__main__":
    sys.exit(main())
