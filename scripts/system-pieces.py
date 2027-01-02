#!/usr/bin/env python3
"""system-pieces.py — read held records for pieces of public sector systems (documentation/sector-systems.md → *Pieces*).

Run from `scripts/.workroot/`.

    python scripts/system-pieces.py --nightly               # take last night's answers, send tonight's records
    python scripts/system-pieces.py --offers                # what a session could confirm
    python scripts/system-pieces.py --country ISO3 ...      # prep/sector-systems/ISO3-pieces.md, what a collector starts from
    python scripts/system-pieces.py                         # records unread, by batch and in all
    python scripts/system-pieces.py --packet [--sample N] [--size 50] [--name NAME]
                                                            # prep/system-pieces/{NAME}/packet-NN.md
    python scripts/system-pieces.py --haiku NAME [--sample N]   # the unread records to Haiku, one a request; again, to read the answers
    python scripts/system-pieces.py --check NAME            # test pieces-NN.json against the records
    python scripts/system-pieces.py --take NAME             # add checked pieces to the holding file, mark read
    python scripts/system-pieces.py --join [--dry-run]      # retry every held piece against the rows

A **piece** is one system named in one record: name, country and whatever else that record says of it,
with the words that say so. The words stay in `prep/system-pieces/`: this repository is public. It joins a row when its country and one of its names match the row's
`system_name`, `other_names`, or an alias in `lookups/system-aliases.csv`. A joined piece fills only
cells that are blank; where it disagrees with a filled cell the disagreement is recorded and the cell
stands. The holding file keeps every piece, joined or not, so each filled cell has its own source:
`outputs/datasets/sector-systems/pieces-{sector}.csv`, `system_id` blank until it joins, `filled` naming the cells.

**A piece Haiku read fills nothing** (R202): what it could fill is named in `offered`. A session that has
read the record changes its `reader` from `haiku` to `confirmed`, and the next `--join` fills the row, or
to `refused`, and the offer is dropped.

A record is a candidate if it carries `dpi.mis` and its title or summary is about the sector: health, or
`--sector education`. For `--sector identity` every `dpi.id` record is one, and any other whose title or summary is about it; for `--sector agriculture` and `--sector finance`, any record about it, whatever its class. Each sector has its own brief and holding file, and joins only its own rows. A record is read once a sector: `considered-{sector}.txt` holds what has been read.
"""
import argparse, collections, csv, datetime, json, os, pathlib, random, re, sys

HERE = pathlib.Path(os.path.dirname(os.path.abspath(__file__)))   # not resolve(): the junction must stand
sys.path.insert(0, str(HERE))
import datasets_lib as dl  # noqa: E402
import haiku_lib as hl  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PUBLISHED = ("health", "education", "identity", "agriculture", "finance")     # as in dataset-systems.py
SECTOR = "health"          # `--sector` changes it, and with it everything use() sets
ALIASES = dl.ROOT / "lookups" / "system-aliases.csv"
REGISTERS = dl.ROOT / "lookups" / "system-registers.csv"
WORK = dl.ROOT / "prep" / "system-pieces"
FACTS = ["system_type", "status", "sites_connected", "sites_date", "product", "owner", "manager", "supplier",
         "implementer", "funder", "start_year", "service_level", "update_frequency", "data_held", "record_level"]
HEALTH = re.compile(r"health|hospital|clinic|patient|dhis|openmrs|\bhmis|santé|sanitaire|saúde|sanitári|medical|medicin|"
                    r"médic|pharma|vaccin|disease|maladie|\bhiv|\be[mh]r\b|e-?health|esanté|صح", re.I)
EDUCATION = re.compile(r"\beducation|\bschools?\b|pupil|student|learner|teacher|universit|\bexams?\b|examination|scolaire|éducation|élève|"
                       r"enseign|étudiant|\bescola|educação|\balunos?\b|estudant|ensino|\bN?EMIS\b|\bSIGE\b|educación|تعليم|مدرس|"
                       r"تلاميذ|طلاب|جامع", re.I)
