#!/usr/bin/env python3
r"""haiku-screen.py — Haiku reads linked claims against their held source and flags the doubtful ones.

Haiku flags; it never settles (CLAUDE.md → *Models*, R202; the trials are in `documentation/haiku-trials.md`). Sending and reading are `haiku_lib.py`.

    python scripts/haiku-screen.py trial [NAME] [--n N]   # requests for the claims already judged (R217)
    python scripts/haiku-screen.py submit NAME          # send them
    python scripts/haiku-screen.py score NAME [--wait]  # bad claims caught, sound claims flagged

One request is one claim with the text of the source it cites: whole up to `WHOLE` characters, else
the opening and the passages `cite-reread.py` finds nearest. Every prompt stays under 100,000 tokens,
above which the price is five times higher. The answer is `ok`, `loose` or `doubt`, with a reason;
`score` prints `doubt` alone, then `doubt` and `loose` together.
"""
import argparse, collections, csv, glob, importlib.util, os, pathlib, re, sys

HERE = pathlib.Path(os.path.dirname(os.path.abspath(__file__)))
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import haiku_lib as hl  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
csv.field_size_limit(10 ** 9)
WHOLE, LEAD, PASSAGES, WIDTH = 200_000, 20_000, 40, 1_500
BAD = {"overstated", "unsupported", "wrong figure"}
SYSTEM = """You screen published sentences against the source each one cites. A stronger reader checks what you flag, so a miss costs more than a false alarm, but flagging everything is useless.

Judge from the source: its record line (title, author, publisher, date published) and its text. Break the sentence into its separate facts: who, what, when, how much, how many, status, certainty. Find each in the source, then answer:

"ok": every fact is in the source or follows directly from it. All of these are ok:
- paraphrase, summary, translation, rounding, another unit for the same figure;
- a month or year that is the source's own publication date or fits it, where the text gives no other date for the fact;
- a pronoun, "the ministry" or "the law" standing for what the source is about, and the name of the country the source is about;
- "the last twelve months", "now", "already", "older" and other words that place the fact in time against today;
- for a finance row: `status unknown`, conversions, the funder's usual name, and a purpose in other words;
- for a person: anyone named as author or byline is a journalist, writer or contributing author at that publisher; the country given for an organisation; an employer the source makes plain; the year of publication;
- "none had been reported", "nothing states", "no date was given": the writer's own note that a thing was not found;
- a plain gloss of a name or number ("of five", "smartphone", "from the Dutch firm");
- a GovTech survey answer `No / Unknown` read as no.
"loose": one minor detail is not in the source, the rest is; or the text shown is passages and the fact is simply not among them.
"doubt": a fact that matters is missing from a source shown whole, or is given with a different number, date, name or title, or is stated more strongly, more widely or more certainly than the source does. A plan written as done, a draft or proposal written as law, a condition dropped, a source's allegation written as fact, and one case written as the general rule are doubt.

Where a part is named, judge only that part. Budget amounts are in whole currency units; the document may print thousands or millions.

"reason": at most 20 words, naming the fact and what the source says."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reason", "verdict"],
          "properties": {"reason": {"type": "string"}, "verdict": {"type": "string", "enum": ["ok", "loose", "doubt"]}}}


def mod(name, path):
    s = importlib.util.spec_from_file_location(name, HERE / path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def record_line(src):
    """Title, author, publisher and date from the held record; never its summary, which is Corpus's own words."""
    if not src.endswith(".md"):
        return ""
    with open(src, encoding="utf-8", errors="replace") as f:
        head = f.read(6000).split("\n---", 1)[0]
    got = [m.group(0).strip() for k in ("title", "author", "authors", "publisher", "published")
           if (m := re.search(rf"^{k}:[ \t]*\S.*$", head, re.M))]
    return "Record: " + " | ".join(got) + "\n" if got else ""


