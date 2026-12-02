#!/usr/bin/env python3
r"""dead-links-send.py — send the night's confirmed dead links to OSINT before its sweep cycle.

*(Bill, 2026-12-02.)* One poll runs the night in order: 20:00 to 21:00 is the dead-link hour
(`link-check.py run` in large slices), then this, then OSINT's sweep cycle, then CORPUS's
`/cycle`. Sent at 21:00, a batch is in `osint-notes.md` when the sweep cycle drains its notes
as its first act, so OSINT mends the links the same night. `CYCLE.md` step 1b stays as the
catch-up for anything confirmed after this ran.

No model turn: it is `link-check.py batch`, then the `[ACT]` note `link-check.py`'s docstring
describes, written from a template, then two commits, each of its own paths only, each pushed.

    python scripts/dead-links-send.py            # send if owed; one line either way
    python scripts/dead-links-send.py --dry-run  # say what it would send; write nothing

Exit 0 sent or nothing owed; 1 a step failed (the line says which; the night goes on).
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.environ.get("CORPUS_OSINT_XFER", r"C:\corpus-osint-xfer")
NOTES = os.path.join(SHARE, "osint-notes.md")
BATCHES = os.path.join(ROOT, "logs", "link-dead")
PUBLIC = os.path.join("outputs", "catalogue", "dead-links.csv")
NEXT = re.compile(r"\*\*The next note takes (\d+)\.\*\*")
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"


def sh(args: list[str], cwd: str) -> tuple[int, str]:
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return p.returncode, (p.stdout + p.stderr).strip()


def rows(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def note(n: int, day: str, added: list[dict]) -> str:
    k = len(added)
    archived = sum(1 for r in added if r.get("archive", "none") != "none")
    return (
        f"\n### {n}. `[ACT]` Dead source links: batch of {k} records\n\n"
        f"*Raised by CORPUS {day}, at the poll's dead-link hour.*\n\n"
        f"**{n}** [ACT] ({day}) - **{k} catalogue records link to a source that has gone.** "
        f"Each failed with a 404, 410 or dead domain on two checks at least a week apart. "
        f"{archived} {'has' if archived == 1 else 'have'} an archived copy and "
        f"{k - archived} {'does' if k - archived == 1 else 'do'} not.\n\n"
        f"Affects: `site/catalogue/`, whose entries link readers to these URLs. "
        f"The batch is `C:\\CORPUS\\logs\\link-dead\\{day}.csv`.\n\n"
        "**The fix**: where a row's `archive` is a URL, put it in the record's `url` and keep the old URL "
        "in `url_note`. Where `archive` is `none`, record the dead link in `url_note` and leave `url` alone. "
        "A changed row drops out of the catalogue's link set, so the batch closes itself.\n"
    )


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    code, out = sh([sys.executable, "scripts/link-check.py", "owed"], ROOT)
    if code == 0:
        print("dead links: none owed")
        return 0
    if code != 1:
        print(f"dead links: owed check failed · {out.splitlines()[-1] if out else code}")
        return 1
    if dry:
        print(f"dead links: would send · {out}")
        return 0

    day = dt.date.today().isoformat()
    path = os.path.join(BATCHES, f"{day}.csv")
    before = len(rows(path))
    code, out = sh([sys.executable, "scripts/link-check.py", "batch"], ROOT)
    added = rows(path)[before:]
    if code != 0 or not added:
        print(f"dead links: batch failed · {out.splitlines()[-1] if out else code}")
        return 1

    rel = os.path.relpath(path, ROOT)
    code, out = sh(["git", "commit", "-q", "-m", f"Links: dead batch {day}{TRAILER}", "--", rel, PUBLIC], ROOT) \
        if sh(["git", "add", "--", rel, PUBLIC], ROOT)[0] == 0 else (1, "git add failed")
    if code != 0:
        print(f"dead links: CORPUS commit failed · {out[-200:]}")
        return 1
    sh(["git", "push", "-q"], ROOT)

    # Re-read the notes file now, never a copy held from earlier: OSINT and RESEARCH write it too.
    raw = open(NOTES, "rb").read().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    m = NEXT.search(text)
    if not m:
        print("dead links: batch committed, note NOT written · osint-notes.md has no next-note counter")
        return 1
    n = int(m.group(1))
    text = text[:m.start()] + f"**The next note takes {n + 1}.**" + text[m.end():]
    text = text.rstrip("\n") + "\n" + note(n, day, added)
    open(NOTES, "wb").write((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    code, out = sh(["git", "commit", "-q", "-m", f"Notes: osint-notes {n}, dead link batch {day}{TRAILER}",
                    "--", "osint-notes.md"], SHARE)
    if code != 0:
        print(f"dead links: note {n} written, share commit failed · {out[-200:]}")
        return 1
    sh(["git", "push", "-q"], SHARE)
    print(f"dead links: {len(added)} sent, osint-notes {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
