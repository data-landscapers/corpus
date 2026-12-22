#!/usr/bin/env python3
r"""whos-who-authors.py — a source's authors as Who's Who rows, without a model.

    python scripts/whos-who-authors.py           write build/whos-who/authors.csv, report
    python scripts/whos-who-authors.py --dry     report only

`documentation/whos-who.md` → *Authors* (Bill, 2026-11-20). OSINT sets `author:` (`; `-separated)
and, where the piece states a post, `author_roles:` (`Name | Position | Organisation`) across
`raw/`, and keeps `lookups/publications.csv` (`domain,publication,kind,country`) — osint-notes
348. This turns them into rows in the cache's columns plus `slug_fixed`, which
`whos_who_lib.Resolver` takes as the organisation without matching, and `place`, the outlet's
country; `whos-who-orgs.py` and `whos-who-people.py` read them beside the cache.

- **A post the piece states wins.** An `author_roles` entry that passes the cache's position
  test bar the role word (`author_fault`), at an organisation that resolves to a catalogue tag
  or is written whole (two words or more, not ending on a connector, or an acronym), is the
  author's row, and no default row is made for that author.
- **Otherwise the default.** *Journalist* at the publication for `newspaper`, `trade` and
  `agency`; *Author* for every other kind, shown as *Contributing author* (`W.AUTHOR_SHOWN`). The publication is `publications.csv`'s name for
  the source's registrable domain, its slug `slugify(publication)` (so an outlet already
  tagged as an entity is the same body), its place the row's `country`.
- **Wire copy** whose catalogue `publisher` ends *(Xinhua)* is placed at Xinhua.
- **Repositories and platforms.** A copy on `doi.org`, PubMed Central or the like is placed
  at the journal the catalogue's `publisher` names (`journal`); a post on LinkedIn or Medium
  or a paper on ACL Anthology or arXiv gets no default row, since *Author* there reads as
  staff; nor does a copy whose `publisher` names only the repository (`ARCHIVE_NAME`).
- **A signature is not authorship.** On a `government` source, a name closing the text beside
  an office (`signatory`) issued the record and gets no default row.
- **A contributed piece is not staff work** *(Bill, 2026-12-08)*. A *Journalist* default
  row is listed in `contributed.csv`, and the page shows it as *Contributing author*, when the
  piece passes one of three tests: its URL sits in an opinion section (`SECTION`); its last
  lines carry an opinion desk's tag line, *The writer is…* or *views expressed are the
  author's* (`TAGLINE`); or its last lines describe the author by name in a post that is not
  the press's, *Dr Tuwilika Nafuka is a medical doctor…* (`bio_line`). The stored position
  stays *Journalist*, since a person's anchor hashes it (`whos-who-people.py`). First run:
  137 of 12,014 sources, a hand sample showing no staff piece among them.
- **Year** is the source's publication year, tense `holds`. No year, no row.
- **Skipped and counted:** a source whose domain has no `publications.csv` row, a wikilinked
  author with no row in Corpus's `lookups/entity-names.csv` (one with a row, `[[bill]]` on Bill's
  own pieces, is listed under its display name: bill-notes 147), a name outside 2–6 words.

Reads `raw/` for `author_roles:`, which the catalogue does not carry, and for a *Journalist*
row's closing lines. Writes `build/whos-who/authors.csv` and `contributed.csv` (untracked;
rebuilt each night by `rebuild.py` stage 2e).
"""
from __future__ import annotations

import argparse
import collections
import csv
import importlib.util
import os
import re
import sys
from pathlib import Path

import whos_who_lib as W

# Corpus's own lookup, by real path: under the workroot `lookups/` is OSINT's (build-catalogue.py).
ENTITY_DISPLAY = {r["slug"]: r["display"] for r in csv.DictReader(open(
    os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "lookups", "entity-names.csv"),
    encoding="utf-8-sig", newline=""))}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MIRROR = Path(os.environ.get("CORPUS_OSINT_MIRROR", r"C:\OSINT"))
RAW = MIRROR / "raw"
PUBLICATIONS = MIRROR / "lookups" / "publications.csv"
OUT = W.AUTHORS
JOURNALIST_KINDS = {"newspaper", "trade", "agency"}
CONNECTORS = {"and", "of", "the", "for", "in", "et", "de", "du", "des", "la", "le", "&"}
# Hosts whose tenant is the publisher (`vault_lib.MULTI_TENANT`), and second-level labels
# under a two-letter country code (`co.ke`): the registrable-domain rule OSINT keys
# `publications.csv` on.
MULTI_TENANT = ("blogspot.com", "wordpress.com", "substack.com", "medium.com", "ghost.io",
                "over-blog.com")