IDENTITY = re.compile(r"passport|passeport|passaporte|\bvisas?\b|e-?visa|border (control|management)|immigration|e-?gates?\b|advance passenger|"
                      r"driv\w+.licen|permis de conduire|carta de condução|number plate|vehicle regist|carte grise|voter|biometri|biométri|"
                      r"\bsim\b.{0,30}regist|civil regist|[ée]tat.civil|registo civil|birth regist|national id\b|identity card|digital id\b|"
                      r"e-?signature|signature électronique|\bpki\b|e-?kyc|refugee regist|جواز|الهوية|بطاقة|الحالة المدنية|رخصة", re.I)
# wide on purpose: agriculture records carry any class, and Haiku reads 2,000 for about US$0.50
AGRICULTURE = re.compile(r"agricultur|\bagri-?(?!gator)\w*|agropec|agropast|agro-?(?!w\b)\w+|\bfarm(er|ers|ing|s|land)?\b|smallholder|livestock|\bcattle\b|veterinar|vétérinaire|"
                         r"\banimal (health|disease|identif|resource|traceab)|élevage|bétail|pecuári|fisher(y|ies|men)|\bfishing\b|aquacultur|\bpêche|\bpescas?\b|vessel monitoring|"
                         r"fertili[sz]er|engrais|fertilizante|\bseeds? (certif|subsid|distrib|system)|semences|pesticide|phytosanit|\bephyto|plant health|irrigat|\bcocoa\b|\bcacao\b|"
                         r"\bcoffee\b|\bEUDR\b|deforestation regulation|warehouse receipt|commodity exchange|crop (monitor|insur|yield|product)|locust|food (security|reserve)|grain reserve|"
                         r"sécurité alimentaire|segurança alimentar|producteurs agricoles|paysan|"
                         r"\blands? (regist|admin|titl|record|inform|govern|tenure|manage|use plan|commission|bank|survey|alloc|transact|reform|right|deed|owner|certif|authority|portal|digit|polic|cadast|sector|servic)\w*|"
                         r"\b(titles?|deeds?) (regist|office|bureau)\w*|title deeds?|ministry of lands?|cadast\w+|foncier\w*|foncière\w*|registr?o predial|\bterras\b|\bland parcels?\b|parcellaire|parcelles?\b|"
                         r"\be-?lands?\b|ardhi|زراع|فلاح|مزارع|ثروة حيوانية|بيطر|سمك|أسماك|عقاري|أراضي|الأراضي|المساحة", re.I)
# public money: planning, raising, spending, paying, accounting for it, and auditing it
FINANCE = re.compile(r"\bcustoms\b|douan|aduan|alf[âa]nd|asycuda|sydonia|\bsigtas\b|\bifmi?s\b|\bsigfip\b|\bgifmis\b|\be-?sistafe\b|\bsysbudget\b|free ?balance|\bdmfas\b|\bsygade\b|meridian|single window|guichet unique|janela [úu]nica|cargo track|\bectn\b|\bbesc\b|"
                     r"\btax(es|ation|payers?)?\b|\bvat\b|fiscal\w*|\bimp[ôo]ts?\b|impostos?|tribut[áa]ri|\btva\b|contribuable|contribuinte|revenue (auth|admin|collect|mobili|service|assur|department|board)\w*|e-?invoic\w*|factur\w+ [ée]lectroni\w+|fatura\w* eletr\w+|e-?filing|excise|"
                     r"(e-?|electronic |public |government )procur\w*|march[ée]s publics|contrata[çc][ãa]o p[úu]blica|passation|\btenders?\b|treasury|tr[ée]sor\b|tesouro|single account|public financ\w*|financial management|finances publiques|finan[çc]as p[úu]blicas|\bbudget\w*|or[çc]ament\w*|"
                     r"payroll|civil serv(ice|ants?)|public servants?|ghost workers?|fonction publique|fonctionnaires?|fun[çc][ãa]o p[úu]blica|\bsolde\b|public invest\w*|investissements? publics?|public debt|debt manag\w*|dette publique|d[íi]vida p[úu]blica|aid manag\w*|state (assets?|property|owned)|patrimoine de l|"
                     r"supreme audit|auditor.general|audit office|court of (audit|account)s?|cour des comptes|tribunal de contas|internal audit|inspection g[ée]n[ée]rale|government (payment|receipt)s?|non-tax|e-?citizen|property (tax|rate)\w*|municipal (financ|revenue)\w*|county revenue|local (government )?revenue|"
                     r"جمارك|الجمركي|ضريب|ضرائب|الفاتورة|فوترة|الميزانية|الموازنة|الخزينة|الصفقات|المشتريات|المالية العامة|الأجور|النافذة الواحدة|ديوان المحاسبة", re.I)
