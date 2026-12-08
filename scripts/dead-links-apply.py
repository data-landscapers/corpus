#!/usr/bin/env python3
r"""dead-links-apply.py — mend the catalogue's dead source links in `raw/`, before the sweep cycle.

*(Bill, 2026-12-02.)* One poll runs the night: 20:00 to 21:00 is the dead-link hour
(`link-check.py run`), then this, then the sweep cycle, then `/cycle`. There is one agent and
`C:\OSINT` is its evidence store, so a confirmed dead link is mended here and now, not sent
anywhere as a note.

For each row of the batch (`link-check.py batch`, `corpus-logs/link-dead/<date>.csv`), in the record
`raw/**/<slug>.md`, and only where its `url:` still equals the row's URL:

- `archive` is a URL: `url` becomes the archive; `url_note` states the dead original.
- `archive` is `none`: `url` stays; `url_note` states the dead link.

An existing `url_note` keeps its text and the statement is appended. Then
`raw-url-index.py --rebuild` and `--lint`, and two commits, each of its own paths only, each
pushed: the batch in CORPUS, the records and the index in `C:\OSINT`. No model turn.

**The citations follow the record** *(housekeeping 113)*. A record whose `url` moved to its
archive copy is still cited by its dead original in maturity evidence, reading lists, cell
files, paragraphs and country reports, which `lint-study.py` and check G then fail. So the same
run rewrites the original to the archive copy across the tracked files of `maturity/`,
`outputs/maturity/` and `outputs/reports/` (`archived/` left alone), in its raw, decoded and
re-encoded spellings, and only where the archive copy is held and the original no longer is.
A rewrite is a link moving, not a fact: a cell paragraph that was fresh against its section
keeps its digest restamped to the new section, and a report's `record:` likewise, so nothing
reads as changed underneath. A third commit, CORPUS, of those paths only, pushed.

    python scripts/dead-links-apply.py                     # batch what is owed, then mend it
    python scripts/dead-links-apply.py --batch FILE        # mend an existing batch
    python scripts/dead-links-apply.py --relink            # every batch's archive copies, cited (backfill)
    python scripts/dead-links-apply.py ... --dry-run       # count only; write nothing

Exit 0 mended or nothing owed; 1 a step failed (the line says which; the night goes on).
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote, unquote

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import maturity_words as mw  # noqa: E402
import vault_lib  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT = os.environ.get("CORPUS_OSINT_MIRROR", r"C:\OSINT")
BATCHES = os.path.join(ROOT, "corpus-logs", "link-dead")
PUBLIC = os.path.join("outputs", "catalogue", "dead-links.csv")
INDEX = os.path.join("lookups", "raw-url-index.csv")
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
KEY = re.compile(r"^(url|url_note):(.*)$")
CITING = ("maturity", os.path.join("outputs", "maturity"), os.path.join("outputs", "reports"))
CITING_EXT = (".csv", ".md", ".jsonl", ".json")
# A URL is rewritten only where it opens and closes a markdown link, a CSV field, a JSON string
# or a list item. Not after a slash, so an archive copy (`…/web/2021…/https://…`) is never
# rewritten again; not after a space, because a record whose `url` is two URLs (AidData's
# project page and its source) is held whole, and its second half is not a citation of its own.
BEFORE, AFTER = r"(?<=[(<,\"'\[|;])", r"(?=[\s)\]\"'<>|;,]|$)"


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


def held() -> set[str]:
    """Every normalised URL a record in `raw/` holds, from the index this run has just rebuilt."""
    return {r["url_normalized"] for r in rows(os.path.join(VAULT, INDEX)) if r.get("url_normalized")}


def norm(url: str) -> str:
    return vault_lib.normalise_url(unquote(url))


def pairs(batch: list[dict], index: set[str]) -> dict[str, str]:
    """{dead original: archive copy} for the rows a citation should follow: the copy is held and
    the original is not (a second record holding the original keeps it citable)."""
    index = {unquote(u) for u in index}
    return {r["url"]: r["archive"] for r in batch
            if r.get("archive", "none") not in ("none", "") and r["url"] != r["archive"]
            and norm(r["archive"]) in index and norm(r["url"]) not in index}


def spellings(url: str) -> set[str]:
    """The ways a citation copied from the record may spell it: as held, percent-decoded, or
    re-encoded (the 2026-12-02 relink missed 24 such PDFs)."""
    plain = unquote(url)
    return {url, plain, quote(plain, safe=":/?&=#+~@!$*,;'()%")} - {""}


def report_digest():
    spec = importlib.util.spec_from_file_location(
        "report_render", os.path.join(ROOT, "scripts", "report-render.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.digest, mod.link_target


def restamp_paragraphs(issued: str, iso: str, old: str, new: str) -> bool:
    """A paragraph fresh against its section before the rewrite stays fresh after it."""
    paras = mw.read_paragraphs(issued)
    if not paras:
        return False
    with open(os.path.join(ROOT, "maturity", os.path.basename(issued), "study.json"), encoding="utf-8") as fh:
        labels = {s["label"]: s["indicator_id"] for s in json.load(fh).get("sub_indicators", [])}
    path = os.path.join(issued, mw.PARAGRAPH_FILE)
    text = open(path, "rb").read().decode("utf-8")
    moved = False
    for label, iid in labels.items():
        row = paras.get((iso, iid))
        was, now = _section(old, label), _section(new, label)
        if row and was != now and row.get("digest") == mw.digest(was):
            # In place, not through `write_paragraphs`: some files are CRLF, and the writer is LF.
            head = f"{iso},{iid},{row['stage']},"
            text, k = re.subn("^" + re.escape(head + row["digest"]) + ",",
                              lambda _: head + mw.digest(now) + ",", text, count=1, flags=re.M)
            moved |= bool(k)
    if moved:
        open(path, "wb").write(text.encode("utf-8"))
    return moved


def _section(text: str, label: str) -> str:
    """A `## ` section's body as `maturity-paragraph.py` reads it, so the digest is the same."""
    out, head, buf = {}, None, []
    for ln in text.splitlines():
        if ln.startswith("## ") and not ln.startswith("###"):
            if head is not None:
                out[head] = "\n".join(buf).strip()
            head, buf = ln[3:].strip(), []
        elif head is not None:
            buf.append(ln)
    if head is not None:
        out[head] = "\n".join(buf).strip()
    return out.get(label, "")


