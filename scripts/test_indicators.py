#!/usr/bin/env python3
"""test_indicators.py — the indicator frame, and how report prose cites the base.

    python scripts/test_indicators.py

Two groups survive the progress report's retirement (R164, 2026-11-29): **the frame**, which the
maturity assessment, the status report and the methodology pages read, and **the rendering** —
pipes and newlines cannot reach a table cell, a citation resolves from slug to URL, an
unresolvable one loses its link and is reported, and a raw URL is left alone.

**The frame** — `lookups/indicators.csv` is the canonical list and is hand-maintained, so the
things a hand can get wrong are checked: a duplicate or missing id, a subject outside the
taxonomy, a chapter the taxonomy does not carry.

Nothing in this file touches `outputs/`, and the two that would need a catalogue — resolving a
real slug, and check M — use a stub table instead, so the suite runs on a machine with no vault.
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

CORPUS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import indicators_lib as il  # noqa: E402

_spec = importlib.util.spec_from_file_location("rr", CORPUS / "scripts" / "report-render.py")
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)

failures = []


def check(what, got, want):
    ok = got == want
    print(f"  {'ok  ' if ok else 'FAIL'} {what}"
          + ("" if ok else f"\n       got {got!r}\n       want {want!r}"))
    if not ok:
        failures.append(what)


# --- the frame ------------------------------------------------------------------------------
print("the frame")
frame = il.frame()
check("every indicator has an id", all(r["indicator_id"] for r in frame), True)
check("ids are unique", len({r["indicator_id"] for r in frame}), len(frame))
tax = {r["Key"]: r["Level 1"] for r in csv.DictReader(
    open(CORPUS / "lookups" / "taxonomy.csv", encoding="utf-8-sig"))}
check("every subject is in the taxonomy",
      sorted({r["subject"] for r in frame} - set(tax)), [])
check("every subject in the taxonomy has at least one indicator — §1's 'same set of questions'",
      sorted(set(tax) - {r["subject"] for r in frame}), [])
check("each indicator's chapter is its subject's Level-1 parent",
      [r["indicator_id"] for r in frame if tax.get(r["subject"]) != r["chapter"]], [])
check("every assessed indicator has a kind from the three",
      [r["indicator_id"] for r in frame if r["assessed"] and r["kind"] not in il.KINDS], [])
check("every row not assessed carries a retired date",
      [r["indicator_id"] for r in frame if not r["assessed"] and not r["retired"]], [])
check("the assessed view holds no row with assessed = 0",
      [r["indicator_id"] for r in il.assessed() if not r["assessed"]], [])
check("the assessed view is the frame less the unassessed rows",
      len(il.assessed()), sum(1 for r in frame if r["assessed"]))
check("the frame itself still returns every row, assessed or not",
      len(frame) > len(il.assessed()), True)
check("the progress view is the frame less the removed rows, and every removed row is retired",
      (len(il.shown()), [r["indicator_id"] for r in frame if r["removed"] and not r["retired"]]),
      (sum(1 for r in frame if not r["removed"]), []))
check("the id is the subject plus a slug of the indicator, so it is composable by nobody",
      all(r["indicator_id"].startswith(r["subject"] + "--") for r in frame), True)

order = [s for _, s, _ in rr.sections("ZAF")[0]]
grouped = il.by_chapter(order)
check("by_chapter returns the taxonomy's chapters in the taxonomy's order",
      [c for c, _ in grouped], [c for c in order if c in {r["chapter"] for r in frame}])
check("grouping loses no shown indicator", sum(len(v) for _, v in grouped), len(il.shown()))

# --- the rendering --------------------------------------------------------------------------
print("\nthe cell")
check("a pipe becomes an entity — it would otherwise shift every column after it",
      rr.cell("a | b"), "a &#124; b")
check("a newline is flattened — it would otherwise end the row",
      rr.cell("a\nb\n\nc"), "a b c")
check("empty stays empty", rr.cell(None), "")

print("\ncitations")
URLS = {"a-real-slug": "https://example.com/one",
        "parens-slug": "https://example.com/x(1).pdf"}
un = []
check("a slug resolves to its URL",
      rr.cite_prose("the [act](a-real-slug) passed", URLS, un),
      "the [act](https://example.com/one) passed")
check("a URL with parens is percent-encoded, or the markdown link ends early",
      rr.cite_prose("[x](parens-slug)", URLS, un),
      "[x](https://example.com/x%281%29.pdf)")
check("nothing was reported unresolved so far", un, [])
check("an unknown slug keeps its label and loses its link",
      rr.cite_prose("the [act](no-such-slug) passed", URLS, un), "the act passed")
check("and is reported, because the document cannot show it went", un, ["no-such-slug"])
un2 = []
check("a target with spaces is matched too, so an ill-formed citation cannot print raw",
      rr.cite_prose("[x](not a slug at all)", URLS, un2), "x")
check("and is reported", un2, ["not a slug at all"])
un4 = []
SLUG_PARENS = "2025-11-08 Digital 2026 Eritrea (DataReportal)"
check("a slug carrying a bracketed qualifier resolves whole — 364 of the base's do",
      rr.cite_prose(f"penetration [rose]({SLUG_PARENS}) year on year",
                    {SLUG_PARENS: "https://example.com/dr"}, un4),
      "penetration [rose](https://example.com/dr) year on year")
check("and nothing was left over to print as text", un4, [])

un3 = []
check("a raw URL is left alone — check M refuses it rather than the renderer resolving it",
      rr.cite_prose("[x](https://example.com/raw)", URLS, un3),
      "[x](https://example.com/raw)")
check("and is not counted unresolved", un3, [])

# The documented absence, and the boundary either side of it (`corpus-notes` 22). A blank
# `url:` on its own is still a failure — the case above — and a blank `url:` with a `url_note:`
# is not, because `wiki/schemas.md` §4 admits it and it resolves to its catalogue entry. The
# pair is asserted together so neither half can be relaxed into the other by a later edit.
OFFLINE = {"held-with-a-note": "https://corpus.data-landscapers.io/catalogue/#q=held-with-a-note"}
_old_off, _old_urls, _old_raw = rr.slug_offline, rr.slug_urls, rr.raw_slugs
rr.slug_offline = lambda: OFFLINE
rr.slug_urls = lambda: URLS
rr.raw_slugs = lambda: set(URLS) | set(OFFLINE) | {"held-but-uncitable"}
try:
    check("citable() merges the publisher's address with the documented absence",
          sorted(rr.citable()), sorted(set(URLS) | set(OFFLINE)))
    check("a documented absence resolves to its catalogue entry, not to nothing",
          rr.cite_prose("the [mission](held-with-a-note) ran", rr.citable(), []),
          "the [mission](%s) ran" % OFFLINE["held-with-a-note"])
    check("a status cell rests on it too",
          rr.cite("Implemented", {"sources": "held-with-a-note", "status": "Implemented"},
                  rr.citable()),
          "[Implemented](%s)" % OFFLINE["held-with-a-note"])
    check("and a record with neither a URL nor a note still resolves to nothing",
          rr.row_url({"sources": "held-but-uncitable"}, rr.citable()), "")
finally:
    rr.slug_offline, rr.slug_urls, rr.raw_slugs = _old_off, _old_urls, _old_raw

print(f"\n{'PASS' if not failures else 'FAIL — ' + str(len(failures)) + ' assertion(s)'}")
sys.exit(1 if failures else 0)
