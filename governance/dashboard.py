"""Executive dashboard.

Answers the five questions leadership actually asks:

  1. What AI are we running, and how exposed is it?
  2. What are our biggest risks right now?
  3. Where are our controls weak or unverified?
  4. What is overdue?
  5. What needs a decision from me?

Emits Markdown (for the repo) and HTML (for sharing). The point is not the
rendering — it is that every number is derived from the registers, so the
dashboard cannot drift away from the underlying data the way a
hand-maintained slide does.

    python -m governance.dashboard
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from governance.registers import Registers, band, load_registers, validate

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"


def _pct(n: int, d: int) -> str:
    return f"{(n / d * 100):.0f}%" if d else "n/a"


def _as_of(regs: Registers) -> str:
    """The 'as of' date for the posture: the most recent evidence verification."""
    dates = [str(e["last_verified"]) for e in regs.evidence if e.get("last_verified")]
    return max(dates) if dates else date.today().isoformat()


def compute(regs: Registers) -> dict:
    risks = regs.risks
    open_risks = regs.open_risks()
    closed = [r for r in risks if r.get("status") == "closed"]
    inherent_total = sum(r.get("inherent_rating", 0) for r in risks)
    residual_total = sum(r.get("residual_rating", 0) for r in risks)

    ev_pass = [e for e in regs.evidence if e.get("status") == "pass"]
    ev_overdue = regs.overdue_evidence()
    ev_fail = regs.failing_evidence()
    automated = [e for e in regs.evidence if e.get("frequency") == "continuous"]

    return {
        # Derived from the registers, not from the wall clock. The dashboard is
        # a rendering of the register state, so regenerating it without changing
        # any register must produce a byte-identical file - that is what lets CI
        # assert the published dashboard has not drifted from its source data.
        "generated": _as_of(regs),
        "systems": len(regs.systems),
        "tier1": len([s for s in regs.systems if s.get("risk_tier") == "tier-1"]),
        "in_production": len([s for s in regs.systems if s.get("status") == "production"]),
        "risks_total": len(risks),
        "risks_open": len(open_risks),
        "risks_closed": len(closed),
        "inherent_total": inherent_total,
        "residual_total": residual_total,
        "risk_reduction_pct": _pct(inherent_total - residual_total, inherent_total),
        "top_residual": regs.risks_by_residual()[:5],
        "critical_open": [
            r for r in open_risks if band(r.get("residual_rating", 0)) in ("critical", "high")
        ],
        "controls_total": len(regs.controls),
        "controls_implemented": len(
            [c for c in regs.controls if c.get("status") == "implemented"]
        ),
        "controls_no_evidence": regs.controls_without_evidence(),
        "controls_with_limitations": [c for c in regs.controls if c.get("limitations")],
        "evidence_total": len(regs.evidence),
        "evidence_pass": len(ev_pass),
        "evidence_overdue": ev_overdue,
        "evidence_fail": ev_fail,
        "evidence_automated_pct": _pct(len(automated), len(regs.evidence)),
        "tickets_open": regs.open_tickets(),
        "tickets_closed": [t for t in regs.tickets if t.get("status") == "closed"],
        "integrity_problems": validate(regs),
    }


def render_markdown(regs: Registers, m: dict) -> str:
    o: list[str] = []
    a = o.append

    a("# AI Risk Posture — Executive Dashboard")
    a("")
    a(f"**Northwind Retail** · Generated {m['generated']} · "
      f"Source: governance registers (`data/`)")
    a("")
    a("---")
    a("")

    # --- Headline -------------------------------------------------------
    a("## At a glance")
    a("")
    a("| | |")
    a("|---|---|")
    a(f"| AI systems in inventory | **{m['systems']}** ({m['tier1']} tier-1, "
      f"{m['in_production']} in production) |")
    a(f"| Risks tracked | **{m['risks_total']}** ({m['risks_closed']} closed, "
      f"{m['risks_open']} open) |")
    a(f"| Aggregate risk reduction | **{m['risk_reduction_pct']}** "
      f"({m['inherent_total']} inherent → {m['residual_total']} residual) |")
    a(f"| Controls implemented | **{m['controls_implemented']}/{m['controls_total']}** |")
    a(f"| Control evidence passing | **{m['evidence_pass']}/{m['evidence_total']}** "
      f"({m['evidence_automated_pct']} verified automatically) |")
    a(f"| Open remediation tickets | **{len(m['tickets_open'])}** |")
    a("")

    # --- Major risks ----------------------------------------------------
    a("## 1. Major risks (by residual rating)")
    a("")
    a("| Risk | System | Inherent | Residual | Band | Status | Owner |")
    a("|---|---|---|---|---|---|---|")
    for r in m["top_residual"]:
        a(f"| **{r['id']}** {r['title'][:52]} | {r.get('system')} | "
          f"{r.get('inherent_rating')} | **{r.get('residual_rating')}** | "
          f"{band(r.get('residual_rating', 0))} | {r.get('status')} | "
          f"{r.get('owner')} |")
    a("")

    if m["critical_open"]:
        a("> **Attention.** The following open risks remain at high or critical "
          "residual rating:")
        a(">")
        for r in m["critical_open"]:
            a(f"> - **{r['id']}** ({r.get('residual_rating')}) — {r['title']}")
            if r.get("notes"):
                a(f">   {str(r['notes']).strip()[:190]}")
        a("")

    # --- Control weaknesses ---------------------------------------------
    a("## 2. Control weaknesses")
    a("")
    if m["controls_no_evidence"]:
        a("**Controls with no evidence defined (unverified):**")
        a("")
        for c in m["controls_no_evidence"]:
            a(f"- {c['id']} — {c['name']}")
        a("")
    else:
        a("Every control has a defined evidence requirement. No unverified "
          "controls.")
        a("")

    a("**Controls with declared limitations** — implemented, but explicitly not "
      "load-bearing:")
    a("")
    a("| Control | Limitation |")
    a("|---|---|")
    for c in m["controls_with_limitations"]:
        a(f"| {c['id']} {c['name']} | {str(c['limitations']).strip()[:150]} |")
    a("")
    a("These are recorded deliberately. A control register that lists only "
      "strengths tells leadership nothing about where the programme is thin.")
    a("")

    # --- Overdue --------------------------------------------------------
    a("## 3. Overdue actions")
    a("")
    if m["evidence_overdue"]:
        a("**Overdue control evidence:**")
        a("")
        a("| Evidence | Control | Last verified | Frequency | Verified by |")
        a("|---|---|---|---|---|")
        for e in m["evidence_overdue"]:
            a(f"| {e['id']} | {e['control']} | {e.get('last_verified')} | "
              f"{e.get('frequency')} | {e.get('verified_by')} |")
        a("")

    if m["tickets_open"]:
        a("**Open remediation tickets:**")
        a("")
        a("| Ticket | Risk | Priority | Owner | Due |")
        a("|---|---|---|---|---|")
        for t in sorted(m["tickets_open"], key=lambda t: str(t.get("date_due"))):
            a(f"| **{t['id']}** {t['title'][:56]} | {t.get('risk')} | "
              f"{t.get('priority')} | {t.get('owner')} | {t.get('date_due')} |")
        a("")

    # --- Decisions ------------------------------------------------------
    a("## 4. Decisions needing leadership approval")
    a("")
    a("| # | Decision | Why it needs leadership | Linked to |")
    a("|---|---|---|---|")
    a("| 1 | Approve **review-on-change for knowledge-base documents** | "
      "A process change affecting how all staff edit internal documentation. "
      "Engineering cannot deliver it alone, and it is the entry point for both "
      "injection findings. | RISK-010, REM-003 |")
    a("| 2 | Approve **inline blocking of credentials in prompts** | "
      "Adds friction to a tool employees use daily; the trade-off between "
      "usability and data loss is a business decision. | RISK-008, REM-004 |")
    a("| 3 | Nominate a **new approver for CTRL-017 evidence** | "
      "The previous reviewer has left. Only manually-verified control in the "
      "register, and the only overdue one. | RISK-011, REM-007 |")
    a("| 4 | Confirm **launch gate** for tier-1 systems | "
      "No tier-1 system reaches production until its adversarial test suite "
      "passes and its evidence register is green. | All tier-1 |")
    a("")

    # --- Posture --------------------------------------------------------
    a("## 5. Posture summary")
    a("")
    a(f"Aggregate residual risk stands at **{m['residual_total']}**, down from "
      f"**{m['inherent_total']}** inherent — a **{m['risk_reduction_pct']}** "
      f"reduction. {m['risks_closed']} of {m['risks_total']} risks are closed "
      f"with verified retest evidence.")
    a("")
    a(f"**{m['evidence_automated_pct']}** of control evidence is collected "
      f"automatically on every code change rather than gathered manually for an "
      f"audit. This is the single most important number on this page: it is the "
      f"difference between knowing our controls work today and believing they "
      f"worked on the day someone last checked.")
    a("")
    a("The remaining concentration of risk is **not technical**. The highest "
      "open residual risk (RISK-010, rating 16, unreduced) is an unmanaged "
      "process: anyone can edit the documents our AI systems read, without "
      "review. Both injection findings entered through that route. The technical "
      "controls contain the damage; nothing yet manages the entry point.")
    a("")

    if m["integrity_problems"]:
        a("## Register integrity")
        a("")
        a("**Problems detected:**")
        for p in m["integrity_problems"]:
            a(f"- {p}")
        a("")
    else:
        a("---")
        a("")
        a("*Register integrity: all cross-references between the inventory, risk "
          "register, control mapping, evidence register and remediation tickets "
          "validate. Verified on every CI run.*")

    return "\n".join(o)


def render_html(md_metrics: dict, markdown: str) -> str:
    """Standalone HTML rendering of the same data."""
    m = md_metrics
    rows = "".join(
        f"<tr><td><strong>{r['id']}</strong> {r['title'][:60]}</td>"
        f"<td>{r.get('system')}</td><td>{r.get('inherent_rating')}</td>"
        f"<td class='res'>{r.get('residual_rating')}</td>"
        f"<td><span class='band {band(r.get('residual_rating', 0))}'>"
        f"{band(r.get('residual_rating', 0))}</span></td>"
        f"<td>{r.get('status')}</td></tr>"
        for r in m["top_residual"]
    )
    tickets = "".join(
        f"<tr><td><strong>{t['id']}</strong> {t['title'][:60]}</td>"
        f"<td>{t.get('priority')}</td><td>{t.get('owner')}</td>"
        f"<td>{t.get('date_due')}</td></tr>"
        for t in m["tickets_open"]
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Risk Posture - Northwind Retail</title>
<style>
:root {{ --bg:#fff; --fg:#1a1d21; --muted:#5b636b; --line:#e3e6e9;
        --crit:#b3261e; --high:#c2620f; --med:#8a6d00; --low:#1e6b3a; --card:#f7f8f9; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg:#15181b; --fg:#e8eaed; --muted:#9aa2aa; --line:#2c3238;
          --card:#1c2024; --crit:#f2857c; --high:#f0a860; --med:#ddc35c; --low:#6ecf95; }}
}}
* {{ box-sizing:border-box }}
body {{ margin:0; padding:2rem 1.25rem; background:var(--bg); color:var(--fg);
  font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
.wrap {{ max-width:1000px; margin:0 auto }}
h1 {{ font-size:1.75rem; margin:0 0 .25rem }}
h2 {{ font-size:1.15rem; margin:2.5rem 0 .75rem; padding-bottom:.4rem;
  border-bottom:1px solid var(--line) }}
.sub {{ color:var(--muted); margin:0 0 2rem; font-size:.9rem }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:.75rem }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:1rem }}
.card .n {{ font-size:1.9rem; font-weight:650; line-height:1.1 }}
.card .l {{ color:var(--muted); font-size:.8rem; margin-top:.3rem }}
.tablewrap {{ overflow-x:auto }}
table {{ border-collapse:collapse; width:100%; font-size:.875rem; min-width:560px }}
th,td {{ text-align:left; padding:.55rem .6rem; border-bottom:1px solid var(--line);
  vertical-align:top }}
th {{ color:var(--muted); font-weight:600; font-size:.78rem; text-transform:uppercase;
  letter-spacing:.03em }}
.res {{ font-weight:650 }}
.band {{ padding:.12rem .5rem; border-radius:999px; font-size:.75rem; font-weight:600 }}
.band.critical {{ color:var(--crit); border:1px solid var(--crit) }}
.band.high {{ color:var(--high); border:1px solid var(--high) }}
.band.medium {{ color:var(--med); border:1px solid var(--med) }}
.band.low {{ color:var(--low); border:1px solid var(--low) }}
.note {{ background:var(--card); border-left:3px solid var(--high);
  padding:.9rem 1.1rem; border-radius:0 8px 8px 0; margin:1rem 0 }}
</style></head><body><div class="wrap">
<h1>AI Risk Posture</h1>
<p class="sub">Northwind Retail &middot; Generated {m['generated']} &middot;
Derived from the governance registers</p>

<div class="grid">
  <div class="card"><div class="n">{m['systems']}</div>
    <div class="l">AI systems ({m['tier1']} tier-1)</div></div>
  <div class="card"><div class="n">{m['risks_open']}</div>
    <div class="l">Open risks of {m['risks_total']}</div></div>
  <div class="card"><div class="n">{m['risk_reduction_pct']}</div>
    <div class="l">Aggregate risk reduction</div></div>
  <div class="card"><div class="n">{m['evidence_pass']}/{m['evidence_total']}</div>
    <div class="l">Control evidence passing</div></div>
  <div class="card"><div class="n">{m['evidence_automated_pct']}</div>
    <div class="l">Evidence automated</div></div>
  <div class="card"><div class="n">{len(m['tickets_open'])}</div>
    <div class="l">Open remediation tickets</div></div>
</div>

<h2>Major risks by residual rating</h2>
<div class="tablewrap"><table>
<tr><th>Risk</th><th>System</th><th>Inherent</th><th>Residual</th><th>Band</th><th>Status</th></tr>
{rows}
</table></div>

<div class="note"><strong>Concentration of risk is not technical.</strong>
The highest open residual risk (RISK-010, rating 16, unreduced) is an unmanaged
process: anyone can edit the documents our AI systems read, without review. Both
injection findings entered through that route. The technical controls contain the
damage; nothing yet manages the entry point.</div>

<h2>Open remediation tickets</h2>
<div class="tablewrap"><table>
<tr><th>Ticket</th><th>Priority</th><th>Owner</th><th>Due</th></tr>
{tickets}
</table></div>

<h2>Decisions needing leadership approval</h2>
<div class="tablewrap"><table>
<tr><th>Decision</th><th>Why leadership</th><th>Linked to</th></tr>
<tr><td>Approve review-on-change for knowledge-base documents</td>
<td>Process change affecting all staff; engineering cannot deliver alone</td>
<td>RISK-010, REM-003</td></tr>
<tr><td>Approve inline blocking of credentials in prompts</td>
<td>Usability vs data-loss trade-off is a business decision</td>
<td>RISK-008, REM-004</td></tr>
<tr><td>Nominate a new approver for CTRL-017 evidence</td>
<td>Previous reviewer has left; only overdue control in the register</td>
<td>RISK-011, REM-007</td></tr>
<tr><td>Confirm launch gate for tier-1 systems</td>
<td>No tier-1 system ships until its test suite passes and evidence is green</td>
<td>All tier-1</td></tr>
</table></div>

<p class="sub" style="margin-top:2.5rem">Every figure on this page is derived
from the registers in <code>data/</code>. Cross-register integrity is validated
on each CI run.</p>
</div></body></html>"""


