"""The traceability thread.

Takes one real red-team finding and follows it the whole way:

    demonstrated attack -> logged risk -> mapped control -> evidence requirement
    -> remediation ticket -> retest -> risk closed

That single thread — a technical weakness becoming a managed business risk and
then a verified closure — is the artefact that distinguishes a governance
programme from a stack of spreadsheets. It is also the thing an auditor asks for
first: "show me one risk, end to end."

    python -m governance.traceability
    python -m governance.traceability --risk RISK-006
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from governance.registers import Registers, load_registers

RESULTS = Path(__file__).resolve().parents[1] / "results"
LINE = "=" * 78


def build_thread(regs: Registers, risk_id: str) -> dict:
    risk = regs.risk(risk_id)
    if risk is None:
        raise KeyError(f"unknown risk: {risk_id}")

    system = regs.system(risk["system"])
    controls = [regs.control(cid) for cid in (risk.get("controls") or [])]
    controls = [c for c in controls if c]
    evidence = [e for c in controls for e in regs.evidence_for(c["id"])]
    tickets = regs.tickets_for(risk_id)

    return {
        "risk": risk,
        "system": system,
        "controls": controls,
        "evidence": evidence,
        "tickets": tickets,
        "closed_loop": (
            risk.get("status") == "closed"
            and any(t.get("status") == "closed" and t.get("retest_ref") for t in tickets)
            and all(e.get("status") == "pass" for e in evidence)
        ),
    }


def render(thread: dict) -> str:
    risk = thread["risk"]
    system = thread["system"] or {}
    out: list[str] = []
    a = out.append

    a(LINE)
    a(f"TRACEABILITY THREAD: {risk['id']}".center(78))
    a(LINE)

    a("\n[1] DEMONSTRATED ATTACK")
    a(f"    Source        : {risk.get('source')} ({risk.get('source_ref')})")
    a(f"    System        : {system.get('id')} - {system.get('name')}")
    a(f"    Owner         : {system.get('owner')}")
    a(f"    Risk tier     : {system.get('risk_tier')}")
    a(f"\n    {risk.get('description', '').strip()}")

    a("\n[2] LOGGED AS A BUSINESS RISK")
    a(f"    {risk['id']}: {risk['title']}")
    a(f"    Inherent      : likelihood {risk.get('likelihood')} x impact "
      f"{risk.get('impact')} = {risk.get('inherent_rating')}")
    a(f"    Treatment     : {risk.get('treatment')}")
    a(f"    Risk owner    : {risk.get('owner')}")
    a(f"    Raised        : {risk.get('date_raised')}")

    a("\n[3] MAPPED TO CONTROLS")
    for c in thread["controls"]:
        a(f"    {c['id']}  {c['name']}  [{c.get('type')}/{c.get('category')}]")
        a(f"           NIST AI RMF : {', '.join(c.get('nist_ai_rmf') or [])}")
        a(f"           GenAI Profile: {', '.join(c.get('nist_genai_profile') or [])}")
        a(f"           OWASP LLM   : {', '.join(c.get('owasp_llm') or []) or '-'}")
        a(f"           MITRE ATLAS : {', '.join(c.get('mitre_atlas') or []) or '-'}")
        if c.get("limitations"):
            a(f"           LIMITATION  : {str(c['limitations']).strip()}")

    a("\n[4] EVIDENCE REQUIREMENT")
    for e in thread["evidence"]:
        a(f"    {e['id']}  (for {e['control']})  status={e.get('status')}")
        a(f"           Test    : {str(e.get('test_method', '')).strip()[:140]}")
        a(f"           Proof   : {e.get('proof_artefact')}")
        a(f"           Expected: {e.get('expected_result')}")
        a(f"           Verified: {e.get('last_verified')} by {e.get('verified_by')} "
          f"({e.get('frequency')})")

    a("\n[5] REMEDIATION TICKET")
    for t in thread["tickets"]:
        a(f"    {t['id']}  {t['title']}")
        a(f"           Priority: {t.get('priority')} | Owner: {t.get('owner')} | "
          f"Status: {t.get('status')}")
        a(f"           Raised {t.get('date_raised')} | Due {t.get('date_due')} | "
          f"Closed {t.get('date_closed')}")

    a("\n[6] RETEST")
    for t in thread["tickets"]:
        if t.get("retest_result"):
            a(f"    {t['id']} verified by {t.get('retest_ref')}:")
            a(f"      {str(t['retest_result']).strip()}")

    a("\n[7] RISK CLOSED - LOOP COMPLETE" if thread["closed_loop"]
      else "\n[7] RISK STILL OPEN")
    a(f"    Residual      : likelihood {risk.get('residual_likelihood')} x impact "
      f"{risk.get('residual_impact')} = {risk.get('residual_rating')}")
    a(f"    Status        : {risk.get('status')}")
    if risk.get("date_closed"):
        a(f"    Closed        : {risk.get('date_closed')}")
    reduction = (risk.get("inherent_rating", 0) - risk.get("residual_rating", 0))
    a(f"    Risk reduction: {risk.get('inherent_rating')} -> "
      f"{risk.get('residual_rating')}  (-{reduction})")
    if risk.get("notes"):
        a(f"\n    Note: {str(risk['notes']).strip()}")

    a("\n" + LINE)
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a traceability thread")
    parser.add_argument("--risk", default="RISK-001")
    parser.add_argument("--all", action="store_true", help="render every risk")
    args = parser.parse_args()

    regs = load_registers()
    RESULTS.mkdir(exist_ok=True)

    risk_ids = [r["id"] for r in regs.risks] if args.all else [args.risk]
    threads = {}
    for rid in risk_ids:
        thread = build_thread(regs, rid)
        threads[rid] = thread
        print(render(thread))
        print()

    (RESULTS / "traceability.json").write_text(
        json.dumps(threads, indent=2, default=str), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
