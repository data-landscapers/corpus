# Budget extraction — follow-ups found during the 2026-09-24 sprint

Work a sitting surfaced but did not settle. Each item names what to do. Strike an item in the commit that settles it.

- **Share with mixed stages.** GHA FY2024-26, SLE FY2025, MDG FY2024-25, BWA FY2024, SWZ FY2024-25 and, from 2026-10-03, BWA, KEN and SWZ FY2024 (a universal-service fund each, at actual only) have no domestic share; LSO FY2024 left the list on 2026-10-03, every line now appropriated, because some rows carry only a proposed figure (the Act does not print the line) or only an actual (own-source fund accounts). `budget_source.share` is right to refuse a mixed-stage sum. The maturity assessment's financial-sustainability measure must say what it shows for these years. *2026-10-23: `budget_source.share` no longer exists (retired with `external.csv` on 2026-09-30) and no share is compiled, so this is now only the measure's question. The ruling of that day adds actual-only regulator rows to LSO, MDG, NAM and SWZ FY2024 and proposed-only rows to TUN FY2024-25; how such rows enter a share is in `documentation/budget-extract.md`.*
- **Partial lines swing the share.** `budget_source.share` counts partial lines at full value, so one large mixed programme moves a country's share: CPV FY2025 (CVE 5.43bn state-modernisation, 96.0%) and CMR FY2026 (XAF 146.7bn partial). Decide whether the figure of record is taken over whole lines, with partial reported beside it, in `documentation/indicator-financial-sustainability.md`.
- **NGA FY2024: about 182 lines unreadable in the scanned Act.** 60 bill lines (NGN 2.47bn) have no legible figure in the Act scan, and about 122 lines the National Assembly added do not cross-foot against any block. A clean copy of the 2024 Act would settle both: BudgIT hosts a copy of the 2024 approved budget (budgit.org, 2024-Approved-Budget.pdf), asked of OSINT in the note of 2026-10-25.

## Left by the budget data review, 2026-10-02

- **GIN FY2027 (2027-01-01).** Rows are at the bill's stage: read the adopted LFI 2027 into them when it is catalogued. Apply across all GIN years the spec's rule for a ministry's own IT unit (partial), and rule whether ANASA, the agricultural statistics agency, is held as a statistics body; both have been held out since FY2024.

- **GIN FY2026 has proposed rows only (2026-10-26).** The bill was read on 2026-10-26 (113 lines); the enacted law's article 10 moves most ministries from the bill, so no line takes an appropriated stage. The répartition decree D/2026/104 of 31 March 2026, asked of OSINT in the note of 2026-10-25, would give the enacted lines; read it into the FY2026 rows when it is catalogued.

- **SEN: the planning volumes print two earlier years by activity (found 2026-10-05).** Tableau 2 of the civil-service ministry's DPPD-PAP 2026-2028 volume prints, beside the 2026 allocation, the credits executed in 2024 and the 2025 credits for every activity; so does the justice ministry's (criminal-record computerisation: 58,999,816 executed in 2024, 967,000,000 in 2025; justice dematerialisation: 750,000,000 in 2025), while the finance ministry's table carries the 2026 column alone. **The 2025 column is not the initial law**: the justice programme stands at 8,221,691,938 in the volume against 8.55bn of non-personnel credits in the initial law (first-quarter 2025 execution annex), so it is a later position and takes no row until its standing is known. Where a volume prints them, taking them for the activities held for 2026 would lift FY2024 and FY2025 from two lines and one. One sitting a volume once that is settled, against the June 2025 amending law's programme table; the 2024 executed column can be taken as an outturn where a 2024 line is held to carry it. *2026-10-23: checked against the June 2025 amending law (Loi 2025-10, Annexe III, PDF pp. 50-51, page images read on the render): the volume's 8,221,691,938 is its ministry-wide goods-and-services total for 2025, not one programme's, and it matches neither the initial law's goods and services for section 34 (15,480,257,966 CP over five programmes) nor the amending law's (15,655,641,054). The 2025 column's standing is still unknown; it stays untaken.* *2026-12-08: the one 2024 executed figure a held line could carry, the interior ministry's identity-card project (4,109,000,000 CP), is not taken: the same volume gives 3,817,700,000 executed since the project began. The other held 2024 line already has its outturn.*

- **KEN: the seven 2026/27 recurrent heads have no revised stage.** They wait on the 2027/28 volumes' approved-prior-year column or a 2026/27 supplementary. Every FY2024 and FY2025 row that can carry one now does: the Digital Health Authority took Supplementary I's revised gross 394,200,000 on 2026-10-25, which shows the 2026/27 volume's 170,000,000 to be net.

