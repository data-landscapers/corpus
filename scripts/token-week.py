#!/usr/bin/env python3
r"""token-week.py — CORPUS's tokens for a week, priced at API list rates (R175).

    python scripts/token-week.py                 the week from 2026-11-23, as JSON
    python scripts/token-week.py 2026-11-30      the week from that Monday
    python scripts/token-week.py --spans FILE    also total each span of FILE (CSV: from,to as UTC ISO)

OSINT's R174 table is the model *(strategic review register 2026-11-26, R174, R175)*: the Claude
Code transcripts under this machine's `C--CORPUS` project, sub-agents included, deduplicated by
message id, priced per model with cache reads and one-hour cache writes apart. The rates are
OSINT's of 30 November 2026, copied so the two rows price alike.

**Tabs.** A session is a `cycle` tab when one of its opening commands is `/cycle`, a `poll` tab when
it is `/poll-alert` or `/poll` (the poll loop itself is Python and spends nothing), and `work`
otherwise. A sub-agent's transcript counts to the session it ran under.

CORPUS takes no usage readings, so this prices tokens and cannot turn them into plan points;
`--spans` gives the totals inside OSINT's paired spans, for a combined figure if one account
pays for both. Cowork sessions are not in these transcripts and are not counted.
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.expanduser("~"), ".claude", "projects", "C--CORPUS")
RATES = {  # $/MTok input, output, cache read; writes 1.25x (5 min) or 2x (1 h) input
    "claude-fable-5-2": (8, 40, 0.20), "claude-fable-5-1": (10, 50, 0.25), "claude-fable-5": (10, 50, 1.0),
    "claude-opus-5-6": (4, 20, 0.20), "claude-opus-5-5": (4, 20, 0.20), "claude-opus-5": (5, 25, 0.50), "claude-opus-4-8": (5, 25, 0.50),
    "claude-sonnet-5-6": (2, 10, 0.10), "claude-sonnet-5-5": (2, 10, 0.10), "claude-sonnet-5": (2, 10, 0.20), "claude-sonnet-4-6": (3, 15, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-haiku-4-5": (1, 5, 0.10),
}
K = ["inp", "out", "cr", "w5", "w1h"]


def tab(path: str) -> str:
    """The kind of the top-level session a transcript belongs to."""
    seen = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"type":"user"' not in line.replace(" ", ""):
                continue
            seen += 1
            m = re.search(r"<command-name>/([\w:-]+)</command-name>", line)
            if m and m.group(1) == "cycle":
                return "cycle"
            if m and m.group(1) in ("poll-alert", "poll"):
                return "poll"
            if seen >= 6:
                break
    return "work"


def cost(model: str, u: dict):
    i, o, cr = RATES[model]
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    w5 = cc.get("ephemeral_5m_input_tokens")
    if w5 is None:
        w5 = (u.get("cache_creation_input_tokens", 0) or 0) - w1h
    v = dict(inp=u.get("input_tokens", 0) or 0, out=u.get("output_tokens", 0) or 0,
             cr=u.get("cache_read_input_tokens", 0) or 0, w5=w5, w1h=w1h)
    return v, (v["inp"] * i + v["out"] * o + v["cr"] * cr + v["w5"] * i * 1.25 + v["w1h"] * i * 2) / 1e6


def main(argv: list[str]) -> int:
    spans_file = None
    if "--spans" in argv:
        spans_file = argv[argv.index("--spans") + 1]
        argv = [a for a in argv if a not in ("--spans", spans_file)]
    start = dt.datetime.fromisoformat((argv[0] if argv else "2026-11-23") + "T00:00:00+00:00")
    end = start + dt.timedelta(days=7)
    kinds = {}
    for p in glob.glob(os.path.join(ROOT, "*.jsonl")):
        kinds[os.path.splitext(os.path.basename(p))[0]] = tab(p)
    msgs = {}
    for p in glob.glob(os.path.join(ROOT, "**", "*.jsonl"), recursive=True):
        if os.path.getmtime(p) < (start - dt.timedelta(days=1)).timestamp():
            continue
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        session = rel.split("/")[0].replace(".jsonl", "")
        sub = "/subagents/" in rel or rel.count("/") > 0
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"assistant"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                m = r.get("message") or {}
                if r.get("type") != "assistant" or not m.get("id") or not r.get("timestamp"):
                    continue
                model = m.get("model")
                if not model or model == "<synthetic>":
                    continue
                t = dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
                msgs[m["id"]] = (t, model, m.get("usage") or {}, sub, kinds.get(session, "work"))
    bykey = collections.defaultdict(collections.Counter)
    byday = collections.defaultdict(collections.Counter)
    unpriced = collections.Counter()
    timeline = []
    for t, model, u, sub, kind in msgs.values():
        if model not in RATES:
            unpriced[model] += 1
            continue
        v, usd = cost(model, u)
        timeline.append((t, sum(v.values()), usd))
        if not start <= t < end:
            continue
        for key in ((kind, model), ("all", model), (kind, "all"), ("all", "all")):
            c = bykey[key]
            for k in K:
                c[k] += v[k]
            c["usd"] += usd
            c["msgs"] += 1
            c["sub_msgs"] += sub
        d = byday[t.date().isoformat()]
        d["tokens"] += sum(v.values())
        d["usd"] += usd
    out = {"week": [start.date().isoformat(), (end - dt.timedelta(days=1)).date().isoformat()],
           "sessions": collections.Counter(kinds.values()),
           "by": {f"{k}|{m}": dict(c) for (k, m), c in sorted(bykey.items())},
           "byday": {d: dict(c) for d, c in sorted(byday.items())}, "unpriced": dict(unpriced)}
    if spans_file:
        spans = []
        for row in csv.DictReader(open(spans_file, encoding="utf-8")):
            a = dt.datetime.fromisoformat(row["from"])
            b = dt.datetime.fromisoformat(row["to"])
            spans.append({"from": row["from"], "to": row["to"],
                          "tokens": sum(n for t, n, _ in timeline if a <= t < b),
                          "usd": round(sum(u for t, _, u in timeline if a <= t < b), 2)})
        out["spans"] = spans
    json.dump(out, sys.stdout, indent=1, default=str)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
