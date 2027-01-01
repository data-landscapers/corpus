#!/usr/bin/env python3
"""lint-ruling-notes.py — no internal ruling note "(Bill, date)" in a published data file.

    python scripts/lint-ruling-notes.py           # fail on any, naming the file
    python scripts/lint-ruling-notes.py --fix     # strip them, leaving the sentence they ended

Housekeeping 310. The notes belong to rulebooks and code; in `budgets/*.csv` and the data files under
`outputs/` a reader meets them. `study-update.py log` strips one from a history note as it writes, so
what this finds came by another way. `site/` is not read: a dated edition is never revised.
"""
import re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTE = re.compile(r" ?\((?:Bill|ruled by Bill|Bill's ruling),? (?:\d{4}-\d\d-\d\d|messages?\b|messages-for-bill\b|bill-notes\b)[^()\n]*\)")
FILES = ["budgets/*.csv", "outputs/*.csv", "outputs/*.json", "outputs/*.jsonl", "outputs/*.md"]


def strip(text: str) -> str:
    return NOTE.sub("", text)


def main(argv: list[str]) -> int:
    fix, found = "--fix" in argv, 0
    names = subprocess.run(["git", "grep", "-l", "-I", "Bill", "--", *FILES], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    for name in names:
        path = ROOT / name
        body = path.read_bytes().decode("utf-8")
        n = len(NOTE.findall(body))
        if not n:
            continue
        found += n
        print(f"lint-ruling-notes: {'stripped' if fix else 'FAIL -'} {n} in {name}")
        if fix:
            path.write_bytes(strip(body).encode("utf-8"))
    if not found:
        print("lint-ruling-notes: ok")
    return 1 if found and not fix else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