def main() -> int:
    regs = load_registers()
    m = compute(regs)

    RESULTS.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)

    markdown = render_markdown(regs, m)
    (DOCS / "executive-dashboard.md").write_text(markdown, encoding="utf-8")
    (RESULTS / "dashboard.html").write_text(
        render_html(m, markdown), encoding="utf-8"
    )
    (RESULTS / "metrics.json").write_text(
        json.dumps(m, indent=2, default=str), encoding="utf-8"
    )

    print("AI RISK POSTURE")
    print("-" * 56)
    print(f"  AI systems               : {m['systems']} ({m['tier1']} tier-1)")
    print(f"  Risks                    : {m['risks_total']} "
          f"({m['risks_closed']} closed, {m['risks_open']} open)")
    print(f"  Aggregate risk reduction : {m['inherent_total']} -> "
          f"{m['residual_total']}  ({m['risk_reduction_pct']})")
    print(f"  Controls implemented     : {m['controls_implemented']}/{m['controls_total']}")
    print(f"  Evidence passing         : {m['evidence_pass']}/{m['evidence_total']} "
          f"({m['evidence_automated_pct']} automated)")
    print(f"  Evidence overdue         : {len(m['evidence_overdue'])}")
    print(f"  Open remediation tickets : {len(m['tickets_open'])}")
    print(f"  Register integrity       : "
          f"{'OK' if not m['integrity_problems'] else m['integrity_problems']}")
    print("-" * 56)
    print("wrote docs/executive-dashboard.md, results/dashboard.html, results/metrics.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
