"""Automated unit tests for Human-in-the-loop review manager."""

import pandas as pd
import pytest

from src.review_manager import (
    apply_human_decisions,
    build_review_context,
    get_review_context_id,
    csv_export_bytes,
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


def context_for(data, date="2026-11-28", mode="mock", prompt="PROMPT VERSION: 0.2.0"):
    return build_review_context(get_dataset_id(data), {"rule_version": "0.1.0", "sop": {"version": "0.1.0"}},
                                date, mode, "mock-rule-simulator" if mode == "mock" else "test-model", prompt)


def record(data, path, row=1, decision="Accept", notes="", context=None, integrated=None, reviewer="QA"):
    context = context or context_for(data)
    if integrated is None:
        integrated = build_integrated_review_table(data, None, None)
    return save_human_decision(row, data.iloc[row-1]["sample_id"], reviewer, decision, notes,
                               decisions_path=path, dataset_id=get_dataset_id(data),
                               context=context, integrated_df=integrated, samples_df=data)


def applied(data, history, context=None, integrated=None):
    if integrated is None:
        integrated = build_integrated_review_table(data, None, None)
    return apply_human_decisions(integrated, history, get_dataset_id(data), context or context_for(data))


def test_save_and_load_human_decision(tmp_path):
    data = pd.DataFrame([{"sample_id": "S-01"}, {"sample_id": "S-02"}])
    path = tmp_path / "audit.csv"
    record(data, path, row=2, decision="On Hold", notes="Contacted clinic for recollection.")
    loaded = load_decision_history(path)
    assert len(loaded) == 1
    assert loaded.loc[0, "decision_id"] == "DEC-0001"
    assert loaded.loc[0, "final_decision"] == "On Hold"
    assert loaded.loc[0, "reviewer_name"] == "QA"
    assert loaded.loc[0, "reference_date"] == "2026-11-28"
    assert loaded.loc[0, "timestamp"].endswith("+00:00")
    assert loaded.loc[0, "prompt_version"] == "0.2.0"
    assert len(loaded.loc[0, "review_context_id"]) == 64


def test_cross_dataset_decision_isolation(tmp_path):
    original = pd.DataFrame([{"sample_id": "S0001", "patient_id": "P0001"}])
    changed = original.assign(patient_id="P9999")
    path = tmp_path / "audit.csv"
    record(original, path)
    history = load_decision_history(path)
    for data, expected in [(original, "Accept"), (changed, "Pending Review")]:
        assert applied(data, history).loc[0, "human_decision"] == expected


def test_dataset_identity_column_order_and_row_order():
    data = pd.DataFrame([{"sample_id": "S1", "remarks": "a"}, {"sample_id": "S2", "remarks": "b"}])
    assert get_dataset_id(data) == get_dataset_id(data[["remarks", "sample_id"]])
    assert get_dataset_id(data) != get_dataset_id(data.iloc[::-1])
    assert get_dataset_id(data) != get_dataset_id(data.assign(remarks="changed"))


def test_duplicate_id_decisions_remain_independent(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}, {"sample_id": "S1"}])
    path = tmp_path / "audit.csv"
    record(data, path, row=1, decision="On Hold")
    record(data, path, row=2, decision="Reject")
    assert applied(data, load_decision_history(path))["human_decision"].tolist() == ["On Hold", "Reject"]


def test_legacy_history_preserved_but_not_applied(tmp_path):
    path = tmp_path / "audit.csv"
    pd.DataFrame([{"decision_id": "DEC-0001", "row_number": "1", "sample_id": "S1", "final_decision": "Accept", "extra": "retain"}]).to_csv(path, index=False)
    data = pd.DataFrame([{"sample_id": "S1"}])
    assert applied(data, load_decision_history(path)).loc[0, "human_decision"] == "Pending Review"
    record(data, path, decision="Reject")
    history = load_decision_history(path)
    assert len(history) == 2
    assert history.loc[0, "dataset_id"] == ""
    assert history.loc[0, "final_decision"] == "Accept"
    assert history.loc[0, "extra"] == "retain"
    assert history.loc[1, "decision_id"] == "DEC-0002"


def test_missing_dataset_id_rejected(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}])
    with pytest.raises(ValueError, match="dataset ID"):
        save_human_decision(1, "S1", "QA", "Accept", decisions_path=tmp_path / "audit.csv", dataset_id="", context=context_for(data), integrated_df=build_integrated_review_table(data,None,None), samples_df=data)


