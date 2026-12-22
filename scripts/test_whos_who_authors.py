#!/usr/bin/env python3
"""test_whos_who_authors.py — a signature is not authorship, and a repository is no employer.

Housekeeping 293. The cases are the shapes the 2026-12-22 claim audit and the run after it met.

    python scripts/test_whos_who_authors.py
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("wwa", os.path.join(HERE, "whos-who-authors.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

failures: list[str] = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}: got {got!r}, want {want!r}")


tmp = tempfile.TemporaryDirectory()
A.MIRROR = Path(tmp.name)
LONG = "Le directeur général a dit que la modernisation des services suppose une informatisation complète et durable."
CASES = [
    ("cabinet record", "Fait à Cotonou,\nLe Secrétaire Général du Gouvernement,\nWilson GAKPETOR.", "Wilson Gakpetor", True),
    ("office below", "Thank you.\nRosemary Kisembo\nEXECUTIVE DIRECTOR", "Rosemary Kisembo", True),
    ("issued by", "[ENDS] Issued by: Siyabulela Makunga, Spokesperson", "Siyabulela Makunga", True),
    ("office in the author field", "Texte.", "Gilbert Ouedraogo, Porte-parole du Gouvernement", True),
    ("byline at the foot", LONG + "\n*Frédéric-Rodrigue MBOMBA*", "Frédéric-Rodrigue MBOMBA", False),
    ("named in a sentence", "On 24 February 2026, Ms Diana Benoit, Commissioner, met the team.", "Diana Benoit", False),
    ("reporter credit", "Source : BOPA\nAuthor : Baleseng Batlotleng\nLocation : Tlokweng", "Baleseng Batlotleng", False),
]
for i, (label, body, name, want) in enumerate(CASES):
    (A.MIRROR / f"{i}.md").write_text(f"---\ntitle: x\n---\n{body}\n", encoding="utf-8")
    check(label, A.signatory(f"{i}.md", name), want)

check("arXiv gives no default row", A.registrable("https://arxiv.org/abs/2601.1") in A.PLATFORMS, True)
for pub, want in (("SSRN working paper", True), ("arXiv", True), ("HAL", True), ("BMC Health Services Research", False)):
    check(f"archive name {pub}", bool(A.ARCHIVE_NAME.search(A.journal(pub))), want)

tmp.cleanup()
print("\n".join(failures) or "test_whos_who_authors: ok")
sys.exit(1 if failures else 0)
