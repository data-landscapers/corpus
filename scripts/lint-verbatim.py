#!/usr/bin/env python3
r"""lint-verbatim.py — published sentences that copy a long run of words from the source they cite.

    python scripts/lint-verbatim.py                 # all three pools -> corpus-logs/verbatim.csv
    python scripts/lint-verbatim.py --type bulletin # one pool, printed, not written
    python scripts/lint-verbatim.py --run 15        # a different threshold, printed, not written

**No model, and it reports, never gates.** The source text is held privately for copyright
reasons and the site publishes our own words about it; a sentence that lifts a long run of the
source's words publishes the source instead. This walks the linked sentences `claim-audit.py`
draws from (a Status report's, a maturity paragraph's, a bulletin summary's against its headline
link) and finds the longest run of consecutive words each shares with the held text of its source
(body and title), compared lower-case with punctuation dropped.

- **An unquoted run of `RUN` words or more is listed.** Twenty: the first run on 2026-12-08 found
  232 runs of twelve or more in 41,000 sentences, nearly all a fact restated in the only words
  that state it (a law's name and date, a list of funders); the eight of twenty or more read as
  lifted prose.
- **A quotation is allowed, up to `QUOTE` words.** A run lying wholly inside quotation marks is a
  quotation and is listed only when it is longer than that.

`corpus-logs/verbatim.csv`: `doc_type,where,url,src,words,quoted,run,claim`, one row per sentence listed,
rewritten each run. A listed sentence is rewritten in our own words (`CYCLE.md` step 4a). Exit 0
always, 2 when the catalogue cannot be read.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)

_spec = importlib.util.spec_from_file_location("claim_audit", os.path.join(HERE, "claim-audit.py"))
ca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ca)

OUT = os.path.join(REPO, "corpus-logs", "verbatim.csv")
FIELDS = ["doc_type", "where", "url", "src", "words", "quoted", "run", "claim"]
POOLS = {"status": ca.pool_status, "maturity": ca.pool_maturity, "bulletin": ca.pool_bulletin}
RUN, QUOTE = 20, 40

WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.U)
# a quotation the sentence opens and does not close runs to the sentence's end
QUOTED = re.compile(r"“[^”]*(?:”|$)|\"[^\"]*(?:\"|$)|«[^»]*(?:»|$)|‘[^’]{20,}’")
URLS = re.compile(r"\]\([^)]*\)|https?://\S+")


def tokens(text: str) -> list[tuple[str, int]]:
    """Each word lower-cased, with its offset in `text`."""
    return [(m.group(0).lower().replace("’", "'"), m.start()) for m in WORD.finditer(text)]


def grams(words: list[str], n: int) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def longest_run(claim: str, src_words: list[str], src_set: set, n: int) -> tuple[int, int, int]:
    """(length, start offset, end offset) of the longest run of `claim`'s words found in the source,
    counted only where the run is at least `n` long. `src_set` holds the source's n-grams."""
    toks = tokens(claim)
    words = [w for w, _ in toks]
    best, i = (0, 0, 0), 0
    while i <= len(words) - n:
        if tuple(words[i:i + n]) not in src_set:
            i += 1
            continue
        j = i + 1
        while j <= len(words) - n and tuple(words[j:j + n]) in src_set:
            j += 1
        length = j - i + n - 1
        if length > best[0]:
            last = toks[i + length - 1]
            best = (length, toks[i][1], last[1] + len(last[0]))
        i = j
    return best


def inside_quote(claim: str, a: int, b: int) -> bool:
    return any(m.start() <= a and b <= m.end() for m in QUOTED.finditer(claim))


def check(claim: str, src: str, run: int = RUN, quote: int = QUOTE, _cache: dict = {}) -> tuple[int, bool, str] | None:
    """The sentence's longest copied run, if it is listed: (words, quoted, the run as written)."""
    text = URLS.sub("", claim)
    if src not in _cache:
        if len(_cache) > 300:
            _cache.clear()
        _cache[src] = grams([w for w, _ in tokens(src)], run)
    n, a, b = longest_run(text, [], _cache[src], run)
    if not n:
        return None
    quoted = inside_quote(text, a, b)
    if quoted and n <= quote:
        return None
    return n, quoted, text[a:b]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=sorted(POOLS))
    ap.add_argument("--run", type=int, default=RUN)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        held = ca.Held()
    except OSError as e:
        print(f"lint-verbatim: cannot read the catalogue: {e}")
        return 2
    rows, tally, seen = [], Counter(), set()
    for kind in ([a.type] if a.type else POOLS):
        for c in POOLS[kind](held):
            if not c.get("src"):
                tally[kind, "not held"] += 1
                continue
            key = (c["where"], c["src"])
            if key in seen:          # a sentence with several links is one sentence per source
                continue
            seen.add(key)
            tally[kind, "checked"] += 1
            src = ca_text(held, c["src"])
            hit = check(c["claim"], src, a.run)
            if hit:
                tally[kind, "listed"] += 1
                rows.append({"doc_type": kind, "where": c["where"], "url": c["url"],
                             "src": os.path.basename(c["src"])[:-3], "words": hit[0],
                             "quoted": "yes" if hit[1] else "", "run": hit[2], "claim": c["claim"]})
    for kind in ([a.type] if a.type else POOLS):
        print(f"lint-verbatim: {kind}: {tally[kind, 'checked']} sentences checked, "
              f"{tally[kind, 'listed']} copying a run, {tally[kind, 'not held']} not held")
    if a.type or a.run != RUN:
        for r in sorted(rows, key=lambda r: -r["words"])[:40]:
            print(f"  {r['words']:>3}{' q' if r['quoted'] else '  '} {r['where']}: {r['run'][:160]}")
        return 0
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(rows, key=lambda r: (r["doc_type"], r["where"])))
    with open(OUT, "wb") as fh:
        fh.write(buf.getvalue().encode("utf-8"))
    print(f"lint-verbatim: {len(rows)} listed -> corpus-logs/verbatim.csv (reports, never gates)")
    return 0


def ca_text(held, path: str) -> str:
    """The body and the title: the source's own words."""
    raw = io.open(path, encoding="utf-8", errors="replace").read()
    title = re.search(r"^title:\s*(.+)$", raw.split("\n---", 2)[0], re.M) if raw.startswith("---") else None
    return (title.group(1).strip(" '\"") + "\n" if title else "") + held.text(path)


if __name__ == "__main__":
    sys.exit(main())