def test_legacy_hold_label_preserved(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}])
    path = tmp_path / "audit.csv"
    pd.DataFrame([{"dataset_id": get_dataset_id(data), "row_number": "1", "sample_id": "S1", "final_decision": "Hold / Query Submitter"}]).to_csv(path, index=False)
    history = load_decision_history(path)
    result = applied(data, history)
    assert result.loc[0, "human_decision"] == "Pending Review"
    assert bool(result.loc[0, "prior_decision_requires_review"])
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
    data = pd.DataFrame([{"sample_id": "S1"}])
    with pytest.raises(ValueError, match="Invalid decision"):
        record(data, tmp_path / "audit.csv", decision="Pending Review")


@pytest.mark.parametrize("change", ["date", "mode", "prompt", "findings", "summary"])
def test_context_change_requires_review(tmp_path, change):
    data = pd.DataFrame([{"sample_id": "S1"}])
    path = tmp_path / "audit.csv"
    record(data, path)
    context = context_for(data)
    integrated = build_integrated_review_table(data, None, None)
    if change == "date": context = context_for(data, date="2026-11-29")
    elif change == "mode": context = context_for(data, mode="live")
    elif change == "prompt": context = context_for(data, prompt="changed")
    elif change == "findings": integrated.loc[0, "det_rule_ids"] = "DQ-006"
    else: integrated.loc[0, "llm_summary"] = "changed evidence"
    result = applied(data, load_decision_history(path), context, integrated)
    assert result.loc[0, "human_decision"] == "Pending Review"
    assert bool(result.loc[0, "prior_decision_requires_review"])


def test_latest_context_only(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}]); path = tmp_path / "audit.csv"
    record(data,path)
    record(data,path,decision="Reject",context=context_for(data,date="2026-11-29"))
    assert applied(data,load_decision_history(path)).loc[0,"human_decision"] == "Pending Review"


def test_flagged_requires_rationale(tmp_path):
    data = pd.DataFrame([{"sample_id": "S1"}]); path = tmp_path / "audit.csv"
    det = pd.DataFrame([{"row_number":1,"rule_id":"SA-003","message":"Abnormal"}])
    integrated = build_integrated_review_table(data,det,None)
    for decision in ("Accept","Reject","On Hold"):
        with pytest.raises(ValueError,match="rationale"):
            record(data,path,decision=decision,integrated=integrated,notes=" ")
    assert not path.exists()
    record(data,path,decision="On Hold",integrated=integrated,notes="Check with supervisor")
    assert load_decision_history(path).loc[0,"deterministic_rule_ids"] == "SA-003"


def test_max_id_after_middle_row_removed(tmp_path):
    data = pd.DataFrame([{"sample_id":"S1"}]); path = tmp_path / "audit.csv"
    for _ in range(3): record(data,path)
    history = load_decision_history(path).drop(index=1)
    history.to_csv(path,index=False)
    record(data,path)
    assert load_decision_history(path)["decision_id"].tolist() == ["DEC-0001","DEC-0003","DEC-0004"]


@pytest.mark.parametrize("contents", ["", "row_number,sample_id,final_decision\n1,S1\n"])
def test_corrupt_audit_not_overwritten(tmp_path, contents):
    data = pd.DataFrame([{"sample_id":"S1"}]); path = tmp_path / "audit.csv"
    path.write_text(contents)
    with pytest.raises(ValueError): record(data,path)
    assert path.read_text() == contents


def test_atomic_write_failure_preserves_file(tmp_path, monkeypatch):
    data = pd.DataFrame([{"sample_id":"S1"}]); path = tmp_path / "audit.csv"
    record(data,path); before = path.read_bytes()
    def fail(*args): raise OSError("simulated replacement failure")
    monkeypatch.setattr("src.review_manager.os.replace",fail)
    with pytest.raises(OSError): record(data,path)
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_csv_export_neutralizes_without_mutation():
    data = pd.DataFrame({"remarks":["=1+1", " +1", "@x", "-1", "\tcmd", "normal"]})
    exported = csv_export_bytes(data).decode("utf-8-sig")
    assert "'=1+1" in exported and "' +1" in exported and "'@x" in exported
    assert data.loc[0,"remarks"] == "=1+1"


def test_reviewer_and_row_validation(tmp_path):
    data = pd.DataFrame([{"sample_id":"S1"}]); path = tmp_path / "audit.csv"
    with pytest.raises(ValueError,match="Reviewer name"):
        record(data,path,reviewer=" ")
    for row,sample in [(999,"S1"),(1,"wrong")]:
        with pytest.raises(ValueError,match="row|Sample ID"):
            save_human_decision(row,sample,"QA","Accept",decisions_path=path,dataset_id=get_dataset_id(data),context=context_for(data),integrated_df=build_integrated_review_table(data,None,None),samples_df=data)
    assert not path.exists()


def test_threaded_writes(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    data = pd.DataFrame([{"sample_id":"S1"}]); path = tmp_path / "audit.csv"
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: record(data,path),range(12)))
    history = load_decision_history(path)
    assert len(history) == history["decision_id"].nunique() == 12