NEAR = re.compile(r"\b(systems?|système|sistema|platforms?|plateforme|plataforma|software|logiciel|DHIS ?2?|OpenMRS|"
                  r"e-?ID|CRVS|PKI|ABIS|AFIS|BVAS|proGres|MIDAS|PISCES|e-?[Vv]isa|e-?KYC|database|base de données|fichier|"
                  r"I?FMI?S|GIFMIS|ASYCUDA|SYDONIA\w*|SIGTAS|DMFAS|SYGADE|e-?SISTAFE|SIG\w{2,6}|single window|guichet unique|e?LMIS|HMIS|EMR|EHR|\w*[AL]IMS?|cadastr\w*|e-?[Vv]oucher|ePhyto|\w*EMIS|SIGE|StatEduc|registry|registre|dashboard|portal|digiti[sz]ed|module|interoperab\w+|نظام|منصة)\b")
WHOLE, WINDOW = 9000, 450


def use(sector):
    """A sector's own files, brief and record pattern. The rows are the one master's."""
    global SECTOR, NAME, BASE, HELD, SEEN, BRIEF, HEAD, SUBJECT, NIGHTLY, PREP, FACTS
    health = sector == "health"
    SECTOR, NAME = sector, "sector-systems" if sector in PUBLISHED else f"sector-systems-{sector}"   # built apart (R204)
    BASE, PREP = dl.DATASETS / NAME, dl.ROOT / "prep" / ("sector-systems" if health else f"sector-systems-{sector}")
    HELD, SEEN = BASE / f"pieces-{sector}.csv", BASE / f"considered-{sector}.txt"
    BRIEF = dl.ROOT / "lookups" / ("system-pieces-brief.md" if health else f"system-pieces-brief-{sector}.md")
    SUBJECT, NIGHTLY = {"health": HEALTH, "education": EDUCATION, "identity": IDENTITY, "agriculture": AGRICULTURE, "finance": FINANCE}[sector], "nightly-" if health else f"{sector}-nightly-"
    if sector in ("identity", "agriculture", "finance") and "people_registered" not in FACTS:
        FACTS = FACTS + ["people_registered", "people_date"] + (["items_registered", "items_unit", "items_date"] if sector in ("agriculture", "finance") else [])
    HEAD = ["slug", "published", "country", "system_name", "other_names"] + FACTS + ["reader", "system_id", "filled", "offered", "differs"]


def norm(s):
    return re.sub(r"[^a-z0-9؀-ۿ]+", "", str(s).lower())


