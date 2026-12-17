#!/usr/bin/env python3
"""shutdown-scan.py — the script gate of the internet shutdowns step (DATASET-UPDATE.md;
internet-shutdowns.md). cyber-scan.py with this dataset's name, columns and candidates: the same
commands and the same decisions.json, without `checked`.

    python scripts/shutdown-scan.py                      # what is waiting
    python scripts/shutdown-scan.py --packet             # new records and rows still open, to prep/shutdown-scan/
    python scripts/shutdown-scan.py --apply [--dry-run]  # prep/shutdown-scan/decisions.json
    python scripts/shutdown-scan.py --seed               # mark every current candidate considered

A record is a candidate if its title or summary names a shutdown, or a network and a failure
within 60 characters of each other.
"""
import importlib.util, os, re

_s = importlib.util.spec_from_file_location(
    "cyber_scan", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cyber-scan.py"))
g = importlib.util.module_from_spec(_s)
_s.loader.exec_module(g)

g.NAME = "internet-shutdowns"
g.TITLE = "Internet shutdowns and outages"
g.LABEL = "place"
g.DUE = "Rows with no end reported"
g.WORK = g.dl.ROOT / "prep" / "shutdown-scan"
g.SEEN = g.dl.DATASETS / g.NAME / "considered.txt"

STRONG = re.compile(r"internet (shut|cut|blackout|outage)|shutdown|keepiton|netblocks|network (outage|blackout)|blackout|"
                    r"coupure|apagão|throttl|panne (géante|nationale|d.internet|de réseau)|انقطاع|حجب", re.I)
NET = (r"(internet|network|connectivity|broadband|social media|mobile data|facebook|whatsapp|tiktok|telegram|twitter|"
       r"starlink|youtube|réseaux? socia\w+|réseau|connexion|redes sociais|rede|télécom\w*|telecom\w*|subsea|submarine|"
       r"undersea|cable|câble|cabo|fibre|fiber)")
CUT = (r"(shut(ting)? (down|off)|outages?|disrupt\w*|suspen\w+|block(ed|s|ing|age)?|restrict\w*|offline|restor\w+|"
       r"coupé\w*|panne\w*|bloc\w+|perturb\w+|rétabl\w+|corte\w*|interrup\w+|bloque\w*|sever\w*|fault\w*|vandal\w*|"
       r"cut( off)?\b|sem rede|avaria|silent|unreachable|inaccessib\w+|injoignable\w*|dégradation)")
NEAR = re.compile(rf"{NET}.{{0,60}}{CUT}|{CUT}.{{0,60}}{NET}", re.I)


def candidates():
    out = {}
    for slug, r, fm in g.records():
        if str(fm.get("origin_status") or "").strip().lower() == "hold" or str(fm.get("published") or "")[:4] < "2026":
            continue
        text = f"{fm.get('title', '')} {fm.get('hub_line') or fm.get('catalogue_hero') or ''}"
        if STRONG.search(text) or NEAR.search(text):
            out[slug] = r
    return out


def due(rows, today):
    return [r for r in rows if r["status"] != "Ended"]


g.candidates, g.due = candidates, due

if __name__ == "__main__":
    g.main()
