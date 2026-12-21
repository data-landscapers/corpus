---
type: design-note
reader: cc
title: cyber-incidents.md — the cyber incidents dataset
last_reviewed: 2026-12-21
status: built and published; updated nightly (DATASET-UPDATE.md)
---

# Cyber incidents

**Question it answers:** which cyber incidents in Africa did harm, to the public, government or business, and what did officials do about it? It is for non-specialists, not a threat feed.

Fields: `outputs/datasets/cyber-incidents/metadata.csv`. Maintained like the other datasets (`datasets.md` §1), updated nightly.

## Inclusion

A row needs all four.

1. **A cyber incident:** unauthorised access to or misuse of a system or account, deliberate disruption, or data an organisation held being exposed, whether or not anyone attacked.
2. **A victim in an African country:** an organisation or public service, identified or described by a source.
3. **Confirmed:** by the organisation, government, a regulator, police or a court; or by press reporting that shows its own evidence, or two independent outlets that do not rely on the attacker.
4. **Harm, confirmed or possible, to the public, government or a business:** personal data exposed; a service or an organisation's own operations disrupted; money lost, public or private; government or business information or systems compromised. Harm to government counts even where the public feels nothing. A website or official account being taken over counts.

**Dates.** An incident is in if it happened on or after 1 January 2026, or first became public on or after that day. One that began earlier but first became public in 2026 goes in, dated by when it was disclosed or reported, with the earlier dates in the effect. One already public before 2026 stays out, whatever arrest, trial or fine follows in 2026. So a record is never rejected for an early start alone: check first whether the incident was public before 2026.

## Exclusions

- Attacker or leak-site claims nobody has confirmed. Once confirmed, the incident goes in.
- Attempts blocked before any harm.
- Scams and phishing against individuals where no organisation was breached.
- Waves or campaigns with no identified victim, and vulnerability alerts with no confirmed intrusion.
- Internet shutdowns, cable damage, outages not shown to be cyber, online abuse and cyber legislation.

## Counting

- One row per incident per country. Later news updates the row.
- A supplier breach is one row for the supplier, naming affected clients in the effect. A client gets its own row only if it reports a distinct effect.
- Several organisations in one country hit at once in one attack are one row naming them all *(Bill, 2026-12-08)*. One platform breached and felt in several countries is still a row per country.
- A second attack on the same victim is a new row only if a source shows it is separate.

## Sources and corrections

- A source must have been opened and must say what the row says. Aggregator "threat briefs" may lead to a source but cannot be the only one.
- Official response is searched when a row is added, then again at 30 and 90 days.
- A row that fails a later check is retired with a reason, not deleted.

## What readers must be told

The list reflects what was disclosed and found. A country with more rows may disclose more, not suffer more. "None found" is not proof that officials did nothing.
