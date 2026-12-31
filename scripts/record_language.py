#!/usr/bin/env python3
"""record_language.py — the language each record in `raw/` is written in (strategic review 9, R222).

    python scripts/record_language.py            the spread by language, from the cache
    python scripts/record_language.py --test     the detector against every `language:` the store states

`languages(rows)` returns `{slug: code}` for `build-catalogue.py`, which publishes it as `language`.
A record's own `language:` is used where it is a two-letter code. Otherwise the held body is read:
its script settles Arabic, Amharic, Chinese and the like, and its commonest small words settle the
rest. A body too short to say, or in a language with no word list here, is left blank: blank means
not established, never English.

A document in two languages takes the one with more of the text. The body is what the store holds,
so a translated summary of an Arabic page reads as English.

Bodies are read once. `outputs/catalogue/record-language.csv` keeps slug, file time and code, and only
a new or changed file is opened. Delete it after changing the word lists.
"""
from __future__ import annotations

import collections
import csv
import os
import re
import sys

import vault_lib as V

CACHE = os.path.join(V.ROOT, "outputs", "catalogue", "record-language.csv")
NAMES = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "lookups", "languages.csv")
READ = 60_000      # characters of the file: past the longest frontmatter and well into the body
SCRIPTS = [("ar", "\u0600-\u06ff"), ("am", "\u1200-\u137f"), ("ru", "\u0400-\u04ff"), ("ko", "\uac00-\ud7af"),
           ("ja", "\u3040-\u30ff"), ("zh", "\u4e00-\u9fff"), ("el", "\u0370-\u03ff"), ("he", "\u0590-\u05ff")]
WORDS = {k: frozenset(v.split()) for k, v in {
    "en": "the and of to in is for that with was by on are from has have this which it as be at an its will",
    "fr": "le la les des et du un une est pour dans par sur au aux qui que avec sont ce cette en de il ses plus",
    "pt": "o os as do da dos das em para com por um uma que no na nos nas não são ao de e se mais pela pelo",
    "es": "el la los las del y en que un una para con por es se su al como más lo de no sus está este",
    "sw": "ya wa na kwa ni za katika la cha kuwa hii hiyo wake pia huo kama yake hizo au ili huu vya mwa",
    "so": "iyo oo ka ku ee ah in uu ay waa la soo waxaa si loo ayaa u kale leh dalka",
    "de": "der die und das den von zu mit ist für auf im ein eine des dem nicht sich auch bei als wird",
    "it": "il di che la e per un una sono con del della nel dei delle gli non si da le al come",
    "nl": "de het een van en in is op te dat voor met zijn aan door ook niet er bij worden",
    "tr": "ve bir bu için ile da de olarak olan en gibi daha çok ise kadar sonra",
    "rw": "mu ku na ya kandi ko cyangwa bya muri n'ibindi kuri yo bwa rya iyi gahunda abantu",
    "mg": "ny sy amin'ny dia ho fa izay tamin'ny an'ny eo ary fanjakana ireo amin",
    "af": "die en van in is te het vir wat nie met op sal om dat aan",
    "ha": "da a na ta ya cewa ne ce wannan kuma ba don shi su wajen domin yin",
}.items()}


# Languages the store holds a handful of: a list of names or codes can brush against their word
# lists, so they need twice the evidence.
RARE = {"nl", "it", "tr", "ha", "rw", "mg", "af"}


def names() -> dict[str, str]:
    """{code: name}, in the order a filter lists them."""
    with open(NAMES, encoding="utf-8-sig", newline="") as fh:
        return {r["code"]: r["language"] for r in csv.DictReader(fh)}


def detect(text: str) -> str:
    """The language of a body, or "" where it does not say."""
    text = re.sub(r"https?://\S+|\[\[.*?\]\]|<[^>]+>", " ", text)
    letters = sum(ch.isalpha() for ch in text)
    if letters < 80:
        return ""
    for code, span in SCRIPTS:
        if len(re.findall(f"[{span}]", text)) > 0.4 * letters:
            return code
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", text.lower())
    if len(words) < 20:
        return ""
    count = collections.Counter(words)
    score = {k: sum(count[w] for w in ws) / len(words) for k, ws in WORDS.items()}
    best, second = sorted(score, key=score.get, reverse=True)[:2]
    floor = 0.15 if best in RARE else 0.08
    return best if score[best] >= floor and score[best] > 1.1 * score[second] else ""


def body(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as fh:
        t = fh.read(READ)
    if t.startswith("---"):
        end = t.find("\n---", 3)
        t = t[end + 4:] if end > 0 else ""
    return t


def stated(fm) -> str:
    v = str((fm or {}).get("language") or "").strip().lower()
    return v if re.fullmatch(r"[a-z]{2}", v) else ""


def languages(rows) -> dict[str, str]:
    old = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8", newline="") as fh:
            old = {r["slug"]: (r["mtime"], r["language"]) for r in csv.DictReader(fh)}
    out, keep, read = {}, [], 0
    for r in rows:
        if not r["path"].startswith("raw/") or r["d"]["ext"] != ".md":
            continue
        slug, mtime = r["d"]["slug"], str(int(float(r["d"].get("mtime") or 0)))
        if slug in old and old[slug][0] == mtime:
            lang = old[slug][1]
        else:
            read += 1
            try:
                lang = detect(body(os.path.join(V.ROOT, r["path"])))
            except OSError:
                lang = ""
        keep.append((slug, mtime, lang))
        out[slug] = stated(r["fm"]) or lang
    with open(CACHE, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["slug", "mtime", "language"])
        w.writerows(sorted(keep))
    print(f"record language: {read:,} bodies read, {sum(1 for v in out.values() if not v):,} not established")
    return out


def main() -> int:
    rows = V.load_index(auto=False)
    if "--test" in sys.argv:
        pairs = collections.Counter()
        for r in rows:
            if r["path"].startswith("raw/") and r["d"]["ext"] == ".md" and stated(r["fm"]):
                pairs[(stated(r["fm"]), detect(body(os.path.join(V.ROOT, r["path"]))))] += 1
        n = sum(pairs.values()); same = sum(v for (a, b), v in pairs.items() if a == b)
        blank = sum(v for (a, b), v in pairs.items() if not b)
        print(f"{n:,} records state a language: {same:,} agree, {blank:,} blank, {n - same - blank:,} differ")
        for (a, b), v in pairs.most_common():
            if a != b: print(f"  stated {a} detected {b or '-'}: {v}")
        return 0
    print(collections.Counter(languages(rows).values()).most_common())
    return 0


if __name__ == "__main__":
    sys.exit(main())