- **Cells check B could not look at.** TUN: the land-affairs and social-affairs mission budgets landed and were read on 2026-10-05, 22 lines taken and both cells entered absent; the electoral register cell waits on the election body's budget, which is not published (`notes-for-osint` 204, closed). DJI: the finance laws vote economic titles and the ministry annex is not gazetted; eleven cells stay not looked until it is. ERI, SDN: no budget document exists. *2026-10-03: BDI's and EGY's cells are settled, Egypt's from the list of 773 budget bodies.*

## Queued by the budget data review

One line per country, worst first, written on 2026-10-02 from checks A to C of the share's `documentation/budget-data-review.md`. **Candidates, not findings.** The detail is in `logs/budget-holes.csv`, `logs/budget-functions.csv` and `logs/budget-names.csv`, and the votes read in `budgets/votes-read.csv`. A sitting takes the top line: it reads the votes worst-first (check D), writes them to `votes-read.csv`, takes the lines it finds, enters each function looked for and not found with `budget-functions.py --absent`, asks OSINT in a note for a document not held, and deletes the line.

- **TUN** — FY2026 has no votes written: its mission notes are not published (notes-for-osint 195). FY2024 and FY2025 hold 8 and 7 missions read; the other 26 and 27 are printed by programme only, no mission note being held. The electoral-register cell waits on the election body's budget, which is not published.
- **CMR** — votes recorded for FY2024 to FY2026 (12, 1 and 1 with lines); the rest are `not read`, the bill printing each chapter's programmes and nothing finer, so the statistics institute and the treasury, tax and procurement bodies stay invisible. The ministries' performance volumes (PAP) would settle it; asked of OSINT in the note of 2026-10-25. Five functions are absent.
- **MAR** — FY2026 is unread, 0 of 37 votes: the 2026 morasse is the only line-level volume and is not to be had (notes-for-osint 197; finances.gov.ma unreachable). FY2024 and FY2025 are read, 37 of 37 each.

## Queued by the budget poll

One BUDGET-EXTRACT sitting a line (R106). `budget-watch.py followups` writes them; delete a line in the commit that settles it.
- **BEN FY2027** — statement as-stated already held — read it for a revision: [[2026-12-01-ben-budget-citoyen-lfi-2027-companion]] (queued 2027-01-01).
- **CIV FY2025** — board-budget appropriated already held — read it for a revision: [[2026-12-21-civ-annexe-9-sef-2025-companion]] (queued 2027-01-01).
- **CIV FY2025** — audited-accounts adds audited: [[2026-12-21-civ-loi-de-reglement-2025-companion]] (queued 2027-01-01).
- **CIV FY2026** — budget-estimates proposed or appropriated already held — read it for a revision: [[2026-12-21-civ-annexe-11-sdmt-2026-2030-companion]] (queued 2027-01-01).
- **CIV FY2027** — appropriation-act adds appropriated: [[2026-12-21-civ-annexe-1-annexe-fiscale-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-10-budgets-des-representations-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-13-drb-2027-2029-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-14-coges-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-15-declaration-budgetaire-sensible-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-2-ref-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — mtef adds proposed: [[2026-12-21-civ-annexe-3-dpbep-2027-2029-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-4-dppd-pap-2027-2029-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-5-catalogue-des-mesures-nouvelles-companion]] (queued 2027-01-01).
- **CIV FY2027** — board-budget adds appropriated: [[2026-12-21-civ-annexe-6-budgets-des-epn-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-7-dotations-des-institutions-2027-companion]] (queued 2027-01-01).
- **CIV FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-21-civ-annexe-8-concours-financiers-aux-collectivites-companion]] (queued 2027-01-01).
- **CIV FY2027** — appropriation-act adds appropriated: [[2026-12-21-civ-loi-de-finances-2027-companion]] (queued 2027-01-01).
- **DJI FY2027** — appropriation-act adds appropriated: [[2026-12-31-dji-loi-de-finances-2027-n267]] (queued 2027-01-01).
- **DZA FY2027** — appropriation-act adds appropriated: [[2026-12-30-dza-journal-officiel-n-91-loi-n-26-15-portant-loi-de-finances-pour-2027-companion]] (queued 2027-01-01).
- **MOZ FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-01-moz-lei-pesoe-2027-orcamento-do-estado-companion]] (queued 2027-01-01).
- **MOZ FY2027** — budget-estimates adds proposed or appropriated: [[2026-12-09-moz-documento-de-fundamentacao-pesoe-2027-aprovado-companion]] (queued 2027-01-01).
