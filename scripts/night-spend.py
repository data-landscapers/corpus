#!/usr/bin/env python3
r"""night-spend.py — where a night's usage went, by kind of work, from both projects' transcripts.

    python scripts/night-spend.py                 the last 7 nights
    python scripts/night-spend.py 2026-12-01 10   10 nights from that evening

Bill, 2026-12-11: the log lines' readings are whole percent and overlap, so they cannot say which
work costs what. This prices every assistant message under `~/.claude/projects/C--CORPUS` and
`C--OSINT`, sub-agents included, at `token-week.py`'s list rates, files each transcript under a
kind by its opening prompt, and buckets by night (20:00 to 08:00 UTC, named by its evening).
**Points are dollars over POINT_USD**, calibrated against `corpus-manage/usage.csv`: the nights
of 5 to 10 December ran $20–22 a point on both sides. Day sessions are outside the window.
"""
import glob, json, os, re, sys, collections, datetime as dt, importlib.util

spec = importlib.util.spec_from_file_location("tw", os.path.join(os.path.dirname(os.path.realpath(__file__)), "token-week.py"))
tw = importlib.util.module_from_spec(spec); spec.loader.exec_module(tw)
PROJ = os.path.expanduser(r"~\.claude\projects")
CATS = [
 ("C stage4 reports (opus)", r"stage4_brief|REPORT-UPDATE|report-writer|^Unit: \w+\. Read"),
 ("C maturity paragraphs (opus)", r"paragraph-brief|maturity paragraphs"),
 ("C maturity 4c readers", r"_4c_|para_runner"),
 ("C rebuild study", r"_rb_|rebuild|searcher|Blind agreement|second.drafter"),
 ("C unit review", r"unit review|UNIT-REVIEW"),
 ("C budget/finance 3a", r"BUDGET|budget|3a|finance upkeep|deal"),
 ("C claim audit", r"_audit_|claim"),
 ("C datasets/whos-who/monthly/bulletin", r"DATASET|whos-who|monthly|bulletin|summaries"),
 ("C lint-prose", r"lint-prose"),
 ("O ingest slices", r"(?i)ingest phase a|ingest's drop check"),  # not bare "slice": sweep slices say it too (housekeeping 261)
 ("O sweeps", r"sweep|SWEEP|brief-sweep"),
 ("O lint/wiki-sync", r"LINT|lint|WIKI-SYNC|wiki-sync|Phase B|rows to pages"),
 ("O acquire/reconcile", r"ACQUIRE|acquire|RECONCILE|reconcile"),
]
def cat(proj, first, main):
    if main: return proj[3]+" main session"
    for name, rx in CATS:
        if name[0] == proj[3] and re.search(rx, first): return name
    return proj[3]+" other: "+first[:50]
POINT_USD = 21.0
args = sys.argv[1:]
nights = int(args[1]) if len(args) > 1 else 7
A = (dt.datetime.fromisoformat(args[0] + "T20:00+00:00") if args else
     dt.datetime.now(dt.timezone.utc).replace(hour=20, minute=0, second=0, microsecond=0) - dt.timedelta(days=nights))
res = collections.defaultdict(lambda: collections.Counter())
for proj in ("C--CORPUS","C--OSINT"):
    for p in glob.glob(os.path.join(PROJ, proj, "**", "*.jsonl"), recursive=True):
        if os.path.getmtime(p) < A.timestamp(): continue
        main = "subagents" not in p
        first = ""; seen = {}
        for line in open(p, encoding="utf-8", errors="replace"):
            try: r = json.loads(line)
            except ValueError: continue
            m = r.get("message") or {}
            if r.get("type")=="user" and not first:
                c = m.get("content")
                first = (c if isinstance(c,str) else " ".join(x.get("text","") for x in c if isinstance(x,dict))).strip()
            if r.get("type")=="assistant" and m.get("id") and m.get("model") in tw.RATES and r.get("timestamp"):
                t = dt.datetime.fromisoformat(r["timestamp"].replace("Z","+00:00"))
                seen[m["id"]] = (t, tw.cost(m["model"], m.get("usage") or {})[1])
        k = cat(proj, first, main)
        for t, c in seen.values():
            # a night runs 20:00 to 08:00 UTC, named by its evening
            n = (t - dt.timedelta(hours=8)).date()
            if t.hour >= 20 or t.hour < 8:
                res[n][k] += c
for n in sorted(res)[:nights]:
    tot = sum(res[n].values())
    c = sum(v for k, v in res[n].items() if k[0] == "C"); o = tot - c
    print(f"\n== night of {n}: {tot/POINT_USD:.1f} pts (${tot:.0f})  CORPUS {c/POINT_USD:.1f}  OSINT {o/POINT_USD:.1f}")
    for k, v in res[n].most_common():
        if v >= 2: print(f"  {v/POINT_USD:5.1f} pts  ${v:6.1f}  {k}")
