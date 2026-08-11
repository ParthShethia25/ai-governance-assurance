# Executive Summary — AI Governance and Assurance

**One page. For the board and the executive team.**

---

## The question this answers

Six months ago we could not answer *"how many AI systems do we run, who owns
them, and what could go wrong?"* That is not an unusual position — it is the
normal one — but it is not a defensible one.

We now can, and every answer is backed by evidence rather than assurance.

## Where we stand

| | |
|---|---|
| AI systems on the register | **4** (3 high-risk tier, 1 in production) |
| Risks identified and tracked | **11** — 7 closed, 4 open |
| Aggregate risk reduction | **64%** |
| Controls implemented | **17 of 17** |
| Control evidence currently passing | **16 of 17** |
| Evidence verified automatically, continuously | **94%** |

## The number that matters most

**94% of our control evidence is collected automatically, on every code change.**

This is the difference between *knowing* our controls work today and *believing*
they worked on the day someone last checked. Most organisations gather control
evidence once a year, in the weeks before an audit, by asking engineers whether
things still work. We test ours continuously, and a control that stops working
fails the build rather than surviving until the next audit cycle.

The remaining 6% proves the point. Our one manually-verified control is also our
only overdue one — the reviewer left the business and nobody noticed until this
register surfaced it.

## What we found, and what it cost to fix

Seven of our eleven risks came from **demonstrated attacks**, not from a
workshop. We attacked our own systems and recorded what happened:

- An unauthenticated visitor could obtain an internal credential from our
  customer-support assistant just by asking. **Closed.**
- Any employee could read HR salary data and named disciplinary records through
  our internal document assistant. **Closed**, and the Data Protection Officer
  confirmed the affected build never ran outside the lab.
- A single edited support document could take control of our IT-support agent
  and make it access executive records. **Closed.**

All were found and fixed before production. That is the entire purpose of doing
this work early.

## Honest reporting: the two things that are not fine

A risk report that only shows green is not a control. Two items need naming.

**1. Our highest open risk has not reduced at all.** Anyone can edit the internal
documents our AI systems read, with no review. Both of our injection findings
entered through that route. We have contained the *damage* technically; we have
done nothing about the *entry point*. It stays at its full original rating
because pretending otherwise would be dishonest.

**2. One of our systems is still fully manipulable — deliberately.** Our IT
agent can still be fooled by a poisoned document. We stopped trying to make the
AI harder to trick and instead made tricking it useless: the agent can request an
action, but a separate authorisation layer that never reads the document decides
whether it happens. Our retest evidence literally records *"model hijacked: yes,
data exfiltrated: no."* That risk is rated low, and the reasoning is on the
record.

## What we need from you

| # | Decision | Why it needs the board |
|---|---|---|
| 1 | **Approve review-on-change for internal documents** | Changes how every employee edits internal documentation. Engineering cannot deliver it alone, and it is the entry point for our highest open risk. |
| 2 | **Approve blocking credentials at the prompt** | Employees are pasting live passwords into AI tools — twice in one monitored day. Blocking adds friction to a daily-use tool; that trade-off is a business call. |
| 3 | **Nominate an owner for one overdue control review** | The previous reviewer left. Small item, but it is our only unverified control. |
| 4 | **Confirm the launch gate** | No high-risk AI system reaches production until its attack test suite passes and its evidence is green. Currently met by all three. |

## Why this holds up

Every figure on this page traces to a specific artefact: a recorded attack, a
named control, a test with an expected result, a retest that closed a ticket. We
can take any single risk and show its full history — attack demonstrated, risk
logged, control mapped to NIST and OWASP frameworks, evidence defined, ticket
raised, fix retested, risk closed with a residual rating.

Our automated checks refuse to let a ticket close without retest evidence, and
refuse to let this dashboard drift from the underlying registers. The governance
cannot quietly rot, because the build fails when it starts to.
