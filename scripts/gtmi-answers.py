#!/usr/bin/env python3
"""gtmi-answers.py — the GovTech Maturity Index's detailed answers for 54 African states.

    python -I scripts/gtmi-answers.py WBG_GovTech_Dataset_Dec2025.xlsx     # -> lookups/gtmi-2025-*.csv

The held record `2025-12-18-worldbank-govtech-dataset-dec2025` renders the top-level questions only.
Reports also cite the sub-questions beneath them (is the payroll system custom-built, is it keyed to
the national ID), so a claim resting on one could not be checked against the held text and the claim
audit called it unsupported (found 2026-12-17). `claim-audit.py` reads these two files for any claim
citing that record. Answers only: the index's scores and groups are left out (Skip index values).

- `gtmi-2025-questions.csv`  code, question, options
- `gtmi-2025-answers.csv`    iso3, code, answer (blank and `-` answers dropped)
- `gtmi-2022-changed.csv`    iso3, code, question, answer: the questions the 2022 round asked under a code
  the 2025 round gave to another question. Most ask whether a result is published, which 2025 does not;
  reports had read the 2025 numbers through the 2022 labels, so a system whose functions are supported (1)
  was published as "governed, but internal and unpublished" (found 2026-12-17). The workbook prints the 2025 wording only,
  so the 2022 question and its answer labels come from the held 2022 country pages in `PAGES`.

Workbook: https://datacatalogfiles.worldbank.org/ddh-published/0037889/DR0095721/ (CC BY 4.0).
"""
import csv, os, re, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AFRICA = set("AGO BDI BEN BFA BWA CAF CIV CMR COD COG COM CPV DJI DZA EGY ERI ETH GAB GHA GIN GMB GNB GNQ KEN LBR LBY "
             "LSO MAR MDG MLI MOZ MRT MUS MWI NAM NER NGA RWA SDN SEN SLE SOM SSD STP SWZ SYC TCD TGO TUN TZA UGA ZAF "
             "ZMB ZWE".split())


PAGES = ("2025/2025-01-01-botswana-govtech-digital-identity-index",
         "2022/2022-01-01-egy-egypt-arab-rep-the-global-digital-identity-index",
         "2022/2022-01-01-syc-seychelles-syc-govtech-maturity-index-core-government-systems")
PUBLISHED = {"0": "No", "1": "Yes (internal, not published)", "2": "Yes (published)"}


def questions_2022():
    """{code: question} as the 2022 round worded it."""
    q = {}
    for page in PAGES:
        text = open(os.path.join(ROOT, "scripts", ".workroot", "raw", page + ".md"), encoding="utf-8").read()
        for code, question in re.findall(r"^\| (I-[\d.]+) \| (.*?) \|", text, re.M):
            q.setdefault(code, question.strip())
    return q


def write(name, head, rows):
    with open(os.path.join(ROOT, "lookups", name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(head); w.writerows(rows)
    print(name, len(rows))


def main(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    clean = lambda v: " ".join(str(v if v is not None else "").split())
    it = wb["GTMI_Data"].iter_rows(values_only=True)
    codes = [clean(c) for c in next(it)]
    answers, earlier = [], []
    for r in it:
        iso = clean(r[1])
        if clean(r[0]) == "2022" and iso in AFRICA:
            earlier += [(iso, c, clean(v)) for c, v in zip(codes[3:], r[3:]) if c.startswith("I-") and clean(v) not in ("", "-")]
        if clean(r[0]) == "2025" and iso in AFRICA:
            answers += [(iso, c, clean(v)) for c, v in zip(codes[3:], r[3:]) if c.startswith("I-") and clean(v) not in ("", "-")]
    missing = AFRICA - {a[0] for a in answers}
    if missing:
        raise SystemExit(f"no 2025 answers for {sorted(missing)}")
    q = [(clean(r[0]), clean(r[1]), clean(r[2])) for r in wb["Metadata"].iter_rows(values_only=True) if clean(r[0]).startswith("I-")]
    lost = {a[1] for a in answers} - {x[0] for x in q}
    print("codes with no question:", len(lost), sorted(lost)[:10])
    now, then = {x[0]: x[1] for x in q}, questions_2022()
    asks = {c: t for c, t in then.items() if re.search(r"(?i)publishing|governance of|does the government publish", t)
            and not re.search(r"(?i)publish|governance of", now.get(c, ""))}
    write("gtmi-2022-changed.csv", ["iso3", "code", "question", "answer"],
          sorted((i, c, asks[c], PUBLISHED.get(v, v)) for i, c, v in earlier if c in asks))
    write("gtmi-2025-questions.csv", ["code", "question", "options"], q)
    write("gtmi-2025-answers.csv", ["iso3", "code", "answer"], sorted(answers))


if __name__ == "__main__":
    main(sys.argv[1])
