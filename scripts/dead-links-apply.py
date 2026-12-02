#!/usr/bin/env python3
r"""dead-links-apply.py — mend the catalogue's dead source links in `raw/`, before the sweep cycle.

*(Bill, 2026-12-02.)* One poll runs the night: 20:00 to 21:00 is the dead-link hour
(`link-check.py run`), then this, then the sweep cycle, then `/cycle`. There is one agent and
`C:\OSINT` is its evidence store, so a confirmed dead link is mended here and now, not sent
anywhere as a note.

For each row of the batch (`link-check.py batch`, `logs/link-dead/<date>.csv`), in the record
`raw/**/<slug>.md`, and only where its `url:` still equals the row's URL:

- `archive` is a URL: `url` becomes the archive; `url_note` states the dead original.
- `archive` is `none`: `url` stays; `url_note` states the dead link.

An existing `url_note` keeps its text and the statement is appended. Then
`raw-url-index.py --rebuild` and `--lint`, and two commits, each of its own paths only, each
pushed: the batch in CORPUS, the records and the index in `C:\OSINT`. No model turn.

    python scripts/dead-links-apply.py                     # batch what is owed, then mend it
    python scripts/dead-links-apply.py --batch FILE        # mend an existing batch
    python scripts/dead-links-apply.py ... --dry-run       # count only; write nothing

Exit 0 mended or nothing owed; 1 a step failed (the line says which; the night goes on).
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT = os.environ.get("CORPUS_OSINT_MIRROR", r"C:\OSINT")
BATCHES = os.path.join(ROOT, "logs", "link-dead")
PUBLIC = os.path.join("outputs", "catalogue", "dead-links.csv")
INDEX = os.path.join("lookups", "raw-url-index.csv")
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
KEY = re.compile(r"^(url|url_note):(.*)$")


def sh(args: list[str], cwd: str, stdin: str | None = None) -> tuple[int, str]:
    p = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return p.returncode, (p.stdout + p.stderr).strip()


def rows(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def statement(r: dict) -> str:
    when = (f"{r['code']}, checked {r['first_fail']} and {r['last_fail']}" if not r["code"].isdigit()
            else f"{r['code']} on {r['first_fail']} and {r['last_fail']}")
    if r.get("archive", "none") != "none":
        return f"Original URL {r['url']} dead ({when}); url is the Wayback Machine copy"
    return f"Link dead ({when}); no archived copy found"


def mend(path: str, r: dict) -> str:
    """`mended`, or why the record was left alone."""
    raw = open(path, "rb").read().decode("utf-8")
    # Each line keeps its own ending: a record can mix CRLF and LF (2026-12-02, one in 197).
    parts = re.findall(r"[^\n]*\n|[^\n]+$", raw)
    lines = [x.rstrip("\r\n") for x in parts]
    ends = [x[len(y):] for x, y in zip(parts, lines)]
    if not lines or lines[0].strip() != "---":
        return "no frontmatter"
    try:
        end = lines.index("---", 1)
    except ValueError:
        return "no frontmatter end"
    at: dict[str, int] = {}
    for i in range(1, end):
        m = KEY.match(lines[i])
        if m:
            at[m.group(1)] = i
    if "url" not in at:
        return "no url"
    val = lines[at["url"]].split(":", 1)[1]
    url = yaml.safe_load(val) if val.strip() else ""
    if str(url).strip() != r["url"]:
        return "url already changed"
    note = statement(r)
    if "url_note" in at:
        val = lines[at["url_note"]].split(":", 1)[1].strip()
        if not val or val[0] in "|>":
            return "block url_note"
        old = str(yaml.safe_load(val)).rstrip()
        if note in old:      # a re-run over the same batch: `url` stays where there is no archive
            return "already noted"
        note = (old if old.endswith(".") else old + ".") + " " + note
    q = "url_note: " + json.dumps(note, ensure_ascii=False)
    if "url_note" in at:
        lines[at["url_note"]] = q
    else:
        lines.insert(at["url"] + 1, q)
        ends.insert(at["url"] + 1, ends[at["url"]])
    if r.get("archive", "none") != "none":
        lines[at["url"]] = f"url: {r['archive']}"
    open(path, "wb").write("".join(x + e for x, e in zip(lines, ends)).encode("utf-8"))
    return "mended"


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if "--batch" in argv:
        path = argv[argv.index("--batch") + 1]
        todo = rows(path)
    else:
        code, out = sh([sys.executable, "scripts/link-check.py", "owed"], ROOT)
        if code == 0:
            print("dead links: none owed")
            return 0
        if code != 1:
            print(f"dead links: owed check failed · {out.splitlines()[-1] if out else code}")
            return 1
        if dry:
            print(f"dead links: would batch and mend · {out}")
            return 0
        path = os.path.join(BATCHES, f"{dt.date.today().isoformat()}.csv")
        before = len(rows(path))
        code, out = sh([sys.executable, "scripts/link-check.py", "batch"], ROOT)
        todo = rows(path)[before:]
        if code != 0 or not todo:
            print(f"dead links: batch failed · {out.splitlines()[-1] if out else code}")
            return 1
        rel = os.path.relpath(path, ROOT)
        sh(["git", "add", "--", rel, PUBLIC], ROOT)
        code, out = sh(["git", "commit", "-q", "-m", f"Links: dead batch {os.path.basename(path)[:-4]}{TRAILER}",
                        "--", rel, PUBLIC], ROOT)
        if code != 0:
            print(f"dead links: CORPUS commit failed · {out[-200:]}")
            return 1
        sh(["git", "push", "-q"], ROOT)

    files = {os.path.splitext(os.path.basename(f))[0]: f
             for f in glob.glob(os.path.join(VAULT, "raw", "**", "*.md"), recursive=True)}
    tally: dict[str, int] = {}
    changed: list[str] = []
    for r in todo:
        f = files.get(r["slug"])
        why = "no record" if not f else ("mended" if dry else mend(f, r))
        tally[why] = tally.get(why, 0) + 1
        if why == "mended" and not dry:
            changed.append(os.path.relpath(f, VAULT))
    summary = ", ".join(f"{k} {v}" for k, v in sorted(tally.items()))
    if dry or not changed:
        print(f"dead links: {len(todo)} rows · {summary}" + (" (dry run)" if dry else ""))
        return 0
    code, out = sh([sys.executable, "scripts/raw-url-index.py", "--rebuild"], VAULT)
    lint, lout = sh([sys.executable, "scripts/raw-url-index.py", "--lint"], VAULT)
    if code != 0 or lint != 0:
        print(f"dead links: records mended, index NOT clean · {(out + lout)[-200:]} · nothing committed")
        return 1
    paths = "\n".join([*changed, INDEX]) + "\n"   # from stdin: a long batch overruns a command line
    sh(["git", "add", "--pathspec-from-file=-"], VAULT, paths)
    msg = (f"Dead links mended: {len(changed)} records from {os.path.basename(path)}\n\n"
           f"Archive copy in url where one exists, the dead link stated in url_note; {summary}. "
           f"URL index rebuilt.{TRAILER}")
    code, out = sh(["git", "commit", "-q", "-m", msg, "--pathspec-from-file=-"], VAULT, paths)
    if code != 0:
        print(f"dead links: vault commit failed · {out[-200:]}")
        return 1
    sh(["git", "push", "-q"], VAULT)
    print(f"dead links: {len(changed)} mended · {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
