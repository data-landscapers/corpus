---
type: task
reader: cc
title: maturity-study-esignatures.md — electronic signatures and trust services in use, in four questions
last_reviewed: 2027-01-01
status: first pass, January 2027
---

# Maturity study: electronic signatures and trust services

*(Agreed by Bill on 2026-12-31, message 235; housekeeping job 326. A first pass under `maturity/documentation/first-pass-batch.md`. `documentation/indicator-electronic-signatures-and-trust-services-in-use.md` holds the indicator's record.)*

## 1. What is assessed

**Whether documents can be signed and certified electronically, in practice**: electronic or digital signatures, seals and time stamps, and the certification authorities and public key infrastructure that issue the certificates behind them.

| Sub-indicator | Indicator text | Id |
|---|---|---|
| Electronic signatures | Electronic signatures and trust services in use | `dpi.id--electronic-signatures-and-trust-services-in-use` |

**What is another indicator's:**

- The law on electronic signatures is E-commerce legislation's. A law, decree or accreditation rule alone gives no fact here.
- Checking who a person is online, by ID number, biometrics, one-time code or wallet, is Authentication's. An ID card's chip counts here only where a source says people sign with it.

Anything else is `other`: a website's security certificate, a vaccination or training certificate, a private contract-signing app the state does not recognise.

## 2. The questions

| # | Question | A yes is |
|---|---|---|
| 1 | Is a signature or certification service under way? | `service:underway`: one is authorised, contracted, tendered or piloted, or provider licences are open |
| 2 | Is one in use? | `service:inservice`: a certification authority issues certificates, or documents are signed electronically in at least one service |
| 3 | Is it used across services, or by several providers? | `reach:several`: two or more public services or sectors use signatures or certificates, or two or more licensed providers operate |
| 4 | Do most companies or people hold one? | `share:majority`: half or more of registered companies, or of adults, hold a signature or certificate the state accepts |

`service:none` is a dated statement that no such service operates.

## 3. The ladders

**Electronic signatures**

| Stage | Answers |
|---|---|
| 1 Absent | `service:none`, and no other yes |
| 2 Under way | Yes to 1 |
| 3 In use | Yes to 2 |
| 4 Across services | Yes to 2 and 3 |
| 5 Mature | Yes to 4, through the gate in `stage-5-standard.md` |

- **Each step must be met to progress.**
- **State acceptance applies to every rung**: the service is run by or for the state, licensed by it, or accepted for its services.
- **Intent stops at stage 2.** A root authority installed and not yet issuing certificates is under way.
- **One platform signing many kinds of document for one body is one service.** Tax filing and company registration are two.
- A count of certificates issued, with no total to set it against, is not a share.

## 4. The norm

The AfCFTA Digital Trade Protocol obliges states to accept electronic signatures, seals, time stamps and documents (Articles 8 and 9) and to work toward recognising each other's certificates (Article 19). It gives no figure for use, so stage 5 asks for a majority.

## 5. What the run reads

- **Carried**: the facts on signatures, certificates and certification authorities that Authentication and E-commerce legislation hold, each read again against the questions above; those documents are not opened.
- **Read**: each country's best news stories since December 2023, at most 20, that neither study has read.

## 6. Token ceiling

**30 million.**

## Boundary

Nothing here writes to `C:\OSINT`.
