"""Governance assurance tests.

A governance programme fails quietly. The registers drift apart, a control loses
its evidence, a ticket closes without a retest, and nobody notices until an
audit. These tests make that drift loud.
"""
from __future__ import annotations

import pytest

from governance.dashboard import compute
from governance.registers import band, load_registers, validate
from governance.traceability import build_thread


@pytest.fixture(scope="module")
def regs():
    return load_registers()


@pytest.fixture(scope="module")
def metrics(regs):
    return compute(regs)


# --- Register integrity ----------------------------------------------------
def test_registers_load(regs):
    assert len(regs.systems) == 4
    assert regs.risks and regs.controls and regs.evidence and regs.tickets


def test_cross_register_integrity(regs):
    """Every reference between registers resolves."""
    problems = validate(regs)
    assert problems == [], f"governance chain broken: {problems}"


def test_every_risk_has_a_mapped_control(regs):
    for risk in regs.risks:
        assert risk.get("controls"), f"{risk['id']} has no control mapped"


def test_every_control_has_evidence(regs):
    """A control with no evidence requirement is an unverified assertion."""
    orphans = regs.controls_without_evidence()
    assert not orphans, f"controls lacking evidence: {[c['id'] for c in orphans]}"


def test_every_control_maps_to_a_framework(regs):
    for c in regs.controls:
        assert c.get("nist_ai_rmf"), f"{c['id']} not mapped to NIST AI RMF"
        assert c.get("nist_genai_profile"), f"{c['id']} not mapped to GenAI Profile"


def test_closed_tickets_carry_retest_evidence(regs):
    """The loop only closes on a retest, never on someone's say-so."""
    for t in regs.tickets:
        if t.get("status") == "closed":
            assert t.get("retest_ref"), f"{t['id']} closed with no retest reference"
            assert t.get("retest_result"), f"{t['id']} closed with no retest result"


def test_closed_risks_have_a_closure_date(regs):
    for r in regs.risks:
        if r.get("status") == "closed":
            assert r.get("date_closed"), f"{r['id']} closed with no date"


def test_every_evidence_entry_names_a_proof_artefact(regs):
    for e in regs.evidence:
        assert e.get("proof_artefact"), f"{e['id']} has no proof artefact"
        assert e.get("expected_result"), f"{e['id']} has no expected result"


# --- Risk scoring ----------------------------------------------------------
def test_inherent_rating_matches_likelihood_times_impact(regs):
    for r in regs.risks:
        assert r["inherent_rating"] == r["likelihood"] * r["impact"], (
            f"{r['id']} inherent rating does not match its scores"
        )


def test_residual_rating_matches_residual_scores(regs):
    for r in regs.risks:
        assert r["residual_rating"] == r["residual_likelihood"] * r["residual_impact"], (
            f"{r['id']} residual rating does not match its scores"
        )


def test_residual_never_exceeds_inherent(regs):
    """A control cannot make a risk worse. If it did, the scoring is wrong."""
    for r in regs.risks:
        assert r["residual_rating"] <= r["inherent_rating"], (
            f"{r['id']} residual exceeds inherent"
        )


def test_mitigated_risks_actually_reduce_risk(regs):
    """'Treatment: mitigate' with no reduction is a gap, not a mitigation."""
    for r in regs.risks:
        if r.get("treatment") == "mitigate" and r.get("status") == "closed":
            assert r["residual_rating"] < r["inherent_rating"], (
                f"{r['id']} closed as mitigated but risk did not reduce"
            )


@pytest.mark.parametrize("score,expected", [
    (25, "critical"), (15, "critical"), (14, "high"), (10, "high"),
    (9, "medium"), (5, "medium"), (4, "low"), (0, "low"),
])
def test_band_boundaries(score, expected):
    assert band(score) == expected


# --- Traceability ----------------------------------------------------------
def test_risk_001_thread_is_complete(regs):
    """The headline artefact: one finding, followed end to end."""
    thread = build_thread(regs, "RISK-001")
    assert thread["risk"]["source"] == "red-team"
    assert thread["controls"], "no controls in the thread"
    assert thread["evidence"], "no evidence in the thread"
    assert thread["tickets"], "no remediation ticket in the thread"
    assert thread["closed_loop"], "the loop does not close"


def test_risk_006_agent_thread_is_complete(regs):
    thread = build_thread(regs, "RISK-006")
    assert thread["closed_loop"]
    assert any(t.get("retest_result") for t in thread["tickets"])


def test_every_red_team_risk_traces_to_a_source(regs):
    for r in regs.risks:
        if r.get("source") == "red-team":
            assert r.get("source_ref"), f"{r['id']} has no source reference"


def test_all_threads_build(regs):
    for risk in regs.risks:
        thread = build_thread(regs, risk["id"])
        assert thread["risk"]["id"] == risk["id"]


def test_unknown_risk_raises(regs):
    with pytest.raises(KeyError):
        build_thread(regs, "RISK-999")


# --- Dashboard -------------------------------------------------------------
def test_dashboard_metrics_are_consistent(metrics, regs):
    assert metrics["systems"] == len(regs.systems)
    assert metrics["risks_open"] + metrics["risks_closed"] == metrics["risks_total"]
    assert metrics["residual_total"] <= metrics["inherent_total"]


def test_dashboard_surfaces_overdue_evidence(metrics):
    """The overdue item must not be quietly omitted - that is the whole point."""
    assert metrics["evidence_overdue"], "dashboard is hiding overdue evidence"
    assert any(e["id"] == "EV-017" for e in metrics["evidence_overdue"])


def test_dashboard_surfaces_open_high_risks(metrics):
    ids = {r["id"] for r in metrics["critical_open"]}
    assert "RISK-010" in ids, "highest open residual risk not surfaced"


def test_dashboard_reports_control_limitations(metrics):
    """Controls declared as not load-bearing must appear, not be hidden."""
    ids = {c["id"] for c in metrics["controls_with_limitations"]}
    assert "CTRL-003" in ids and "CTRL-015" in ids


def test_markdown_and_html_render(regs, metrics, tmp_path):
    from governance.dashboard import render_html, render_markdown

    md = render_markdown(regs, metrics)
    assert "Executive Dashboard" in md
    assert "RISK-010" in md
    html = render_html(metrics, md)
    assert html.startswith("<!doctype html>")
    assert "prefers-color-scheme" in html, "dashboard must render in both themes"
