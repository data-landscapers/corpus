#!/usr/bin/env python3
r"""rewire-slug.py — repoint every citation of a record that was re-dated or folded into another.

    python scripts/rewire-slug.py OLD NEW            say what would change, in both repositories
    python scripts/rewire-slug.py OLD NEW --apply    change it
    python scripts/rewire-slug.py OLD NEW --move --apply    rename OLD's files in raw/ as well

Without `--move` NEW must already be a record, and OLD is folded into it: the citations move and
OLD's own file is left alone. Say so on it with `cite_through: NEW` (OSINT `wiki/schemas.md`);
nothing here deletes a record. With `--move` NEW must not exist, and OLD's page and the artefacts
named after it are renamed by `git mv`, into NEW's year folder. Dates in the frontmatter, and the
hub line a place page carries, are the caller's to put right (`compile-hubs.py`).

**What is rewritten** is every tracked text file of the two repositories that names OLD as a whole
slug, byte for byte elsewhere, so line endings stand. A list that then names NEW twice keeps the
first. **What is not**: `site/`, which a render writes; dated logs, queues and sweep files, which
say what happened; `outputs/catalogue/doc-ids.csv`, whose ids are append-only; `raw-url-index.csv`
on a fold, because OLD is still held. On a fold a maturity `readlist.csv` or `arrivals.csv` that
already lists NEW is left as it is: both documents were listed, and the numbers are cited.

Exit: 0 done, 1 refused.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

CORPUS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSINT = r"C:\OSINT"
SKIP = {
    CORPUS: ("site/", "build/", "corpus-logs/", "documentation/archived/", "scripts/",
             "outputs/catalogue/doc-ids.csv"),
    OSINT: ("sweep/", "osint-logs/", "osint-new-queue/", "reviews/", "new/", "index/",
            "lookups/rejected-urls.csv"),
}
LISTS = ("readlist.csv", "arrivals.csv")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def git(root: str, *args: str) -> str:
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def whole(slug: str) -> re.Pattern:
    return re.compile(rb"(?<![A-Za-z0-9_-])" + re.escape(slug.encode()) + rb"(?![A-Za-z0-9_-])")


def record(slug: str) -> str:
    return os.path.join(OSINT, "raw", slug[:4], slug + ".md")


def dedupe(text: bytes, new: str) -> bytes:
    """One NEW in each list: `a|b`, `a;b`, and the wiki's `[a], [b]` on a `sources:` line."""
    n = re.escape(new.encode())

    def once(m: re.Match) -> bytes:
        run = m.group(0)
        sep = b"|" if b"|" in run else b";"
        out, seen = [], False
        for part in run.split(sep):
            if part.strip() == new.encode():
                if seen:
                    continue
                seen = True
            out.append(part)
        return sep.join(out)

    for sep in (rb"\|", rb"; ?"):
        item = rb"[A-Za-z0-9_-]+"
        text = re.sub(item + rb"(?:" + sep + item + rb")+",
                      lambda m: once(m) if m.group(0).count(new.encode()) > 1 else m.group(0), text)

    def sources(m: re.Match) -> bytes:
        line, seen = m.group(0), [0]

        def drop(k: re.Match) -> bytes:
            seen[0] += 1
            return k.group(0) if seen[0] == 1 else b""
        return re.sub(rb"(?:, )?\[" + n + rb"\]", drop, line)
    return re.sub(rb"(?m)^(?:sources|hub_line_sources): .*$", sources, text)


def rewrite(text: bytes, old: str, new: str, rel: str) -> bytes:
    text = re.sub(rb"raw/" + old[:4].encode() + rb"/(?=" + re.escape(old.encode()) + rb"(?![A-Za-z0-9_-]))",
                  b"raw/" + new[:4].encode() + b"/", text)
    text = whole(old).sub(new.encode(), text)
    if rel.endswith("considered.txt"):
        out, seen = [], False
        for line in text.splitlines(keepends=True):
            if line.strip() == new.encode():
                if seen:
                    continue
                seen = True
            out.append(line)
        return b"".join(out)
    return dedupe(text, new)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="repoint every citation of a re-dated or folded record")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--move", action="store_true", help="rename OLD's files to NEW")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.exists(record(a.old)):
        print(f"no record {a.old}")
        return 1
    if os.path.exists(record(a.new)) == a.move:
        print(f"{a.new} {'is already a record' if a.move else 'is not a record; --move renames'}")
        return 1
    own = f"raw/{a.old[:4]}/{a.old}.md"
    for root in (CORPUS, OSINT):
        for rel in git(root, "grep", "-l", "-I", "-F", a.old).splitlines():
            if rel.startswith(SKIP[root]) or (not a.move and rel in (own, "lookups/raw-url-index.csv",
                                                                     "lookups/artefact-md5-index.csv")):
                continue
            path = os.path.join(root, rel)
            with open(path, "rb") as fh:
                was = fh.read()
            if not a.move and rel.endswith(LISTS) and whole(a.new).search(was):
                continue
            now = rewrite(was, a.old, a.new, rel)
            if now == was:
                continue
            print(f"  {os.path.basename(root)}/{rel}: {len(whole(a.old).findall(was))}")
            if a.apply:
                with open(path, "wb") as fh:
                    fh.write(now)
    if a.move:
        folder = os.path.join(OSINT, "raw", a.old[:4])
        for name in sorted(os.listdir(folder)):
            stem, dot, ext = name.partition(".")
            if stem == a.old:
                print(f"  raw/{a.old[:4]}/{name} -> raw/{a.new[:4]}/{a.new}{dot}{ext}")
                if a.apply:
                    git(OSINT, "mv", f"raw/{a.old[:4]}/{name}", f"raw/{a.new[:4]}/{a.new}{dot}{ext}")
    if not a.apply:
        print("nothing written; --apply writes it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
