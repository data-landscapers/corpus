---
type: design-note
reader: cc
title: cyber-trawl.md — one full trawl of raw/ for cyber incidents, then the nightly step
last_reviewed: 2026-12-03
status: open; Bill said go on 2026-12-03. Delete this file when both parts are done.
---

# Cyber incidents: full trawl, then the nightly step

Read `cyber-incidents.md` first: its inclusion, exclusion and counting rules decide every row.

## Part 1: trawl, once

- **Screen** every 2026 record in `C:\OSINT\raw\` tagged `infra.cybersec` (2,157 on 2026-12-03), plus any untagged record whose title or summary matches the keyword pattern below. No git in `C:\OSINT`; read only.
- **Keywords:** ransomware; cyber attack, incident, intrusion, heist; data breach, leak, theft; hack; defacement; DDoS; unauthorised access; malware; cyberattaque; piratage; fuite de données; ataque cibernético.
- **Skip** records already cited in `outputs/datasets/cyber-incidents/cyber-incidents.csv` (`source_urls`). A new source on a held incident updates that row.
- **Read in full** anything that may be an incident, then check each proposed row against its sources in a second, separate pass. The first build's check corrected 19 rows.
- **Search** for the official response on each new row.
- Held out, no ruling from Bill: Kenya eCitizen.
- Models: Sonnet. Screen from title and summary in batches; cap parallel agents at about three.

Working files from the first build are in `prep/cyber-build/` (`BRIEF.md`, `master.py`, `apply.py`).

## Part 2: nightly step

Add a cycle step that screens only records ingested since the last run, adds or updates rows, and re-searches official responses at 30 and 90 days. Model it on how the data centres dataset is maintained (`datasets.md`). Publishing is already in `RENDER.md` step 6 (`dataset-cyber.py`).

## Publishing

`python scripts/dataset-cyber.py`, then `python scripts/r2-sync.py --apply` and `--prune-local --apply` for the new edition. No change-log entry for added rows. Report to Bill: records screened, rows added, rows changed.
