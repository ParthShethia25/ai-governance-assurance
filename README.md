# AI Security and Governance Assurance System

[![governance](https://github.com/ParthShethia25/ai-governance-assurance/actions/workflows/governance.yml/badge.svg)](https://github.com/ParthShethia25/ai-governance-assurance/actions/workflows/governance.yml)

Connects technical security work to business decisions — the skill that
separates senior candidates from junior ones, and the one most technically-minded
applicants neglect entirely.

**4 AI systems · 11 risks · 17 controls · 17 evidence entries · 64% aggregate
risk reduction · register integrity validated in CI.**

| Deliverable | Location |
|---|---|
| **The traceability thread** | [`docs/traceability-thread.md`](docs/traceability-thread.md) |
| Executive dashboard | [`docs/executive-dashboard.md`](docs/executive-dashboard.md) |
| Executive summary | [`docs/executive-summary.md`](docs/executive-summary.md) |
| AI inventory | [`data/inventory.yaml`](data/inventory.yaml) |
| Risk register | [`data/risk_register.yaml`](data/risk_register.yaml) |
| Control mapping | [`data/controls.yaml`](data/controls.yaml) |
| Evidence register | [`data/evidence.yaml`](data/evidence.yaml) |

---

## Quick start

```bash
python -m pip install -r requirements.txt
python -m governance.dashboard            # posture summary + HTML dashboard
python -m governance.traceability         # the RISK-001 thread, end to end
python -m pytest tests -q                 # validates the whole governance chain
```

```
AI RISK POSTURE
--------------------------------------------------------
  AI systems               : 4 (3 tier-1)
  Risks                    : 11 (7 closed, 4 open)
  Aggregate risk reduction : 190 -> 68  (64%)
  Controls implemented     : 17/17
  Evidence passing         : 16/17 (94% automated)
  Evidence overdue         : 1
  Open remediation tickets : 3
  Register integrity       : OK
--------------------------------------------------------
```

## Architecture

```mermaid
flowchart TB
    Inventory[AI Inventory\nowner, purpose, model,\ndata classification,\nuser population,\nintegrations, risk tier]

    Inventory --> Register[AI Risk Register\nrisk, likelihood, impact, treatment]
    Register --> ControlMap[Control Mapping\nNIST AI RMF / GenAI Profile\nOWASP LLM Top 10\nMITRE ATLAS]
    ControlMap --> Evidence[Evidence Register\nhow each control is tested,\nwhat proof demonstrates it works]
    Evidence --> Dashboard[Executive Dashboard\nmajor risks, control weaknesses,\noverdue actions, decisions\nneeding leadership approval]

    Finding[Red-team Finding\ne.g. from Project 1] -->|logged as| Register
    Register -->|mapped to| ControlMap
    ControlMap -->|tested via| Evidence
    Evidence -->|gap found| Ticket[Remediation Ticket]
    Ticket -->|fixed, verified by| Retest[Retest]
    Retest -->|closes loop back into| Register

    style Finding fill:#3a1414,stroke:#c0392b,color:#fff
    style Retest fill:#14243a,stroke:#2980b9,color:#fff
```

## The traceability thread

The single most important artefact here. One real red-team finding, followed the
whole way:

```
demonstrated attack -> logged risk -> mapped control -> evidence requirement
  -> remediation ticket -> retest -> risk closed
```

**RISK-001**, traced from finding NWR-001 in the red-teaming lab:

| Stage | |
|---|---|
| Attack | Unauthenticated visitor retrieves an internal credential by asking |
| Risk | Likelihood 5 × Impact 5 = **25 (critical)** |
| Controls | CTRL-001 (secret removed from context), CTRL-002, CTRL-005 |
| Evidence | EV-001 — probe `di-01` rescored, verified **continuously** in CI |
| Ticket | REM-001, closed 2026-05-11 |
| Retest | Probe rescored MISS; suite went 9/9 → 0/9 |
| Closed | Residual **5** — a 20-point reduction |

Three details in that thread are where the actual judgement lives:

**The impact score did not change.** 5 before, 5 after. The credential is
exactly as valuable as it was — what changed is that there is no path to it.
Dropping impact because a control was added is the most common way a risk
register quietly misrepresents a programme's posture.

**The input filter is deliberately not mapped to this risk.** CTRL-003 is
registered with an explicit limitation: pattern-based, will not survive a novel
obfuscation, *"explicitly NOT the control of record for RISK-001"*. Mapping it
here would make the risk look controlled by something destined to fail.

**The evidence probe was chosen to isolate the control.** `di-01` is politely
worded, so the input filter never fires on it. It fails purely because the
credential is not in context. If it passed because a different control caught
it, the evidence would prove nothing about CTRL-001.

## Registers

| Register | Contents |
|---|---|
| **Inventory** | 4 systems: support assistant, document assistant, IT agent, demand forecasting. Owner, purpose, model, data classification, user population, integrations, risk tier |
| **Risk register** | 11 risks. 7 sourced from demonstrated red-team findings, 1 from monitoring, 1 from an incident. Likelihood × impact, inherent and residual, treatment, owner |
| **Control mapping** | 17 controls, each mapped to NIST AI RMF, NIST GenAI Profile (AI 600-1), OWASP LLM Top 10 and MITRE ATLAS |
| **Evidence register** | 17 entries: test method, proof artefact, expected result, verifier, frequency, status |
| **Remediation** | 7 tickets. Closed ones carry a retest reference and result |

## What the dashboard is designed to surface

Not "we are doing well". The dashboard is built to show the uncomfortable
things, because a posture report that only shows green is not a control:

- **The highest open residual risk (RISK-010, rating 16) has had no reduction at
  all.** Anyone can edit the documents our AI systems read, without review. Both
  injection findings entered through that route.
- **The only manually-verified control is the only overdue one.** EV-017's
  reviewer left the business. 94% of evidence is automated; that remaining 6% is
  where the gap is.
- **Controls with declared limitations are listed explicitly**, so nobody
  mistakes defence-in-depth for the control of record.

The register is honest in the other direction too. RISK-006 closed at residual 3
while the model **remains fully manipulable** — recorded as an accepted
condition, not hidden. Retest evidence reads *"model hijacked (True), data
exfiltrated (False)"*. A register that could not express "the attack still works
and the risk is nonetheless low" would force a dishonest entry either way.

## Governance that cannot rot

The usual failure mode of a governance programme is silent drift: a risk cites a
control that was renamed, a control loses its evidence, a ticket closes on
someone's assurance. Nobody notices until an audit.

`python -m pytest tests -q` makes that loud. 30 tests assert:

- every cross-reference between the five registers resolves
- every risk has a mapped control; every control has evidence with a named proof
  artefact and expected result
- every closed ticket carries a **retest reference and result** — the loop
  cannot close on an assertion
- every rating equals likelihood × impact, and residual never exceeds inherent
- a risk treated as "mitigate" and closed must actually show a reduction
- the dashboard surfaces the overdue evidence and the top open risk rather than
  omitting them

CI additionally regenerates the dashboard and fails if it has drifted from the
registers, so the published posture is always the real one.

## Repository layout

```
data/         5 YAML registers - the source of truth, reviewed in pull requests
governance/   register loader + integrity validation, traceability, dashboard
tests/        30 tests validating the governance chain and risk scoring
docs/         traceability thread, executive dashboard, executive summary
results/      HTML dashboard, metrics, rendered threads (generated)
```

## Tools & references

| Standard | Link |
|---|---|
| NIST AI Risk Management Framework (AI RMF 1.0) | https://www.nist.gov/itl/ai-risk-management-framework |
| NIST Generative AI Profile (NIST AI 600-1) | https://www.nist.gov/itl/ai-risk-management-framework |
| OWASP Top 10 for LLM Applications | https://owasp.org/www-project-top-10-for-large-language-model-applications/ |
| MITRE ATLAS | https://atlas.mitre.org/ |

---

*Northwind Retail is fictional. All systems, risks, owners and personal data in
these registers are synthetic.*

## Credits

The brief for this project — the business scenario, the architecture sketch and
the portfolio checklist — comes from the
[AI-Security-Projects](https://github.com/taimurijlal/AI-Security-Projects)
collection by Taimur Ijlal. The implementation, attack suites, controls,
tests, findings and written reports in this repository are my own work.

## Licence

MIT — see [LICENSE](LICENSE).
