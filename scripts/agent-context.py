#!/usr/bin/env python3
"""agent-context.py — turns, starting context and cost of each kind of writing agent (review 9, R221).

    python scripts/agent-context.py                    the last 7 days
    python scripts/agent-context.py 2026-12-08 2026-12-14
    python scripts/agent-context.py ... --tools        also what fills the first ten turns

Read from the sub-agent transcripts, by the `agentType` in each one's meta file. A turn is one
model call (deduplicated by message id). Starting context is the first call's whole input: new
tokens, cache writes and cache reads. Medians, because one stuck agent moves a mean. Priced at
`token-week.py`'s list rates; one plan point is about $21.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import importlib.util
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tw", os.path.join(HERE, "token-week.py"))
tw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tw)
KINDS = ("report-writer", "paragraph-writer", "unit-reviewer", "second-drafter")


def read(path: str):
    """[(id, model, usage)] in order, and the tool calls with the size each returned."""
    seen, order, names, sizes = {}, [], {}, collections.Counter()
    first = ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message") or {}
            first = first or d.get("timestamp", "")
            if d.get("type") == "assistant" and m.get("usage"):
                if m["id"] not in seen:
                    order.append(m["id"])
                seen[m["id"]] = (m.get("model", ""), m["usage"])
            for b in m.get("content") or [] if isinstance(m.get("content"), list) else []:
                if b.get("type") == "tool_use":
                    i = b.get("input") or {}
                    names[b["id"]] = b["name"] + " " + str(i.get("file_path") or i.get("command") or i.get("skill") or "")[:110].replace("\n", " ")
                elif b.get("type") == "tool_result":
                    sizes[names.get(b.get("tool_use_id"), "?")] += len(json.dumps(b.get("content"), ensure_ascii=False))
    return first, [seen[i] for i in order], sizes


def total_in(u) -> int:
    return (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)


def price(model: str, u) -> float:
    r = tw.RATES.get(model.split("[")[0])
    if not r:
        return 0.0
    c = u.get("cache_creation") or {}
    h = c.get("ephemeral_1h_input_tokens") or 0
    s = (u.get("cache_creation_input_tokens") or 0) - h
    return ((u.get("input_tokens") or 0) * r[0] + (u.get("output_tokens") or 0) * r[1]
            + (u.get("cache_read_input_tokens") or 0) * r[2] + s * r[0] * 1.25 + h * r[0] * 2) / 1e6


def main() -> int:
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    to = a[1] if len(a) > 1 else dt.date.today().isoformat()
    fr = a[0] if a else (dt.date.today() - dt.timedelta(days=7)).isoformat()
    got, fill = collections.defaultdict(list), collections.defaultdict(collections.Counter)
    for meta in glob.glob(os.path.join(tw.ROOT, "*", "subagents", "**", "*.meta.json"), recursive=True):
        if dt.date.fromtimestamp(os.path.getmtime(meta)).isoformat() < fr:
            continue
        kind = json.load(open(meta, encoding="utf-8")).get("agentType")
        path = meta[:-10] + ".jsonl"
        if kind not in KINDS or not os.path.exists(path):
            continue
        first, calls, sizes = read(path)
        if not calls or not fr <= first[:10] <= to:
            continue
        got[kind].append((len(calls), total_in(calls[0][1]), max(total_in(u) for _, u in calls),
                          sum(u.get("output_tokens") or 0 for _, u in calls), sum(price(m, u) for m, u in calls)))
        for k, v in sizes.items():
            fill[kind][k] += v
    print(f"{fr} to {to}, medians an agent")
    print(f"{'agent':18}{'agents':>7}{'turns':>7}{'start':>8}{'peak':>8}{'written':>9}{'cost':>8}{'total':>9}")
    for k in KINDS:
        g = got.get(k)
        if g:
            m = [st.median(x[i] for x in g) for i in range(5)]
            print(f"{k:18}{len(g):>7}{m[0]:>7.0f}{m[1] / 1000:>7.0f}k{m[2] / 1000:>7.0f}k{m[3] / 1000:>8.1f}k{m[4]:>8.2f}{sum(x[4] for x in g):>9.2f}")
            if "--tools" in sys.argv:
                for name, v in fill[k].most_common(18):
                    print(f"      {v / len(g) / 4000:6.1f}k tokens an agent  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
