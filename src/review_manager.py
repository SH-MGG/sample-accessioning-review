"""Human-in-the-loop review aggregation and audit trail persistence."""

import hashlib
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
DECISIONS_PATH = ROOT_DIR / "outputs" / "review_decisions.csv"

DECISION_OPTIONS = [
    "Pending Review",
    "Accept",
    "Reject",
    "On Hold",
]

DECISION_COLUMNS = [
    "decision_id",
    "dataset_id",
    "timestamp",
    "row_number",
    "sample_id",
    "reviewer_name",
    "final_decision",
    "reviewer_notes",
    "deterministic_rule_ids",
    "llm_issue_categories",
    "llm_mode",
]


def get_dataset_id(samples_df):
    """Hash exact parsed field values and row order, independent of column order."""
    columns = sorted(samples_df.columns.tolist())
    if len(columns) != len(set(columns)):
        raise ValueError("Duplicate column names are not supported.")
    values = samples_df[columns].fillna("").astype(str).values.tolist()
    payload = json.dumps(["dataset-v1", columns, values], ensure_ascii=False,
                         separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def apply_human_decisions(integrated_df, decisions_df, dataset_id):
    """Attach only decisions belonging to the exact dataset; retain legacy logs separately."""
    if not dataset_id:
        raise ValueError("Dataset ID is required.")
    latest = {}
    if not decisions_df.empty and "dataset_id" in decisions_df.columns:
        matching = decisions_df[decisions_df["dataset_id"] == dataset_id]
        for _, record in matching.iterrows():
            latest[(str(record["row_number"]), str(record["sample_id"]))] = (
                "On Hold" if record["final_decision"] == "Hold / Query Submitter"
                else record["final_decision"]
            )
    result = integrated_df.copy()
    result["dataset_id"] = dataset_id
    result["human_decision"] = [
        latest.get((str(row), str(sample)), "Pending Review")
        for row, sample in zip(result["row_number"], result["sample_id"])
    ]
    return result


def build_integrated_review_table(samples_df, det_findings_df, llm_findings_df):
    """Merge sample records with deterministic and LLM findings per sample."""
    integrated_rows = []

    for row_number, (_, row) in enumerate(samples_df.iterrows(), start=1):
        sample_id = row.get("sample_id", "")

        # Deterministic findings for this row
        if det_findings_df is not None and not det_findings_df.empty:
            row_det = det_findings_df[det_findings_df["row_number"] == row_number]
        else:
            row_det = pd.DataFrame()

        det_count = len(row_det)
        det_rules = ", ".join(row_det["rule_id"].tolist()) if det_count > 0 else "None"
        det_messages = (
            " | ".join(
                f"[{r['rule_id']}] {r['message']}" for _, r in row_det.iterrows()
            )
            if det_count > 0
            else "No deterministic issues"
        )

        # LLM findings for this row
        llm_cat = "Not Run"
        llm_summary = ""
        llm_action = ""
        llm_flag = False
        llm_mode = "N/A"

        if llm_findings_df is not None and not llm_findings_df.empty:
            row_llm = llm_findings_df[llm_findings_df["row_number"] == row_number]
            if not row_llm.empty:
                first_llm = row_llm.iloc[0]
                llm_cat = str(first_llm.get("issue_category", "No Additional Concern"))
                llm_summary = str(first_llm.get("summary", ""))
                llm_action = str(first_llm.get("recommended_action", ""))
                llm_flag = str(first_llm.get("requires_human_review", "False")).lower() == "true"
                llm_mode = str(first_llm.get("llm_mode", "mock"))

        # No eligible free text is not equivalent to a successful LLM review.
        has_review_input = bool(str(row.get("remarks", "")).strip() or
                                str(row.get("sample_type_other", "")).strip())
        if not has_review_input and llm_cat == "No Additional Concern" and not llm_flag:
            llm_cat = "Not Applicable"
            llm_summary = "No remarks or additional sample details to review."
        needs_attention = (det_count > 0) or llm_flag or llm_cat == "Not Run" and has_review_input

        integrated_rows.append({
            "row_number": row_number,
            "sample_id": sample_id,
            "sample_type": row.get("sample_type", ""),
            "test_type": row.get("test_type", ""),
            "quantity_status": row.get("quantity_status", ""),
            "sample_condition": row.get("sample_condition", ""),
            "remarks": row.get("remarks", ""),
            "det_finding_count": det_count,
            "det_rule_ids": det_rules,
            "det_messages": det_messages,
            "llm_issue_category": llm_cat,
            "llm_summary": llm_summary,
            "llm_recommended_action": llm_action,
            "llm_requires_review": llm_flag,
            "llm_mode": llm_mode,
            "needs_attention": needs_attention,
        })

    return pd.DataFrame(integrated_rows)


def load_decision_history(decisions_path=DECISIONS_PATH):
    """Load existing human review decisions if available."""
    path = Path(decisions_path)
    if not path.exists():
        return pd.DataFrame(columns=DECISION_COLUMNS)

    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    for col in DECISION_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[DECISION_COLUMNS]


def save_human_decision(
    row_number,
    sample_id,
    reviewer_name,
    final_decision,
    reviewer_notes="",
    deterministic_rule_ids="None",
    llm_issue_categories="No Additional Concern",
    llm_mode="mock",
    decisions_path=DECISIONS_PATH,
    *,
    dataset_id,
):
    """Append a new human review decision record to the audit trail CSV."""
    if not isinstance(dataset_id, str) or len(dataset_id) != 64 or any(c not in "0123456789abcdef" for c in dataset_id):
        raise ValueError("A valid dataset ID is required for audit trail.")

    if final_decision not in DECISION_OPTIONS[1:]:
        raise ValueError(f"Invalid decision: {final_decision}")

    if not str(reviewer_name).strip():
        raise ValueError("Reviewer name is required for audit trail.")

    path = Path(decisions_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    history_df = load_decision_history(path)
    next_id = f"DEC-{len(history_df) + 1:04d}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    new_record = pd.DataFrame([{
        "decision_id": next_id,
        "dataset_id": dataset_id,
        "timestamp": timestamp,
        "row_number": str(row_number),
        "sample_id": str(sample_id),
        "reviewer_name": str(reviewer_name).strip(),
        "final_decision": final_decision,
        "reviewer_notes": str(reviewer_notes).strip(),
        "deterministic_rule_ids": str(deterministic_rule_ids),
        "llm_issue_categories": str(llm_issue_categories),
        "llm_mode": str(llm_mode),
    }])

    updated_df = pd.concat([history_df, new_record], ignore_index=True)
    updated_df.to_csv(path, index=False, encoding="utf-8-sig")
    return updated_df