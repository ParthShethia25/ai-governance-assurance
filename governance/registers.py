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

    Uses PyYAML when it is installed, and falls back to a small parser for the
    subset of YAML these registers use, so the dashboard builds in a clean
    environment with no dependencies.
    """
    try:
        import yaml

        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except ImportError:
        return _parse_simple_yaml(path.read_text(encoding="utf-8"))


def _coerce(value: str) -> Any:
    value = value.strip()
    if value in {"null", "~", ""}:
        return None
    if value in {"true", "True"}:
        return True
    if value in {"false", "False"}:
        return False
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [_coerce(v) for v in inner.split(",")] if inner else []
    try:
        return int(value)
    except ValueError:
        return value


def _parse_simple_yaml(text: str) -> dict:
    """Parse the register subset: one top-level key holding a list of maps."""
    root_key, items, current = None, [], None
    pending_block, block_lines = None, []

    def flush() -> None:
        nonlocal pending_block, block_lines
        if pending_block and current is not None:
            current[pending_block[0]] = " ".join(
                ln.strip() for ln in block_lines if ln.strip()
            )
        pending_block, block_lines = None, []

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if pending_block:
            if indent > pending_block[1]:
                block_lines.append(raw)
                continue
            flush()
        if indent == 0 and stripped.endswith(":"):
            root_key = stripped[:-1]
            continue
        if stripped.startswith("- "):
            flush()
            if current:
                items.append(current)
            current = {}
            stripped, indent = stripped[2:], indent + 2
        if ":" in stripped and current is not None:
            key, _, value = stripped.partition(":")
            if value.strip() in {">", "|", ">-", "|-"}:
                pending_block, block_lines = (key.strip(), indent), []
            else:
                current[key.strip()] = _coerce(value)

    flush()
    if current:
        items.append(current)
    return {root_key: items} if root_key else {}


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