# Hosts that carry other people's papers: the outlet is the journal the catalogue's
# `publisher` names, its brackets and volume references cut (*BMC Health Services Research
# 21(Suppl 1):691*), not *DOI* or *National Institutes of Health*.
REPOSITORIES = {"doi.org", "nih.gov", "researchgate.net", "ssrn.com", "zenodo.org", "academia.edu",
                "semanticscholar.org", "hal.science", "osf.io", "figshare.com"}
# Platforms where anyone posts: *Author* at LinkedIn reads as an employee, so no default row.
PLATFORMS = {"linkedin.com", "medium.com", "youtube.com", "scribd.com", "x.com", "twitter.com",
             "facebook.com", "substack.com", "instagram.com", "tiktok.com",
             # Paper archives: their authors work elsewhere (claim audits 2026-12-16, 6f9ad33aee,
             # and 2026-12-22; housekeeping 293).
             "aclanthology.org", "arxiv.org", "bcu.ac.uk", "ngfrepository.org.ng", "repository.mu"}
# What a repository copy's `publisher` says when it names the repository and no journal.
ARCHIVE_NAME = re.compile(r"\b(?:arxiv|ssrn|zenodo|hal|figshare|osf|medrxiv|biorxiv|preprints?|"
                          r"researchgate|academia\.edu|semantic scholar|repository)\b", re.I)
# The office under a signature closing a government record: *Le Secrétaire Général du
# Gouvernement, Wilson GAKPETOR*. The signatory issued the record and is not its author.
OFFICE = re.compile(r"secr[ée]taire g[ée]n[ée]ral|secret[áa]rio[- ]geral|secretary[- ]general|"
                    r"porte-parole|porta-voz|spokesperson|executive director|director[- ]general|"
                    r"directeur g[ée]n[ée]ral|diret?c?tor[- ]geral|permanent secretary|"
                    r"special adviser|commissioner|\bminist(?:er|re|ro)\b|president|pr[ée]sident|"
                    r"issued by|governor|gouverneur|governador", re.I)
# A contributed piece: an opinion section in the URL, an opinion desk's tag line, or a closing
# line describing the author in a post that is not the press's. *Blog*, *analysis* and
# *features* are left out: news sites file reporting under them.
SECTION = re.compile(r"/(opinions?|opiniao|opini%c3%a3o|opiniones|op-?eds?|thought-leaders?|columnists?|commentary|viewpoints?|"
                     r"letters|tribunes?|chroniques?|guest-?(?:column|post|writer)s?)(?:/|-|$)", re.I)
TAGLINE = re.compile(r"\bthe (?:writer|author|columnist)s? (?:is|are|was|,)|writes? in (?:his|her|their) "
                     r"(?:personal|own) capacity|views expressed[^.\n]{0,80}(?:author|writer)|"
                     r"(?:are|is) the (?:author|writer)['’]s own|l['’]auteur est|cette tribune|"
                     r"opinions? exprimées", re.I)
PRESS = re.compile(r"\b(?:reporter|journalist|correspondent|editor|staff writer|news ?writer|"
                   r"journaliste|rédact)", re.I)
HONORIFIC = r"(?:Dr\.?|Prof\.?|Professor|Mr\.?|Ms\.?|Mrs\.?|Eng\.?)?\s*"
TAIL_LINES = 6
SLD = {"co", "com", "org", "net", "gov", "gouv", "edu", "ac", "or", "go", "mil", "sch", "ne", "web"}

_spec = importlib.util.spec_from_file_location("whos_who_cache", W.ROOT / "scripts" / "whos-who-cache.py")
CACHE_MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CACHE_MOD)


# A Wayback copy, `web.archive.org/web/{stamp}[id_]/{original}`: the piece belongs to the
# original's outlet, not to the Internet Archive (housekeeping 260: 116 rows credited to it).
WAYBACK = re.compile(r"^(?:[a-z]+://)?(?:www\.)?(?:web\.)?archive\.org/web/[0-9*]+[a-z_]*/(.+)$", re.I)


