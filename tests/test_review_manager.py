"""Automated unit tests for Human-in-the-loop review manager."""

import pandas as pd
import pytest

from src.review_manager import (
    apply_human_decisions,
    get_dataset_id,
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
        final_decision="On Hold",
        reviewer_notes="Contacted clinic for recollection.",
        deterministic_rule_ids="SA-003",
        llm_issue_categories="Sample Condition Concern",
        llm_mode="mock",
        decisions_path=audit_file,
        dataset_id=get_dataset_id(pd.DataFrame([{"sample_id": "S-02"}])),
    )

    loaded = load_decision_history(audit_file)
    assert len(loaded) == 1
    assert loaded.loc[0, "decision_id"] == "DEC-0001"
    assert loaded.loc[0, "final_decision"] == "On Hold"
    assert loaded.loc[0, "reviewer_name"] == "QA_Tester"

def test_cross_dataset_decision_isolation(tmp_path):
    original = pd.DataFrame([{"sample_id": "S0001", "patient_id": "P0001"}])
    changed = original.assign(patient_id="P9999")
    path = tmp_path / "audit.csv"
    save_human_decision(1, "S0001", "QA", "Accept", decisions_path=path,
                        dataset_id=get_dataset_id(original))
    history = load_decision_history(path)
    for data, expected in [(original, "Accept"), (changed, "Pending Review")]:
        integrated = build_integrated_review_table(data, None, None)
        result = apply_human_decisions(integrated, history, get_dataset_id(data))
        assert result.loc[0, "human_decision"] == expected


def test_dataset_identity_column_order_and_row_order():
    data = pd.DataFrame([{"sample_id": "S1", "remarks": "a"},
                         {"sample_id": "S2", "remarks": "b"}])
    assert get_dataset_id(data) == get_dataset_id(data[["remarks", "sample_id"]])
    assert get_dataset_id(data) != get_dataset_id(data.iloc[::-1])
    assert get_dataset_id(data) != get_dataset_id(data.assign(remarks="changed"))


def test_duplicate_id_decisions_remain_independent(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}, {"sample_id": "S1"}])
    path = tmp_path / "audit.csv"
    dataset_id = get_dataset_id(data)
    for row, decision in [(1, "On Hold"), (2, "Reject")]:
        save_human_decision(row, "S1", "QA", decision, decisions_path=path,
                            dataset_id=dataset_id)
    result = apply_human_decisions(build_integrated_review_table(data, None, None),
                                   load_decision_history(path), dataset_id)
    assert result["human_decision"].tolist() == ["On Hold", "Reject"]


def test_legacy_history_preserved_but_not_applied(tmp_path):
    path = tmp_path / "audit.csv"
    pd.DataFrame([{"decision_id": "DEC-0001", "row_number": "1", "sample_id": "S1",
                   "final_decision": "Accept"}]).to_csv(path, index=False)
    data = pd.DataFrame([{"sample_id": "S1"}])
    dataset_id = get_dataset_id(data)
    history = load_decision_history(path)
    result = apply_human_decisions(build_integrated_review_table(data, None, None), history, dataset_id)
    assert result.loc[0, "human_decision"] == "Pending Review"
    save_human_decision(1, "S1", "QA", "Reject", decisions_path=path, dataset_id=dataset_id)
    history = load_decision_history(path)
    assert len(history) == 2
    assert history.loc[0, "dataset_id"] == ""
    assert history.loc[0, "final_decision"] == "Accept"
    assert history.loc[1, "decision_id"] == "DEC-0002"


def test_missing_dataset_id_rejected(tmp_path):
    with pytest.raises(ValueError, match="dataset ID"):
        save_human_decision(1, "S1", "QA", "Accept", decisions_path=tmp_path / "audit.csv", dataset_id="")


def test_legacy_hold_label_preserved(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}])
    dataset_id = get_dataset_id(data)
    path = tmp_path / "audit.csv"
    pd.DataFrame([{"dataset_id": dataset_id, "row_number": "1", "sample_id": "S1",
                   "final_decision": "Hold / Query Submitter"}]).to_csv(path, index=False)
    history = load_decision_history(path)
    result = apply_human_decisions(build_integrated_review_table(data, None, None), history, dataset_id)
    assert result.loc[0, "human_decision"] == "On Hold"
    assert load_decision_history(path).loc[0, "final_decision"] == "Hold / Query Submitter"


def test_no_review_input_is_not_applicable():
    samples = pd.DataFrame([{"sample_id": "S1", "remarks": "", "sample_type_other": ""},
                            {"sample_id": "S2", "remarks": "Checked", "sample_type_other": ""},
                            {"sample_id": "S3", "remarks": "", "sample_type_other": "Urine"}])
    llm = pd.DataFrame([{"row_number": i, "issue_category": "No Additional Concern",
                         "requires_human_review": False} for i in range(1, 4)])
    result = build_integrated_review_table(samples, None, llm)
    assert result["llm_issue_category"].tolist() == ["Not Applicable", "No Additional Concern", "No Additional Concern"]


def test_pending_cannot_be_saved(tmp_path):
    with pytest.raises(ValueError, match="Invalid decision"):
        save_human_decision(1, "S1", "QA", "Pending Review", decisions_path=tmp_path / "audit.csv", dataset_id="a" * 64)
