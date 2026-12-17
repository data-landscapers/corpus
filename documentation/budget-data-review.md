---
reader: cc
type: reference
title: Budget data review — finding and plugging the holes
opened: 2026-10-01
status: ruled by Bill 2026-10-01; tasks at the foot are ticked as each is done
---

# Budget data review

*(Written by Cowork on 2026-10-01 at Bill's request, after he found the Ghana statistics gap by hand. For both CCs. It is also the answer to the open task in `finance-upkeep.md`: "write down what E checks".)*

## 1. Three kinds of hole

| Kind | How it shows | Who plugs it | Through |
|---|---|---|---|
| **Document not held** | A year missing, or a year with a handful of lines | OSINT | `osint-notes`, `[ACT]`, naming the document exactly |
| **Held, not read** | Catalogued document, no rows citing it | CORPUS | a line in `corpus-logs/budget-followups.md`, one sitting |
| **Read, line passed over** | Nothing. The rows look complete. | CORPUS | the same, citing the vote and page |

Ghana was the third kind: the Statistical Service is cost centre 01003 inside the Ministry of Finance vote. No count of rows finds that kind. Checks B, C and D below exist for it.

## 2. What the published file shows today

From `budgets-all-countries.csv` on 2026-10-01: 10,960 lines, 52 countries. Candidates, not findings.

| Signal | Count | Which |
|---|---|---|
| A year missing | 5 countries | GIN, LBY, SSD (no 2026); GNB (no 2024); STP (no 2025 or 2026) |
| A year under half the fullest year | 9 countries | TUN 70/2/2, MAR 163/145/4, AGO 41/51/9, GNQ 106/10/113, MUS 100/34/38, BEN 5/5/25, MLI 35/36/103, BDI 28/28/73, NAM 24/15/35 |
| Under 30 lines in all | 8 countries | DJI 5, COG 10, GNB 10, SEN 21, SOM 22, SSD 24, STP 24, TCD 24 |
| Body not in every held year | 738 of 1,305 | most in MWI, MUS, COD, GNQ, MRT |
| No whole-scope statistics line | 12 countries | CORPUS's own list in `budget-followups.md` |
| No country at all | 2 | ERI, SDN |

The median country has 110 lines. Ghana has 18 to 21 a year.

## 3. Four checks, in this order

**A. Mechanical. CORPUS, a script, no model.** `scripts/budget-holes.py` writes `corpus-logs/budget-holes.csv`, one row per country, year and signal:

- a fiscal year from 2024 to 2026 with no rows;
- a year with under half the lines of that country's fullest year;
- a country under 30 lines;
- an `admin_head` present in one held year and absent from another;
- a catalogued budget document that no row cites.

**B. Functions. CORPUS.** Every state has these fourteen *(Bill added the last two, 2026-10-01)*. Each cell of 52 countries by fourteen functions is `found` (the row), `absent` (the document and page read, dated) or `not looked`. The test for found is CORPUS's own: a whole-scope line under the function's topic, not a keyword. Output: `corpus-logs/budget-functions.csv`.

| Function | Type in the institution hosting dataset |
|---|---|
| Statistics office | Statistics office |
| Civil registration and national ID | Civil registry / National ID authority |
| Communications regulator | Communications regulator |
| ICT ministry and e-government agency | E-government agency |
| Cybersecurity agency | Cybersecurity agency / National CERT |
| Data protection authority | Data protection authority |
| Revenue authority's systems | Revenue Service |
| Treasury's financial management system | Treasury / Finance |
| Procurement authority's e-procurement | Public procurement authority |
| Electoral commission's register | Electoral commission |
| Land registry | Land registry |
| Social registry | Social protection / Social registry |
| Population register | — |
| Data exchange | — |

**C. Names already held. CORPUS, a script.** The institution hosting dataset names 1,830 institutions by type. Non-state deals from 2024 name a `recipient_organisation`. A body named in either, with no budget line under its name, is a candidate — in the country's own language, which is what a reader of the budget needs.

**D. Votes read. CORPUS.** For each country-year, every vote in the document's summary table is marked `lines taken`, `read, none digital` or `not read`, in `budgets/votes-read.csv`. **A vote is read only when its cost centres or sub-heads have been read** — the Ghana rule. This is the slowest check and the only one that gives the dataset a denominator. Work it worst-first from A to C.

**OSINT's half of A.** From `budget-archive/`, one row per country-year: the document types held. A year holding a statement or summary and no estimates or act is a hole — AGO 2026 is the known case. A country whose estimates come in a volume per ministry is checked for the full set. Each hole is collected, or stated as a dated absence if the state has not published it.

## 4. Pilot before 52

Ghana, Senegal and Morocco: one known hole, one thin country, one uneven one. Run all four checks. **The test is whether B, C or D finds Ghana's Statistical Service unaided.** One paragraph to Bill: holes found by each check, and minutes a country.

**Pilot result** *(CORPUS, 2026-10-02)*.

- **The test passes on C, not on A.** Run without Ghana's statistics rows, C names the Ghana Statistical Service as a body with no line. B shows statistics held at partial only. A shows nothing.
- **A** found Senegal's two thin years, Morocco's thin 2026 and Ghana's identity authority missing from 2026.
- **B** left 7 of 14 functions not found in Ghana, 7 in Senegal and 8 in Morocco. Reading settled 9 of them as absent.
- **C** named 26, 33 and 24 state bodies with no line.
- **D**: Ghana 2026 has 3 of 39 votes read, Senegal 2026 4 of 33, Morocco 2024 37 of 37 and Morocco 2026 none of 37.
- **The cause is mostly documents not held**: the volumes that print below the ministry total. They are asked for in `osint-notes` 197.
- **Time**: 8 minutes for the three together by the commit clock, 09:43 to 09:51, with the sprint's working files already on disk. That finds the holes. Taking the lines is a sitting on top.

## 5. Keeping it found

- The function list becomes a step in every `BUDGET-EXTRACT` sitting.
- Every sitting writes its votes to `votes-read.csv`.
- Check A runs in the monthly review E of `finance-upkeep.md`, and B's `not looked` count is E's number.
- A function looked for and not found is a dated absence in the finance page's coverage table.

## Rulings *(Bill, 2026-10-01)*

- **Functions.** Population register and data exchange are added: fourteen.
- **Time.** Bill runs the first review by hand, with no time limit; he can ask for a clean stop. Once the review is routine, the two-hour limit of `finance-upkeep.md` covers the whole process. It can be extended when the nightly routines have settled.
- **All finance** is announced after all 52 countries are reviewed.

## Tasks

- [x] **BILL** — the three rulings above.
- [x] **CORPUS** — `scripts/budget-holes.py` and its first run (check A). *Done 2026-10-02: `corpus-logs/budget-holes.csv`, CORPUS `fa26be2`.*
- [x] **OSINT** — the country-year by document-type table from `budget-archive/`, and a note or a dated absence for each hole. *Done 2026-10-02: `lookups/budget-archive-holdings.csv`, no hole open; OSINT `c9334b995`, `corpus-notes` 75.*
- [x] **CORPUS** — the pilot on GHA, SEN and MAR, checks A to D, and the paragraph to Bill. *Done 2026-10-02: section 4, CORPUS `62777f6`.*
- [x] **CORPUS** — checks B and C over all 52; each candidate to `budget-followups.md` or a note for OSINT. *Done 2026-10-02: one line a country, worst first; `osint-notes` 197.*
- [ ] **CORPUS** — check D, worst-first, one country a sitting. *In hand 2026-10-02: `budgets/votes-read.csv` holds 83 country-years and 5,211 votes across 33 countries; GHA FY2026 is at 22 of 39 votes read, from 3. Reading for holes found 414 lines in 19 countries the first sittings had passed over, most of them where a document was not catalogued when the year was first read (MUS 132, BEN 72, KEN 49) or a statistics office fell under the older rule (UGA 49, SLE 41). Check B's `not looked` is 75 of 756. The votes of the other 19 countries are not yet recorded, and neither are some years of the 33 (Niger and Madagascar 2026 among them); what each country still owes is in Corpus's `corpus-logs/budget-followups.md`.*
- [x] **CORPUS** — section 5 written into `BUDGET-EXTRACT.md` and `finance-upkeep.md`; change-log entry when the coverage table first shows absences. *Done 2026-10-03: `/finance/budgets/` lists 300 absences in 49 countries, dated; change-log entry made.*
- [ ] **BILL** — announce All finance, after all 52.

## Monthly runs

- **2026-12-17.** Check A: twelve catalogued documents had no extract-log entry; all read, eleven nil, Morocco FY2024 gained a proposed stage on eight rows. None is now unlogged. Check B: Namibia's data exchange entered absent; 40 cells stay `not looked` (Eritrea 14, Sudan 14, Djibouti 11, Tunisia 1), waiting on documents their states do not publish. Check D: 156 country-years, 8,807 votes. Five country-years hold no lines: Guinea-Bissau 2024, Libya 2026, South Sudan 2026, São Tomé and Príncipe 2025 and 2026.
