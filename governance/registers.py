"""Load and validate the governance registers.

The registers are YAML because they are meant to be edited by people, reviewed
in pull requests, and diffed. This module gives them the property a spreadsheet
never has: **referential integrity that is checked**.

A risk citing a control that does not exist, or a control with no evidence
behind it, is the normal failure mode of a governance programme — the documents
drift apart quietly and nobody notices until an audit. Here it fails a test.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# Rating bands
BANDS = [(15, "critical"), (10, "high"), (5, "medium"), (0, "low")]


def _load_yaml(path: Path) -> dict:
    """Read a register file.

    PyYAML is a hard requirement rather than an optional one. An earlier version
    fell back to a hand-rolled parser when PyYAML was missing, and that parser
    mis-read the nested lists in the inventory — reporting 8 AI systems where
    there are 4. A governance register that is quietly wrong is worse than one
    that will not load, so this fails loudly instead.
    """
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - environment failure
        raise RuntimeError(
            "PyYAML is required to read the governance registers. "
            "Install it with: python -m pip install -r requirements.txt"
        ) from exc

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def band(score: int) -> str:
    for threshold, label in BANDS:
        if score >= threshold:
            return label
    return "low"


@dataclass
class Registers:
    systems: list[dict] = field(default_factory=list)
    risks: list[dict] = field(default_factory=list)
    controls: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    tickets: list[dict] = field(default_factory=list)

    # --- lookups ---------------------------------------------------------
    def system(self, sid: str) -> dict | None:
        return next((s for s in self.systems if s["id"] == sid), None)

    def risk(self, rid: str) -> dict | None:
        return next((r for r in self.risks if r["id"] == rid), None)

    def control(self, cid: str) -> dict | None:
        return next((c for c in self.controls if c["id"] == cid), None)

    def evidence_for(self, cid: str) -> list[dict]:
        return [e for e in self.evidence if e["control"] == cid]

    def tickets_for(self, rid: str) -> list[dict]:
        return [t for t in self.tickets if rid in str(t.get("risk", ""))]

    def risks_for_control(self, cid: str) -> list[dict]:
        return [r for r in self.risks if cid in (r.get("controls") or [])]

    # --- derived views ---------------------------------------------------
    def open_risks(self) -> list[dict]:
        return [r for r in self.risks if r.get("status") == "open"]

    def open_tickets(self) -> list[dict]:
        return [t for t in self.tickets if t.get("status") == "open"]

    def overdue_evidence(self) -> list[dict]:
        return [e for e in self.evidence if e.get("status") == "overdue"]

    def failing_evidence(self) -> list[dict]:
        return [e for e in self.evidence if e.get("status") == "fail"]

    def controls_without_evidence(self) -> list[dict]:
        return [c for c in self.controls if not self.evidence_for(c["id"])]

    def risks_by_residual(self) -> list[dict]:
        return sorted(
            self.risks, key=lambda r: r.get("residual_rating", 0), reverse=True
        )


def load_registers(data_dir: Path | None = None) -> Registers:
    d = data_dir or DATA_DIR
    return Registers(
        systems=_load_yaml(d / "inventory.yaml").get("systems", []),
        risks=_load_yaml(d / "risk_register.yaml").get("risks", []),
        controls=_load_yaml(d / "controls.yaml").get("controls", []),
        evidence=_load_yaml(d / "evidence.yaml").get("evidence", []),
        tickets=_load_yaml(d / "remediation.yaml").get("tickets", []),
    )


def validate(regs: Registers) -> list[str]:
    """Referential integrity across the registers.

    Returns a list of problems; empty means the governance chain is intact.
    """
    problems: list[str] = []
    system_ids = {s["id"] for s in regs.systems}
    control_ids = {c["id"] for c in regs.controls}
    risk_ids = {r["id"] for r in regs.risks}

    for r in regs.risks:
        if r.get("system") not in system_ids:
            problems.append(f"{r['id']}: unknown system '{r.get('system')}'")
        for cid in r.get("controls") or []:
            if cid not in control_ids:
                problems.append(f"{r['id']}: cites unknown control '{cid}'")
        if not r.get("controls"):
            problems.append(f"{r['id']}: no controls mapped")

    for c in regs.controls:
        if c.get("system") not in system_ids:
            problems.append(f"{c['id']}: unknown system '{c.get('system')}'")
        if not regs.evidence_for(c["id"]):
            problems.append(f"{c['id']}: no evidence defined - control is unverified")

    for e in regs.evidence:
        if e.get("control") not in control_ids:
            problems.append(f"{e['id']}: evidence for unknown control '{e.get('control')}'")
        if not e.get("proof_artefact"):
            problems.append(f"{e['id']}: no proof artefact recorded")

    for t in regs.tickets:
        for rid in str(t.get("risk", "")).split(","):
            rid = rid.strip()
            if rid and rid not in risk_ids:
                problems.append(f"{t['id']}: references unknown risk '{rid}'")
        if t.get("status") == "closed" and not t.get("retest_ref"):
            problems.append(f"{t['id']}: closed without a retest reference")

    return problems
