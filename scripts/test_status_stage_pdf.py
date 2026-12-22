#!/usr/bin/env python3
"""test_status_stage_pdf.py — a PDF that never finishes extracting is reported and skipped.

Housekeeping 289. The hang is a child process that sleeps; the network is a stub.

    python scripts/test_status_stage_pdf.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("st", os.path.join(HERE, "study-stage.py"))
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)
ss = st.ss

failures: list[str] = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}: got {got!r}, want {want!r}")


import pymupdf  # noqa: E402
doc = pymupdf.open()
doc.new_page().insert_text((72, 72), "Loi numérique")
PDF = doc.tobytes()
check("a sound PDF reads", ss.pdf_text(PDF)[0], "Loi numérique")
check("a broken PDF is empty", ss.pdf_text(b"%PDF-1.4 nothing"), ("", ""))


class Resp:
    ok, status_code, content, url, text = True, 200, PDF, "https://a.example/x.pdf", ""
    headers = {"content-type": "application/pdf"}


ss.requests.get = lambda *a, **k: Resp()
ss.screen = lambda *a: None
ss.PDF_CHILD, ss.PDF_SECONDS = "import time; time.sleep(60)", 1
with tempfile.TemporaryDirectory() as tmp:
    st.search_dir = lambda study, iso="": tmp
    st.cache_dir = lambda study, iso: os.path.join(tmp, "cache")
    with open(os.path.join(tmp, "leads.json"), "w", encoding="utf-8") as fh:
        json.dump([{"url": "https://a.example/x.pdf"}], fh)
    began = time.time()
    row = st.fetch("test", "UGA", lookups=({}, {}))[0]
    check("the run goes on", time.time() - began < 20, True)
    check("the file is skipped", row["status"], "unfetchable")
    check("and reported", row["detail"], "PDF extraction timed out after 1s")
    check("the second pass stops too", st.second_route("https://a.example/x.pdf")[0], None)

print("\n".join(failures) or "test_status_stage_pdf: ok")
sys.exit(1 if failures else 0)