def registrable(url: str) -> str:
    m = WAYBACK.match((url or "").strip())
    if m:
        url = m.group(1)
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", (url or "").strip().lower())
    s = s.split("/")[0].split("?")[0].split("#")[0].split("@")[-1].split(":")[0]
    s = re.sub(r"^www\.", "", s).strip(".")
    parts = s.split(".")
    if len(parts) <= 2:
        return s
    for suf in MULTI_TENANT:
        n = suf.count(".") + 1
        if parts[-n:] == suf.split("."):
            return ".".join(parts[-(n + 1):])
    if len(parts[-1]) == 2 and parts[-2] in SLD:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def roles_in_raw() -> dict[str, list[tuple[str, str, str]]]:
    """url -> [(name, position, organisation)], from every `raw/` file's frontmatter."""
    out = {}
    for p in RAW.rglob("*.md"):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if not text.startswith("---") or "\nauthor_roles:" not in text[:6000]:
            continue
        fm = text[3:text.find("\n---", 3)]
        url = re.search(r"(?m)^url:\s*(\S+)", fm)
        block = re.search(r"(?ms)^author_roles:\s*\n((?:[ \t]+-.*\n?)+)", fm)
        if not url or not block:
            continue
        got = []
        for ln in block.group(1).splitlines():
            v = ln.strip()[1:].strip().strip('"').strip("'")
            bits = [b.strip() for b in v.split("|")]
            if len(bits) == 3 and all(bits):
                got.append(tuple(bits))
        if got:
            out[url.group(1).strip().strip("'\"")] = got
    return out


def bio_line(tail: list[str], name: str) -> bool:
    """A closing line naming the author, first or last name, as holding a post not the press's."""
    keys = {name.split()[0], name.split()[-1]}
    for line in tail:
        s = line.strip(" *_>|")
        if any(re.match(HONORIFIC + re.escape(k) + r"\b", s) for k in keys) \
                and re.search(r"\b(?:is|serves as|works as|est)\s+(?:a|an|the|un|une|le|la|currently|also)\b", s[:200]) \
                and not PRESS.search(s):
            return True
    return False


