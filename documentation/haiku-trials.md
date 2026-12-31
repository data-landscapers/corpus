---
type: decision
reader: cc
title: haiku-trials.md — where Haiku was tried, and what it was admitted to
last_reviewed: 2026-12-31
---

# Haiku trials

*(R202: Haiku may screen, flag, extract or sort, never drop, stage or publish, and is admitted to a step only on a measured trial.)*

| Step | Trial | Result | Admitted |
|---|---|---|---|
| Reading health records for named systems (R236) | 300 records, blind against Sonnet | 84% of Sonnet's pieces, and 71 of its own; US$0.66 for 1,836 records | **Yes**, to extract; a session confirms what fills a cell |
| Flagging doubtful claims (R217) | 12,545 judged claims the prompt was not tuned on | 85.2% of bad claims caught, 17.3% of sound ones flagged; US$5.31 | **No.** The mark was 90% and 20% |
| The sweep's drop screen (R218) | 114 audited drops, 450 records held or admitted | 47% of right drops found; 13 of 450 good records dropped | **No** |
| Filing by place and subject (R218) | 987 held records | Place right on 85%, subject on 48% | **No** |

## R217: claims against their sources

**The marking was wrong as often as Haiku was.** Opus re-read 225 of the claims blind. Of 45 the audit called bad and Haiku passed, 20 were sound. Of 66 the audit called sound and Haiku flagged, 14 were bad. Weighted back to the 12,545, Haiku caught **84%** of what is truly bad (95% range 69 to 94) and flagged 16% of what is sound. It still misses the mark, so R219's monthly screen is not built.

- It is strongest where the source is the wrong one (97%) and where the source says less (90%).
- It is weakest on finance and maturity lines (43% and 41%) and on dates (67%).
- **The flags are still worth reading once**: about one in five of the claims the audit passed and Haiku flagged is an error on a live page. They are re-read by a stronger model and repaired.

`scripts/haiku-screen.py` holds the prompt and the scoring. A new prompt or model is tried on claims judged after 31 December 2026.

## R218: the sweep

The screen was tried on drops re-read blind for R239, of which 64 could still be fetched and stood as right. Its false drops were mostly weather pages, court cases and a fisheries bill, some of them arguable. On subject, a stronger reader agrees with the filed subject only 72% of the time, so 48% is partly the taxonomy's own looseness.
