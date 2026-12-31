#!/usr/bin/env python3
"""digital-trade-scan.py — the script gate of the digital trade protocol step (DATASET-UPDATE.md;
documentation/digital-trade-tracker.md). cyber-scan.py with this dataset's name, key and candidates:
the same commands and the same decisions.json, without `new`, `retire` or `checked`, because the 54
rows are fixed. An update names its row by `country`.

    python scripts/digital-trade-scan.py                      # what is waiting
    python scripts/digital-trade-scan.py --packet             # to prep/digital-trade-scan/
    python scripts/digital-trade-scan.py --apply [--dry-run]  # prep/digital-trade-scan/decisions.json
    python scripts/digital-trade-scan.py --seed               # mark every current candidate considered

A record is a candidate if its title, summary or catalogue line names the protocol, or names the AfCFTA
beside ratification. The packet's test is the title and summary, so a passing mention costs nothing.
"""
import importlib.util, os, re

_s = importlib.util.spec_from_file_location(
    "cyber_scan", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cyber-scan.py"))
g = importlib.util.module_from_spec(_s)
_s.loader.exec_module(g)

g.NAME = "digital-trade-protocol"
g.TITLE = "Digital trade protocol"
g.LABEL = "country_name"
g.KEY = "country"
g.DATE = "stage_date"
g.WORK = g.dl.ROOT / "prep" / "digital-trade-scan"
g.SEEN = g.dl.DATASETS / g.NAME / "considered.txt"

NAMED = re.compile(r"digital trade protocol|protocol on digital trade|protocole.{0,30}commerce (num[ée]rique|digital)|"
                   r"protocolo.{0,30}com[ée]rcio digital|phase (ii|2) protocols?", re.I)
AFCFTA = r"(afcfta|zlecaf|zlec|zcla|african continental free trade)"
RATIFY = r"(ratif\w+|deposit\w*|domesticat\w+|domestica\w+|digital trade|commerce num[ée]rique|com[ée]rcio digital)"
NEAR = re.compile(rf"{AFCFTA}.{{0,120}}{RATIFY}|{RATIFY}.{{0,120}}{AFCFTA}", re.I)


def candidates():
    out = {}
    for slug, r, fm in g.records():
        if str(fm.get("origin_status") or "").strip().lower() == "hold" or str(fm.get("published") or "")[:7] < "2024-02":
            continue
        text = f"{fm.get('title', '')} {fm.get('hub_line') or ''} {fm.get('catalogue_hero') or ''}"
        if NAMED.search(text) or NEAR.search(text):
            out[slug] = r
    return out


g.candidates, g.due = candidates, lambda rows, today: []

if __name__ == "__main__":
    g.main()
