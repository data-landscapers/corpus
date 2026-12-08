---
reader: cc
type: reference
title: Keeping the finance data current — regular checks and discovered issues
opened: 2026-10-01
status: agreed by Bill 2026-10-01; tasks at the foot are ticked as each is done
---

# Keeping the finance data current

*(Drafted by CORPUS on 2026-10-01 after the Ghana statistics gap, and marked up by Bill the same day; his rulings are folded in and dated. Two separate things are covered: what happens when someone finds a particular problem by hand, and the checks that run on a schedule.)*

## 1. A problem found by hand

**Whoever has to act gets a note. Nothing else counts as telling them.**

| The problem needs | It goes in | Read by |
|---|---|---|
| The evidence to change (collect a document, correct or retire a record) | fixed in `C:\OSINT` by the run that finds it, or a job in the register below | that run, or `/cycle` |
| CORPUS to act (read a budget, fix a table or a page), too big for the run that found it | a job in `C:\CORPUS\corpus-manage\corpus-housekeeping.md` | `/cycle`, one a night after `--done` |
| Bill to decide | `C:\CORPUS\corpus-manage\bill-notes.md` | Bill |

- **A queue is only a queue if something reads it.** Before writing "queued", name what reads the file and when. Each side's own logs are invisible to the other.
- **`africa-acquire.csv` is retired** *(Bill, 2026-10-01)*. It was a one-off backfill. Nothing read it afterwards, and 113 budget documents asked for on 2026-09-25 sat in it unseen; they went to OSINT as note 195. A document needed to close a gap is asked for in a note.

## 2. The regular checks

| Check | Who | How often | When nothing is found | When something is found |
|---|---|---|---|---|
| **A. Budget poll.** Fetches every watched ministry library page and looks for a budget document not yet held. | OSINT, in its daily sweep. CORPUS runs it until the handover (task 4). | **Daily, every library.** | Script only: under 4 minutes for all 66. | The document is fetched and staged for ingest. A few minutes. |
| **B. Missing libraries.** One search for a working library page for every country or host that has none: moved, dead, or never found. A page found joins the watch list. | Whoever runs A. | **Weekly.** | To be measured on the first run. | The page joins A from the next day. |
| **C. Budget reading.** Reads the digital lines out of each newly catalogued budget document, oldest first. | CORPUS, in its daily cycle. | Daily. | Nothing to read: no time. | **Two hours a cycle, hard stop.** |
| **D. Non-state scope.** Judges each new non-state deal whole, partial, unclear or incidental. | CORPUS, in its daily cycle. | Daily. | Seconds. | A minute or two a deal. |
| **E. Review of the whole budget dataset.** Looks country by country for what should be there and is not: a statistics office, an identity authority, a regulator, a year. What it checks is `budget-data-review.md`. | CORPUS. | **Monthly.** | — | Each gap becomes a note to whoever must act. |

**Rulings behind the table** *(Bill, 2026-10-01)*.

- **There is no publishing season.** A treasury's web publishing cannot be expected to follow its budget calendar, so every library is polled every day. The weekly-or-monthly rule is gone.
- **A library page that moves is expected, not an exception.** A page that stops answering drops out of A and into B the same day, and B looks for where it went.
- **The 14 countries with no watched library are checked weekly**, by B: AGO, COG, DJI, EGY, GNB, GNQ, LBR, NER, RWA, SOM, STP and SWZ, which have documents held, and SDN and ERI, which have none.
- **Overdue documents are left to the poll.** No separate chasing note is sent for the coverage list.

**The two-hour limit on C** *(two hours a cycle, Bill, 2026-10-01)*.

- A cycle starts a reading only if fewer than two hours of reading have been used that cycle.
- **A cycle reads on until the two hours are used or nothing is waiting** *(Bill, 2026-10-02)*. It does not stop early on its own judgement: the first cycle read five documents in 12 minutes and stopped. This holds until we are satisfied that nothing is being missed.
- At two hours the reading in hand stops. A country-year that is finished and checked is published; an unfinished one is not, and it keeps its place in the queue.
- The cycle's log line says how many documents are still waiting. A queue that grows three cycles running is a message for Bill.

**What E runs** *(2026-10-02)*.

- `budget-holes.py`, `budget-functions.py` and `budget-votes.py`, then the follow-up queue is rewritten worst first.
- **E's number is the count of functions `not looked`**: 75 of 756 at the end of 2026-10-02, from 399 that morning.
- A document not held goes to OSINT in a note. A line not taken is a line in CORPUS's `corpus-logs/budget-followups.md`, which the daily budget reading takes from first.

**From document to table.** Found and staged on day 1; admitted by OSINT's ingest that night; catalogued by CORPUS's build and read on day 2, or later if the two hours are used.

**Where the timings come from.** A forced pass over all 66 live libraries with nothing new took 217 seconds on 2026-10-01. The poll of 2026-09-25, which fetched 274 documents, took 16 minutes. The 191 budget readings logged so far ran from 12 minutes to 2 hours each, most between 40 minutes and 1 hour 15.

## 3. What is watched today

66 of 165 known libraries answer and are polled, in 38 countries. 72 are dead, 19 sit behind a wall only a browser passes, and 8 have moved. The 19 stay on CORPUS's watch list with the reason dated, and are not sent to the fetch list, which takes named documents only *(Bill, 2026-10-02)*; the rest are B's work.

## Tasks to put this in place

- [x] **CORPUS** — the poll treats every live library as due every day.
- [x] **CORPUS** — its daily cycle runs A, and C under the two-hour limit, until task 4 lands.
- [x] **CORPUS** — `africa-acquire.csv` removed; its 113 open rows sent as `osint-notes` 195.
- [ ] **CORPUS** — hand the poll and its watch list to OSINT as a patch, with a note saying what it does and how long it takes. *(4)*
- [ ] **OSINT** — run the poll in the daily sweep once the patch is applied; CORPUS then stops running it.
- [ ] **CORPUS** — make B cover a country with no library row at all, and run it weekly. Measure an empty run.
- [x] **CORPUS** — write down what E checks, and run the first one. It starts with the twelve countries that show no statistics-office line. *Done 2026-10-02: `budget-data-review.md`; checks A to C run over all 52.*
- [ ] **CORPUS** — take the retired feed out of its own runbooks and scripts.