def relink(moves: dict[str, str], dry: bool) -> tuple[list[str], int]:
    """Rewrite every citation of a moved URL to its archive copy. (changed paths, rewrites)."""
    if not moves:
        return [], 0
    digest, link_target = report_digest()
    to: dict[str, str] = {}
    for old, new in moves.items():
        for s in spellings(old):
            to.setdefault(s, new)
            to.setdefault(link_target(s), link_target(new))
    pattern = re.compile(BEFORE + "(" + "|".join(map(re.escape, sorted(to, key=len, reverse=True)))
                         + ")" + AFTER)
    code, out = sh(["git", "ls-files", "-z", "--", *CITING], ROOT)
    files = [f for f in out.split("\0") if f.endswith(CITING_EXT) and "/archived/" not in f]
    changed, n = [], 0
    for rel in files:
        path = os.path.join(ROOT, rel)
        try:
            data = open(path, "rb").read().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "http" not in data:
            continue
        new, k = pattern.subn(lambda m: to[m.group(1)], data)
        if not k:
            continue
        n += k
        changed.append(rel)
        if dry:
            continue
        parts = rel.replace("\\", "/").split("/")
        if parts[:2] == ["outputs", "reports"] and rel.endswith(".md"):
            m = re.search(r"^record:\s*([0-9a-f]{12})\s*$", data, re.M)
            if m and m.group(1) == digest(data):
                new = new.replace(m.group(0), f"record: {digest(new)}", 1)
        open(path, "wb").write(new.encode("utf-8"))
        if (parts[:2] == ["outputs", "maturity"] and len(parts) == 4
                and re.fullmatch(r"[A-Z]{3}\.md", parts[3])):
            issued = os.path.join(ROOT, "outputs", "maturity", parts[2])
            if restamp_paragraphs(issued, parts[3][:3], data, new):
                para = "/".join(["outputs", "maturity", parts[2], mw.PARAGRAPH_FILE])
                if para not in changed:
                    changed.append(para)
    return changed, n


def commit_relink(changed: list[str], n: int, label: str) -> int:
    paths = "\n".join(changed) + "\n"
    sh(["git", "add", "--pathspec-from-file=-"], ROOT, paths)
    msg = (f"Links: {n} citations follow {label} to archive copies\n\n"
           f"Maturity evidence, reading lists, cell files and reports rewritten to the records' "
           f"Wayback copies across {len(changed)} files; paragraph digests and report records "
           f"restamped where the link was all that moved.{TRAILER}")
    code, out = sh(["git", "commit", "-q", "-m", msg, "--pathspec-from-file=-"], ROOT, paths)
    if code != 0:
        print(f"dead links: relink commit failed · {out[-200:]}")
        return 1
    sh(["git", "push", "-q"], ROOT)
    return 0


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if "--relink" in argv:
        batch = [r for f in sorted(glob.glob(os.path.join(BATCHES, "*.csv"))) for r in rows(f)]
        moves = pairs(batch, held())
        changed, n = relink(moves, dry)
        print(f"dead links: {len(moves)} archive copies, {n} citations in {len(changed)} files"
              + (" (dry run)" if dry else ""))
        if dry or not changed:
            return 0
        return commit_relink(changed, n, "every dead-link batch")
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
    moved, n = relink(pairs(todo, held()), dry=False)
    if moved and commit_relink(moved, n, os.path.basename(path)[:-4]):
        return 1
    # One line: the poll logs only the last.
    print(f"dead links: {len(changed)} mended · {summary} · {n} citations relinked in {len(moved)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
