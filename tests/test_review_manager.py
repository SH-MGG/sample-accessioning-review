"""Automated unit tests for Human-in-the-loop review manager."""

import pandas as pd
import pytest

from src.review_manager import (
    build_integrated_review_table,
    load_decision_history,
    save_human_decision,
)


def test_build_integrated_review_table():
    samples = pd.DataFrame([
        {"row_number": "1", "sample_id": "S-01", "sample_type": "Blood", "test_type": "PCR", "remarks": ""},
        {"row_number": "2", "sample_id": "S-02", "sample_type": "Serum", "test_type": "NGS", "remarks": "Hemolyzed"},
    ])
    det = pd.DataFrame([
        {"row_number": 2, "rule_id": "SA-003", "message": "Abnormal sample condition reported."}
    ])
    llm = pd.DataFrame([
        {"row_number": 1, "issue_category": "No Additional Concern", "summary": "OK", "recommended_action": "None", "requires_human_review": False, "llm_mode": "mock"},
        {"row_number": 2, "issue_category": "Sample Condition Concern", "summary": "Hemolyzed", "recommended_action": "Inspect", "requires_human_review": True, "llm_mode": "mock"},
    ])

    merged = build_integrated_review_table(samples, det, llm)
    assert len(merged) == 2
    assert bool(merged.loc[0, "needs_attention"]) is False
    assert bool(merged.loc[1, "needs_attention"]) is True
    assert merged.loc[1, "det_rule_ids"] == "SA-003"


def test_save_and_load_human_decision(tmp_path):
    audit_file = tmp_path / "decisions.csv"

    save_human_decision(
        row_number=2,
        sample_id="S-02",
        reviewer_name="QA_Tester",
        final_decision="Hold / Query Submitter",
        reviewer_notes="Contacted clinic for recollection.",
        deterministic_rule_ids="SA-003",
        llm_issue_categories="Sample Condition Concern",
        llm_mode="mock",
        decisions_path=audit_file,
    )

    loaded = load_decision_history(audit_file)
    assert len(loaded) == 1
    assert loaded.loc[0, "decision_id"] == "DEC-0001"
    assert loaded.loc[0, "final_decision"] == "Hold / Query Submitter"
    assert loaded.loc[0, "reviewer_name"] == "QA_Tester"