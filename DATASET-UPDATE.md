---
type: runbook
reader: cc
title: The dataset update — BUILD stage 4b — instruction for Claude Code
last_reviewed: 2026-10-03
---

# The dataset update — BUILD stage 4b — runbook for Claude Code

*(Stage 4b of `BUILD.md`, moved here word for word on 2026-10-03 so that file fits its cap. `documentation/datasets.md` is the design.)*

**The same set difference as stage 4, over a dataset instead of a ledger** (`documentation/datasets.md`, T7). A raw record is a candidate for Data Centres if it carries `infra.store` or its title or `hub_line` names a data centre; it stays unconsidered until its slug is in `outputs/datasets/data-centres/considered.txt`. From `scripts/.workroot/`:

```bash
python scripts/dataset-scan.py                                   # the work order, by place
python scripts/dataset-scan.py --packet data-centres {PLACE}     # --parts N past ~30 records
```

1. **Read the packet** — each record beside the current rows of every country it names — and **write `prep/dc-evidence/t7/{PLACE}/decisions.json`**: an outcome for every slug under `considered`, and under `rows` the edits, new facilities and sources they rest on, each with a plain-English `summary` for the page's Recent changes. The format and the rules are in `scripts/dataset-scan.py`'s docstring; the reading rules are T6's (`scripts/dataset-evidence.py`).
2. **Decide per record** — *modifies a row* (something newer or more specific than the row holds), *adds a facility* (one the dataset lacks, checked against every row, not only the country's), or *nothing* (the default: most records restate what a row already says). A record that confirms a row joins it through `add_slugs`, so the row cites the catalogue.
3. **Apply**: `python scripts/dataset-scan.py --apply data-centres {PLACE} --dry-run` until clean, then without `--dry-run`. It writes the master, logs each change at the top of `corpus-logs/dataset-updates.csv` with its sources, and marks every accounted slug considered.

**A night's arrivals are one packet**: `--packet data-centres ALL`, applied as `--apply data-centres ALL`. The backlog was read place by place. Commit the master, `considered.txt`, `url-audit.csv`, `claims-to-source.csv` and the log. RENDER mints the dated edition.

## Cyber incidents

`documentation/cyber-incidents.md` holds the rules; every night, after Data Centres. From `scripts/.workroot/`:

```bash
python scripts/cyber-scan.py            # what is waiting; nothing waiting ends the step
python scripts/cyber-scan.py --packet   # prep/cyber-scan/packet.md
```

1. Screen the new records by title and summary; read in full any that may report an incident or move a held row.
2. For each new row, and each row listed as due (30 and 90 days after it was added), search for the official response. List every row searched under `checked`.
3. Check each new or changed claim against its source in a second pass.
4. Write `prep/cyber-scan/decisions.json` (format: the script's docstring), then `--apply --dry-run` until clean, then `--apply`.

Commit the master, `considered.txt` and the log.

## Internet shutdowns

`documentation/internet-shutdowns.md` holds the rules; every night, after Cyber incidents. The same steps with `scripts/shutdown-scan.py` and `prep/shutdown-scan/`, and two differences:

- **Evidence is the records held**: no web search, and no row from a tracker's own database without a record in `raw/`.
- The packet lists the rows with no end reported. A new record saying service returned, or is still off, updates its row.

## Digital trade protocol

`documentation/digital-trade-tracker.md` holds the rules; every night, after Internet shutdowns. The same steps with `scripts/digital-trade-scan.py` and `prep/digital-trade-scan/`. The 54 rows are fixed, so a decision is an update (keyed by `country`) or nothing. **A report that a country has "ratified" is not a deposit**: open it, and set the step it shows.

## Sector systems

`documentation/sector-systems.md` → *Pieces* holds the rules; every night, after Digital trade protocol. From `scripts/.workroot/`:

```bash
python scripts/system-pieces.py --nightly   # takes last night's answers, sends tonight's records to Haiku; never waits
python scripts/system-pieces.py --offers    # cells a session could fill
python scripts/system-pieces.py --sector education --nightly
python scripts/system-pieces.py --sector education --offers
python scripts/system-pieces.py --sector identity --nightly
python scripts/system-pieces.py --sector identity --offers
python scripts/system-pieces.py --sector agriculture --nightly
python scripts/system-pieces.py --sector agriculture --offers
python scripts/system-pieces.py --sector finance --nightly
python scripts/system-pieces.py --sector finance --offers
```

For each offer, open the record and set `reader` in `pieces-{sector}.csv` to `confirmed` or `refused`; then `--join`, with `--sector` for education, identity, agriculture or finance. Commit the folder and the log; the build renders the page.
