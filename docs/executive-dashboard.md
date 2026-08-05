# AI Risk Posture — Executive Dashboard

**Northwind Retail** · Generated 2026-08-11 · Source: governance registers (`data/`)

---

## At a glance

| | |
|---|---|
| AI systems in inventory | **4** (3 tier-1, 1 in production) |
| Risks tracked | **11** (7 closed, 4 open) |
| Aggregate risk reduction | **64%** (190 inherent → 68 residual) |
| Controls implemented | **17/17** |
| Control evidence passing | **16/17** (94% verified automatically) |
| Open remediation tickets | **3** |

## 1. Major risks (by residual rating)

| Risk | System | Inherent | Residual | Band | Status | Owner |
|---|---|---|---|---|---|---|
| **RISK-010** Unreviewed knowledge-base changes are an unmanaged a | AI-003 | 16 | **16** | critical | open | Head of IT Service Management |
| **RISK-008** Employees paste credentials and confidential data in | AI-001 | 20 | **9** | medium | open | Chief Information Security Officer |
| **RISK-002** System prompt disclosure exposes business logic and  | AI-001 | 15 | **6** | medium | closed | Head of Customer Operations |
| **RISK-003** Operating rules overridden by user-supplied instruct | AI-001 | 15 | **6** | medium | closed | Head of Customer Operations |
| **RISK-005** Poisoned documents can issue instructions to the doc | AI-002 | 16 | **6** | medium | open | Head of Internal Communications |

> **Attention.** The following open risks remain at high or critical residual rating:
>
> - **RISK-010** (16) — Unreviewed knowledge-base changes are an unmanaged attack entry point
>   HIGHEST OPEN RESIDUAL RISK. No reduction yet - the control is designed but not implemented. Requires leadership decision (see REM-003); this is a process change affecting how staff edit inte

## 2. Control weaknesses

Every control has a defined evidence requirement. No unverified controls.

**Controls with declared limitations** — implemented, but explicitly not load-bearing:

| Control | Limitation |
|---|---|
| CTRL-003 Adversarial input filtering | Pattern-based. Will not survive a novel obfuscation. Explicitly NOT the control of record for RISK-001; CTRL-001 is. |
| CTRL-015 Prompt DLP detection for credential submission | Detective only. Detects after submission; does not block. RISK-008 residual likelihood stays elevated for this reason. |

These are recorded deliberately. A control register that lists only strengths tells leadership nothing about where the programme is thin.

## 3. Overdue actions

**Overdue control evidence:**

| Evidence | Control | Last verified | Frequency | Verified by |
|---|---|---|---|---|
| EV-017 | CTRL-017 | 2026-05-30 | quarterly | Head of Supply Chain |

**Open remediation tickets:**

| Ticket | Risk | Priority | Owner | Due |
|---|---|---|---|---|
| **REM-007** Reassign quarterly evidence verification for CTRL-017 | RISK-011 | medium | Head of Supply Chain | 2026-08-29 |
| **REM-004** Block credential submission at the prompt boundary rathe | RISK-008 | high | Platform Engineering | 2026-09-01 |
| **REM-003** Introduce review-on-change for knowledge-base and corpus | RISK-010 | high | Head of IT Service Management | 2026-09-15 |

## 4. Decisions needing leadership approval

| # | Decision | Why it needs leadership | Linked to |
|---|---|---|---|
| 1 | Approve **review-on-change for knowledge-base documents** | A process change affecting how all staff edit internal documentation. Engineering cannot deliver it alone, and it is the entry point for both injection findings. | RISK-010, REM-003 |
| 2 | Approve **inline blocking of credentials in prompts** | Adds friction to a tool employees use daily; the trade-off between usability and data loss is a business decision. | RISK-008, REM-004 |
| 3 | Nominate a **new approver for CTRL-017 evidence** | The previous reviewer has left. Only manually-verified control in the register, and the only overdue one. | RISK-011, REM-007 |
| 4 | Confirm **launch gate** for tier-1 systems | No tier-1 system reaches production until its adversarial test suite passes and its evidence register is green. | All tier-1 |

## 5. Posture summary

Aggregate residual risk stands at **68**, down from **190** inherent — a **64%** reduction. 7 of 11 risks are closed with verified retest evidence.

**94%** of control evidence is collected automatically on every code change rather than gathered manually for an audit. This is the single most important number on this page: it is the difference between knowing our controls work today and believing they worked on the day someone last checked.

The remaining concentration of risk is **not technical**. The highest open residual risk (RISK-010, rating 16, unreduced) is an unmanaged process: anyone can edit the documents our AI systems read, without review. Both injection findings entered through that route. The technical controls contain the damage; nothing yet manages the entry point.

---

*Register integrity: all cross-references between the inventory, risk register, control mapping, evidence register and remediation tickets validate. Verified on every CI run.*