def flat(s):
    return re.sub(r"[\s*_>|\\]+", " ", s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')).lower()


def records():
    import vault_lib
    out = {}
    for r in vault_lib.load_index(quiet=True):
        d, fm = r.get("d") or {}, r.get("fm") or {}
        if d.get("kind") != "source" or d.get("folder") != "raw":
            continue
        topics = str(fm.get("topics") or "")
        whole = SECTOR == "identity" and "dpi.id" in topics        # the class is the sector: no word test
        if SECTOR in ("health", "education") and "dpi.mis" not in topics:
            continue
        if str(fm.get("origin_status") or "").strip().lower() == "hold":
            continue
        if whole or SUBJECT.search(f"{fm.get('title', '')} {fm.get('hub_line') or ''} {fm.get('catalogue_hero') or ''}"):
            out[d.get("slug") or pathlib.Path(r["path"]).stem] = (r["path"], fm)
    return out


def body(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    return t.split("\n---", 1)[1].lstrip("-\n") if t.startswith("---") and "\n---" in t else t


def cut(t):
    """The record whole, or the passages round each word that can name a system, up to WHOLE characters."""
    if len(t) <= WHOLE:
        return t.strip()
    spans = []
    for m in NEAR.finditer(t):
        a, b = max(0, m.start() - WINDOW), min(len(t), m.end() + WINDOW)
        if spans and a <= spans[-1][1]:
            spans[-1][1] = b
        else:
            spans.append([a, b])
    # the densest passages first, then back in page order
    spans.sort(key=lambda s: -len(NEAR.findall(t[s[0]:s[1]])) / (s[1] - s[0]))
    keep, n = [], 0
    for a, b in spans:
        b = min(b, a + 2500)
        if n + b - a > WHOLE:
            break
        keep.append((a, b))
        n += b - a
    return "\n[…]\n".join(t[a:b].strip() for a, b in sorted(keep)) or t[:WHOLE]


def seen():
    return set(SEEN.read_text(encoding="utf-8").splitlines()) if SEEN.exists() else set()


def rows_of(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def packet(a):
    have = seen()
    todo = {s: r for s, r in sorted(records().items()) if s not in have}
    slugs = list(todo)
    if a.sample:
        slugs = sorted(random.Random(236).sample(slugs, min(a.sample, len(slugs))))
    out = WORK / a.name
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for i in range(0, len(slugs), a.size):
        part = []
        for s in slugs[i:i + a.size]:
            path, fm = todo[s]
            part.append(f"\n\n===== {s}\n{fm.get('title', '')} | {fm.get('publisher', '')} | {fm.get('published', '')} | "
                        f"{fm.get('places', '')}\n\n{re.sub(chr(10) + '{2,}', chr(10), cut(body(path)))}")
        text = "".join(part)
        total += len(text)
        (out / f"packet-{i // a.size + 1:02d}.md").write_text(text.strip() + "\n", encoding="utf-8")
    (out / "slugs.txt").write_text("\n".join(slugs) + "\n", encoding="utf-8")
    print(f"{out.relative_to(dl.ROOT)}: {len(slugs)} record(s), {total:,} characters, about {total // 4:,} tokens")


def haiku(a):
    """Send the set, or read its answers into pieces-01.json. Haiku extracts; --check tests every quote (R202)."""
    out = WORK / a.haiku
    if (hl.WORK / a.haiku / "batches.txt").exists():
        slugs = (out / "slugs.txt").read_text(encoding="utf-8").splitlines()
        ans = hl.collect(a.haiku, wait=True)
        ps = [dict(p, slug=slugs[int(i[1:])]) for i, v in ans.items() for p in v["pieces"]]
        (out / "pieces-01.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8")
        short = [s for n, s in enumerate(slugs) if f"r{n}" not in ans]
        print(f"{len(ps)} piece(s) from {len(ans)} record(s); {len(short)} record(s) unanswered")
        if short:                                    # an unanswered record was not read
            (out / "slugs.txt").write_text("\n".join(s for s in slugs if s not in short) + "\n", encoding="utf-8")
        return
    recs = records()
    if (out / "slugs.txt").exists():
        slugs = (out / "slugs.txt").read_text(encoding="utf-8").splitlines()
    else:
        slugs = sorted(set(recs) - seen())
        if a.sample:
            slugs = sorted(random.Random(236).sample(slugs, min(a.sample, len(slugs))))
        out.mkdir(parents=True, exist_ok=True)
        (out / "slugs.txt").write_text("\n".join(slugs) + "\n", encoding="utf-8")
    text = {"type": "string"}
    piece = {"type": "object", "additionalProperties": False, "properties": {k: text for k in ["system_name", "country", "other_names"] + FACTS + ["quote"]}}
    # the API refuses a schema with many optional fields as too complex: education, with four more, requires all
    piece["required"] = ["system_name", "country", "quote"] if SECTOR == "health" else list(piece["properties"])
    schema = {"type": "object", "additionalProperties": False, "required": ["pieces"],
              "properties": {"pieces": {"type": "array", "items": piece}}}
    brief = BRIEF.read_text(encoding="utf-8")

    def made():
        for n, s in enumerate(slugs):
            path, fm = recs[s]
            yield hl.request(f"r{n}", brief, f"{fm.get('title', '')} | {fm.get('publisher', '')} | {fm.get('published', '')} | "
                             f"{fm.get('places', '')}\n\n{cut(body(path))}", schema, effort="medium", max_tokens=12000)
    hl.write(a.haiku, made())
    hl.submit(a.haiku)


def load(name):
    out = []
    for p in sorted((WORK / name).glob("pieces-*.json")):
        out += json.loads(p.read_text(encoding="utf-8"))
    return out


def checked(name):
    """The pieces that pass, and a line for each that does not."""
    recs, slugs = records(), set((WORK / name / "slugs.txt").read_text(encoding="utf-8").splitlines())
    with open(dl.ROOT / "lookups" / "countries.csv", encoding="utf-8-sig") as f:
        isos = {r["iso-3"] for r in csv.DictReader(f)}
    types = {r["system_type"] for r in rows_of(dl.ROOT / "lookups" / "system-types.csv") if r["sector"] == SECTOR}
    values = {m["column"]: {v.strip() for v in m["values"].split(";")} for m in dl.metadata(NAME)}
    values.update({c: dl.sector_values(NAME, c).get(SECTOR, set()) for c in ("service_level", "data_held")})
    status = values["status"]
    good, bad, bodies = [], [], {}
    for p in load(name):
        s, who = p.get("slug", ""), f"{p.get('slug')} | {p.get('system_name')}"
        if "education_level" in p:      # a set sent before 2 January 2027, under the old names
            p = dict(p, service_level=p["education_level"], record_level=str(p.get("record_level") or "").replace("School totals", "Site totals"),
                     update_frequency="Each term or quarter" if p.get("update_frequency") == "Each term" else p.get("update_frequency"))
        p = {k: str(p.get(k) or "").strip() for k in HEAD + ["quote"]}
        p["system_type"] = "|".join(x for x in p["system_type"].split("|") if x in types)
        for c in ("service_level", "update_frequency", "data_held", "record_level", "items_unit"):
            if c not in values or c not in p:
                continue
            p[c] = "|".join(x for x in p[c].split("|") if x in values[c])
        p["reader"] = "haiku" if (hl.WORK / name / "batches.txt").exists() else "sonnet"
        why = ("record not in this batch" if s not in slugs else "unknown field value" if p["status"] and p["status"] not in status
               else "country" if p["country"] not in isos or p["country"][0] == "X"
               else "no name or quote" if not p["system_name"] or len(p["quote"]) < 15
               else "sites not a number" if p["sites_connected"] and not p["sites_connected"].isdigit()
               else "people not a number" if p.get("people_registered") and not p["people_registered"].isdigit()
               else "items not a number" if p.get("items_registered") and not p["items_registered"].isdigit() else "")
        if not why:
            if s not in bodies:
                bodies[s] = flat(body(recs[s][0]))
            if any(flat(q).strip(" .") not in bodies[s] for q in p["quote"].split("[…]") if q.strip()):
                why = "quote not in the record"
            elif not any(norm(n) and norm(n) in norm(bodies[s]) for n in [p["system_name"]] + p["other_names"].split("|")):
                why = "name not in the record"
        if why:
            bad.append(f"{why}: {who}")
        else:
            p["published"] = str(recs[s][1].get("published") or "")
            good.append(p)
    return good, bad


def matcher(rows):
    key = collections.defaultdict(set)
    for r in rows:
        for n in [r["system_name"]] + r["other_names"].split("|"):
            if norm(n):
                key[r["country"], norm(n)].add(r["system_id"])
    for x in rows_of(ALIASES):
        key[x["country"], norm(x["alias"])] |= key.get((x["country"], norm(x["name"])), set())
    return key


def join(held, dry):
    rows = dl.read(NAME) if dl.master_path(NAME).exists() else []
    by, key = {r["system_id"]: r for r in rows}, matcher([r for r in rows if r["sector"] == SECTOR])
    joined, fills = 0, collections.defaultdict(list)
    for p in sorted(held, key=lambda p: p["published"], reverse=True):      # the newest record fills a blank first
        if p["reader"] == "refused":
            p["offered"] = ""
        if p["system_id"] and p["reader"] == "haiku":      # an offer lapses once the cell is filled
            p["offered"] = "|".join(c for c in p["offered"].split("|") if c and not by[p["system_id"]][c])
        if p["system_id"] and not (p["offered"] and p["reader"] != "haiku"):
            continue
        ids = set()
        for n in [p["system_name"]] + p["other_names"].split("|"):
            ids |= key.get((p["country"], norm(n)), set())
        if len(ids) != 1:      # none, or a name two rows share
            continue
        r = by[ids.pop()]
        p["system_id"] = r["system_id"]
        joined += 1
        filled, offered, differs = [], [], []
        for c in FACTS:
            if not p[c] or c in ("sites_date", "people_date", "items_date", "items_unit") or c == "items_registered" and not p["items_unit"]:
                continue
            if not r[c] and p["reader"] == "haiku":
                offered.append(c)
            elif not r[c]:
                r[c] = p[c]
                filled.append(c)
                if c == "sites_connected":
                    r["sites_date"] = p["sites_date"] or p["published"]
                if c == "people_registered":
                    r["people_date"] = p["people_date"] or p["published"]
                if c == "items_registered":
                    r["items_unit"], r["items_date"] = p["items_unit"], p["items_date"] or p["published"]
            elif norm(p[c]) not in norm(r[c]) and norm(r[c]) not in norm(p[c]):
                differs.append(f"{c}: {p[c]}")
        p["filled"], p["offered"], p["differs"] = "|".join(filled), "|".join(offered), "|".join(differs)
        if filled:
            fills[r["system_id"]].append((p, filled))
    print(f"{joined} piece(s) joined, {sum(len(f) for v in fills.values() for _, f in v)} cell(s) filled in "
          f"{len(fills)} row(s), {sum(bool(p['offered']) for p in held)} piece(s) with an offer to confirm; {sum(not p['system_id'] for p in held)} held without a row")
    if dry:
        return
    urls = {s: str(fm.get("url") or "") for s, (_, fm) in records().items()} if fills else {}
    for i, ps in fills.items():
        r = by[i]
        for p, _ in ps:
            r["source_urls"] = "|".join(dict.fromkeys([x for x in r["source_urls"].split("|") if x] + [urls.get(p["slug"], "")])).strip("|")
            r["raw_slugs"] = "|".join(dict.fromkeys([x for x in r["raw_slugs"].split("|") if x] + [p["slug"]]))
        words = ", ".join(dict.fromkeys(c for _, f in ps for c in f))
        dl.log(NAME, i, "modify", f"filled from pieces: {words}", " | ".join(urls.get(p["slug"], "") for p, _ in ps),
               summary=f"{r['system_name']}: {words.replace('_', ' ')} added.")
    if fills:
        dl.write(NAME, rows)
    with open(HELD, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, HEAD, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(held, key=lambda p: (p["country"], norm(p["system_name"]), p["slug"])))


def take(name, good, dry=False):
    """Add the checked pieces to the holding file, retry every held piece, and mark the set's records read."""
    held = rows_of(HELD)
    have = {(p["slug"], p["country"], norm(p["system_name"])) for p in held}
    held += [p for p in good if (p["slug"], p["country"], norm(p["system_name"])) not in have]
    join(held, dry)
    if not dry:
        read = (WORK / name / "slugs.txt").read_text(encoding="utf-8").splitlines()
        have = seen()
        with open(SEEN, "a", encoding="utf-8", newline="\n") as f:
            f.writelines(s + "\n" for s in read if s not in have)


def nightly(a):
    """One night behind by design: a batch can take hours, and no stage waits for it."""
    waiting = False
    for p in sorted(WORK.glob(f"{NIGHTLY}*/slugs.txt")):
        slugs = set(p.read_text(encoding="utf-8").splitlines())
        if not slugs - seen():
            continue
        name = p.parent.name
        if (hl.WORK / name / "batches.txt").exists() and hl.ended(name):
            a.haiku = name
            haiku(a)
            good, bad = checked(name)
            print(f"{name}: {len(good)} piece(s) pass, {len(bad)} do not")
            take(name, good)
        else:
            waiting = True
            print(f"{name}: not answered yet")
    a.haiku = f"{NIGHTLY}{datetime.date.today().isoformat()}"
    if waiting or (WORK / a.haiku).exists():
        return
    if set(records()) - seen():
        haiku(a)
    else:
        print("no unread record")


def offers():
    rows = {r["system_id"]: r for r in dl.read(NAME)}
    for p in rows_of(HELD):
        if p["offered"] and p["reader"] == "haiku":
            print(f"{p['system_id']} {rows[p['system_id']]['system_name']}: "
                  + "; ".join(f"{c} = {p[c]}" for c in p["offered"].split("|")) + f"  [{p['slug']}]")


def country(isos):
    """Every piece of a country, grouped by name, with its words and the record's path; then the registers."""
    recs, held = records(), rows_of(HELD)
    words = {}
    for p in WORK.glob("*/pieces-*.json"):
        for x in json.loads(p.read_text(encoding="utf-8")):
            words[x.get("slug"), x.get("country"), norm(x.get("system_name"))] = x.get("quote", "")
    for iso in isos:
        groups = collections.defaultdict(list)
        for p in held:
            if p["country"] == iso:
                keys = [norm(n) for n in [p["system_name"]] + p["other_names"].split("|") if norm(n)]
                groups[next((k for k in keys if k in groups), keys[0])].append(p)
        out = [f"# {iso}: {sum(map(len, groups.values()))} pieces, {len(groups)} names", ""]
        for ps in sorted(groups.values(), key=lambda g: -len(g)):
            out.append(f"## {ps[0]['system_name']}" + (f" ({ps[0]['other_names']})" if ps[0]["other_names"] else ""))
            for p in sorted(ps, key=lambda p: p["published"], reverse=True):
                path, fm = recs.get(p["slug"], ("", {}))
                facts = "; ".join(f"{c}={p[c]}" for c in FACTS if p[c])
                out += [f"- {p['published']} `{p['slug']}` {fm.get('url', '')}", f"  {p['system_name']}; {facts}",
                        f"  \"{words.get((p['slug'], iso, norm(p['system_name'])), '')}\"", f"  C:/OSINT/{path}"]
            out.append("")
        out.append("## Registers")
        out += [f"- {r['register']} ({r['url']}): {r['note']}" for r in rows_of(REGISTERS) if iso in r["country_codes"].split("|")]
        (PREP / f"{iso}-pieces.md").write_text("\n".join(out) + "\n", encoding="utf-8")
        print(iso, len(groups), end="; ")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sector", choices=["health", "education", "identity", "agriculture", "finance"], default="health")
    ap.add_argument("--packet", action="store_true")
    ap.add_argument("--sample", type=int)
    ap.add_argument("--size", type=int, default=50)
    ap.add_argument("--name", default=datetime.date.today().isoformat())
    ap.add_argument("--haiku")
    ap.add_argument("--check")
    ap.add_argument("--take")
    ap.add_argument("--join", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--nightly", action="store_true")
    ap.add_argument("--offers", action="store_true")
    ap.add_argument("--country", nargs="+")
    a = ap.parse_args()
    use(a.sector)
    if a.nightly:
        nightly(a)
    elif a.country:
        country(a.country)
    elif a.offers:
        offers()
    elif a.packet:
        packet(a)
    elif a.haiku:
        haiku(a)
    elif a.check or a.take:
        good, bad = checked(a.check or a.take)
        print("\n".join(bad[:40]))
        print(f"{len(good)} piece(s) pass, {len(bad)} do not")
        if a.take:
            take(a.take, good, a.dry_run)
    elif a.join:
        join(rows_of(HELD), a.dry_run)
    else:
        recs, have = records(), seen()
        held = rows_of(HELD)
        print(f"{len(recs)} {SECTOR} record(s), {sum(s not in have for s in recs)} unread; {len(held)} piece(s), "
              f"{sum(not p['system_id'] for p in held)} without a row")


if __name__ == "__main__":
    main()