def contributed_test(url: str, path: str, name: str) -> str:
    """Which test makes the piece contributed: section, tagline, bio, or empty."""
    if SECTION.search(url):
        return "section"
    try:
        text = (MIRROR / path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    body = text.split("\n---\n", 1)[1] if "\n---\n" in text else ""
    body = re.sub(r"(?s)<!--.*?-->", "", body)
    tail = [ln for ln in body.strip().splitlines() if ln.strip()][-TAIL_LINES:]
    if TAGLINE.search("\n".join(tail)):
        return "tagline"
    return "bio" if bio_line(tail, name) else ""


def signatory(path: str, name: str) -> bool:
    """The text closes on a line opening with the name, with an office on that line or on a
    short line within two of it: a signature. A name inside a closing sentence is not one."""
    if OFFICE.search(name):          # *Gilbert Ouedraogo, Porte-parole du Gouvernement*
        return True
    try:
        text = (MIRROR / path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    body = re.sub(r"(?s)<!--.*?-->", "", text.split("\n---\n", 1)[-1])
    tail = [re.sub(r"^.*issued by:?\s*", "issued by ", W.fold(ln).strip(" *_>|#"))
            for ln in body.strip().splitlines() if ln.strip()][-TAIL_LINES - 2:]
    who = W.fold(name)
    for i, ln in enumerate(tail):
        if ln.startswith(("issued by " + who, who)):
            near = [x for x in tail[max(0, i - 2):i + 3] if len(x.split()) <= 12]
            if OFFICE.search(" ".join([ln[:120], *near])):
                return True
    return False


def author_fault(pos: str) -> str | None:
    """The cache's position test without its role word: the roles list is officeholders',
    and a piece's *Business Editor* or *Senior Lecturer* is the post it states (Bill: a
    stated post always wins). Deny-list, length and *former* still hold."""
    f = CACHE_MOD.position_fault(pos)
    return None if f == "position has no role word" else f


def journal(publisher: str) -> str:
    s = re.sub(r"\s*[\(\[][^)\]]*[\)\]]", "", publisher)
    s = re.sub(r"\s+\d[\w()., :;-]*$", "", s).strip(" ,;:-")
    return s if len(s) >= 3 else ""


def whole_org(org: str) -> bool:
    words = org.split()
    if len(words) >= 2:
        return W.fold(words[-1]).strip(",") not in CONNECTORS
    return len(org) >= 3 and org.isupper()


def build(dry: bool = False) -> int:
    cat, res = W.catalogue(), W.Resolver()
    pubs = {r["domain"]: r for r in csv.DictReader(open(PUBLICATIONS, encoding="utf-8-sig"))}
    # Distinct outlets sharing a name would fold into one body by slug. Each is named here with
    # the country that keeps the bare slug (the entity tag); the others take their country in
    # the slug (claim audit 2026-12-07, f8802fcbb0). Only true namesakes: one outlet with
    # domains in several countries (Bizcommunity) stays one body.
    namesakes = {"The Citizen": "TZA", "Daily Nation": "KEN", "The Star": "KEN"}
    roles = roles_in_raw()
    drops, rows, pieces = collections.Counter(), [], []
    for url, item in cat.items():
        if not item.get("author"):
            continue
        year = (item.get("published") or "")[:4]
        if not re.fullmatch(r"(19|20)\d\d", year):
            drops["no year"] += 1
            continue
        pub = pubs.get(registrable(url))
        names = [n.strip() for n in item["author"].split(";") if n.strip()]
        stated = {}
        for name, pos, org in roles.get(url, []):
            if author_fault(pos):
                drops["stated post fails the position test (default row instead)"] += 1
                continue
            slug, _ = res.resolve({"source_url": url, "org_as_written": org, "slug_hint": ""})
            if slug is None:
                if not whole_org(org):
                    drops["stated organisation truncated (default row instead)"] += 1
                    continue
                slug = W.EV.slugify(org)
            stated.setdefault(W.fold(name), []).append((pos, org, slug))
        for name in names:
            if "[[" in name:  # Bill's own pieces: listed under the entity's display name (bill-notes 147)
                link = re.fullmatch(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", name)
                target = link.group(1).strip() if link else name
                if target not in ENTITY_DISPLAY:
                    drops["wikilinked author with no entity name"] += 1
                    continue
                name = ENTITY_DISPLAY[target]
            if not 2 <= len(name.split()) <= 6:
                drops["name not 2-6 words"] += 1
                continue
            mine = stated.get(W.fold(name))
            if mine:
                for pos, org, slug in mine:
                    rows.append([url, name, pos, org, "", "holds", year, "", slug, ""])
                continue
            if pub is None:
                drops["domain not in publications.csv"] += 1
                continue
            if pub["domain"] in PLATFORMS:
                drops["posted on a platform, no outlet"] += 1
                continue
            outlet, place = pub["publication"], pub["country"]
            if pub["domain"] in REPOSITORIES:
                outlet, place = journal(item.get("publisher") or ""), ""
                if not outlet or ARCHIVE_NAME.search(outlet):
                    drops["repository copy with no journal named"] += 1
                    continue
            if pub["kind"] == "government" and not SECTION.search(url) and signatory(item.get("path") or "", name):
                drops["signed a government record, not its author"] += 1
                print(f"  signatory: {name} - {item.get('path')}")
                continue
            # A wire story carried by an outlet, *The Star (Xinhua)*: its bylines are the
            # wire's, not the outlet's (claim audit 2026-12-11, 4b107b7906).
            if (item.get("publisher") or "").endswith("(Xinhua)"):
                outlet, place = "Xinhua", "CHN"
            pos = "Journalist" if pub["kind"] in JOURNALIST_KINDS else "Author"
            home = namesakes.get(outlet)
            slug = W.EV.slugify(f"{outlet} {place}" if home and place and place != home else outlet)
            rows.append([url, name, pos, outlet, "", "holds", year, "", slug, place])
            if pos == "Journalist":
                test = contributed_test(url, item.get("path") or "", name)
                if test:
                    pieces.append([url, slug, test])
    print(f"{len(rows)} author rows from {len({r[0] for r in rows})} sources; "
          f"{sum(1 for r in rows if r[2] not in W.AUTHOR_POSITIONS)} with a stated post; "
          f"{len({r[8] for r in rows})} organisations")
    print(f"{len({p[0] for p in pieces})} contributed pieces shown as Contributing author: "
          + ", ".join(f"{k} {v}" for k, v in collections.Counter(p[2] for p in pieces).most_common()))
    for k, v in drops.most_common():
        print(f"  skipped {v:5d}  {k}")
    if not dry:
        W.write_csv(OUT, W.AUTHOR_COLS, [dict(zip(W.AUTHOR_COLS, r)) for r in rows])
        W.write_csv(W.CONTRIBUTED, W.CONTRIBUTED_COLS, [dict(zip(W.CONTRIBUTED_COLS, p)) for p in pieces])
        print(f"wrote {OUT.relative_to(W.ROOT)}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    return build(ap.parse_args(argv).dry)


if __name__ == "__main__":
    sys.exit(main())