def request(c, text, cr):
    if len(text) <= WHOLE:
        shown, kind = text, "The source, whole"
    else:
        ps, _ = cr.passages(text, c["claim"], k=PASSAGES, width=WIDTH)
        shown, kind = text[:LEAD] + "\n[…]\n" + "\n[…]\n".join(ps), "The source, passages only"
    said = f"\nSaid in: {c['where']}" if c["doc_type"] in ("status", "maturity") else ""
    part = f"\nJudge only this part: {c['part']}" if c.get("part") else ""
    user = f"{record_line(c['src'])}{kind}:\n<source url=\"{c['url'][:300]}\">\n{shown}\n</source>\n\nSentence: {c['claim']}{said}{part}"
    return hl.request(c["claim_id"], SYSTEM, user, SCHEMA)


def judged():
    out = {}
    for p in ("claim-audit.csv", "claim-audit-sections.csv"):
        with open(REPO / "corpus-logs" / p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                out[r["claim_id"]] = r
    return out


def trial(a):
    ca = mod("claim_audit", "claim-audit.py")
    held, log, claims = ca.Held(), judged(), {}
    for p in glob.glob(str(REPO / "corpus-logs" / "claim-audit" / "*.claims.csv")):
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("src"):
                    claims[r["claim_id"]] = r
    ids = sorted(i for i in claims if i in log and log[i]["verdict"] != "not judgeable")
    ids = [i for i in ids if claims[i]["doc_type"] != "budget"]      # a table page cut to text cannot be judged
    if a.but:
        for n in a.but.split(","):                                   # leave out the sets the prompt was tuned on
            ids = [i for i in ids if i not in hl.collect(n)]
    if a.n:
        ids = ids[::max(1, len(ids) // a.n)][:a.n]
    ids.sort(key=lambda i: claims[i]["src"])
    lost = collections.Counter()

    def made():
        for i in ids:
            c = claims[i]
            try:
                text = ca.source_text(c, held) if os.path.exists(c["src"]) else ""
            except Exception as e:                       # one unreadable source must not end the run
                lost[type(e).__name__] += 1
                continue
            if len(text.strip()) < 80:
                lost["no text"] += 1
                continue
            yield request(c, text, ca.cr)
    hl.write(a.name, made())
    print("left out:", dict(lost))


def submit(a):
    hl.submit(a.name)


def score(a):
    log, ans = judged(), hl.collect(a.name, a.wait)
    for flags in ({"doubt"}, {"doubt", "loose"}):
        print("\nflagged:", " and ".join(sorted(flags)))
        table([(log[i], v["verdict"] in flags) for i, v in ans.items() if i in log])


def table(res):
    print(f"{'':34}{'bad':>6} {'caught':>7}   {'sound':>6} {'flagged':>8}")

    def line(name, rows):
        # a failure the repair pass read again and let stand was sound
        stood = lambda r: (r["repaired"] or "").lower().startswith("stands")
        bad = [f for r, f in rows if r["verdict"] in BAD and not stood(r)]
        good = [f for r, f in rows if r["verdict"] == "supported" or r["verdict"] in BAD and stood(r)]
        pc = lambda x: f"{100 * sum(x) / len(x):.1f}%" if x else "-"
        print(f"{name:34}{len(bad):>6} {pc(bad):>7}   {len(good):>6} {pc(good):>8}")
    line("all", res)
    for col in ("doc_type", "language", "cause"):
        for v in sorted({r[col] for r, _ in res} - {""}):
            line(f"{col}: {v}", [x for x in res if x[0][col] == v])
    for v in sorted(BAD):
        line(f"verdict: {v}", [x for x in res if x[0]["verdict"] == v])


ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["trial", "submit", "score"])
ap.add_argument("name", nargs="?", default="trial-claims")
ap.add_argument("--n", type=int)
ap.add_argument("--but", help="sets whose claims to leave out, comma-separated")
ap.add_argument("--wait", action="store_true")
if __name__ == "__main__":
    a = ap.parse_args()
    globals()[a.cmd](a)
