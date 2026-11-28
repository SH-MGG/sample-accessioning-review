"""Human-in-the-loop review aggregation and audit trail persistence."""

import hashlib
import json
import csv
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
DECISIONS_PATH = ROOT_DIR / "outputs" / "review_decisions.csv"
_AUDIT_LOCK = threading.RLock()
CONTEXT_FIELDS = ("reference_date", "rule_version", "sop_version", "llm_model", "prompt_version", "prompt_sha256", "config_sha256")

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
    "review_context_id",
    *CONTEXT_FIELDS,
    "det_messages",
    "llm_summary",
    "llm_evidence",
    "llm_recommended_action",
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


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def build_review_context(dataset_id, config, reference_date, llm_mode, llm_model, prompt):
    """Capture the actual run settings; fingerprints include config and prompt content."""
    match = re.search(r"^PROMPT VERSION:\s*(\S+)", prompt, re.MULTILINE)
    context = dict(reference_date=str(reference_date), rule_version=str(config["rule_version"]),
                   sop_version=str(config["sop"]["version"]), llm_model=str(llm_model),
                   prompt_version=match.group(1) if match else "unversioned",
                   prompt_sha256=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                   config_sha256=_hash(config), llm_mode=llm_mode, dataset_id=dataset_id)
    return context


def get_review_context_id(context, row):
    """Per-row fingerprint of the run settings and actual decision evidence."""
    fields = ("row_number", "sample_id", "det_finding_count", "det_rule_ids", "det_messages",
              "llm_issue_category", "llm_summary", "llm_evidence", "llm_recommended_action",
              "llm_requires_review", "needs_attention")
    return _hash(["review-v1", context, {k: str(row.get(k, "")) for k in fields}])


def apply_human_decisions(integrated_df, decisions_df, dataset_id, context):
    """Only the latest decision for a row may apply, and only to matching review evidence."""
    if not dataset_id or context.get("dataset_id") != dataset_id:
        raise ValueError("Dataset ID is required and must match review context.")
    latest = {}
    if not decisions_df.empty and "dataset_id" in decisions_df.columns:
        matching = decisions_df[decisions_df["dataset_id"] == dataset_id]
        for _, record in matching.iterrows():
            latest[(str(record["row_number"]), str(record["sample_id"]))] = record
    result = integrated_df.copy()
    result["dataset_id"] = dataset_id
    ids, states, stale = [], [], []
    for _, row in result.iterrows():
        fingerprint = get_review_context_id(context, row)
        record = latest.get((str(row["row_number"]), str(row["sample_id"])))
        matches = record is not None and record.get("review_context_id", "") == fingerprint
        decision = record["final_decision"] if matches else "Pending Review"
        decision = "On Hold" if decision == "Hold / Query Submitter" else decision
        ids.append(fingerprint)
        states.append(decision if decision in DECISION_OPTIONS else "Pending Review")
        stale.append(record is not None and not matches)
    result["review_context_id"] = ids
    result["human_decision"] = states
    result["prior_decision_requires_review"] = stale
    return result


def csv_export_bytes(frame):
    """Neutralize spreadsheet formulas in exported copies, not stored source data."""
    def safe(value):
        if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
            return "'" + value
        return value
    exported = frame.copy()
    for column in exported.columns:
        exported[column] = exported[column].map(safe)
    exported.columns = [safe(column) for column in exported.columns]
    return exported.to_csv(index=False).encode("utf-8-sig")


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
        llm_evidence = ""
        llm_flag = False
        llm_mode = "N/A"

        if llm_findings_df is not None and not llm_findings_df.empty:
            row_llm = llm_findings_df[llm_findings_df["row_number"] == row_number]
            if not row_llm.empty:
                first_llm = row_llm.iloc[0]
                llm_cat = str(first_llm.get("issue_category", "No Additional Concern"))
                llm_summary = str(first_llm.get("summary", ""))
                llm_action = str(first_llm.get("recommended_action", ""))
                llm_evidence = str(first_llm.get("evidence", ""))
                llm_flag = str(first_llm.get("requires_human_review", "False")).lower() == "true"
                llm_mode = str(first_llm.get("llm_mode", "mock"))

        # No eligible free text is not equivalent to a successful LLM review.
        has_review_input = bool(str(row.get("remarks", "")).strip() or
                                str(row.get("sample_type_other", "")).strip())
        if not has_review_input and llm_cat == "No Additional Concern" and not llm_flag:
            llm_cat = "Not Applicable"
            llm_summary = "No remarks or additional sample details to review."
        needs_attention = (det_count > 0) or llm_flag or (llm_cat == "Not Run" and has_review_input)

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
            "llm_evidence": llm_evidence,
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

    # Reject malformed files rather than silently dropping data on the next write.
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle, strict=True))
    if not rows or len(set(rows[0])) != len(rows[0]) or not {"row_number", "sample_id", "final_decision"}.issubset(rows[0]):
        raise ValueError("Audit history is missing required columns or is empty.")
    if any(len(row) != len(rows[0]) for row in rows[1:]):
        raise ValueError("Audit history contains malformed records.")
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    for col in DECISION_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    extras = [col for col in df.columns if col not in DECISION_COLUMNS]
    return df[DECISION_COLUMNS + extras]


def save_human_decision(row_number, sample_id, reviewer_name, final_decision,
                        reviewer_notes="", decisions_path=DECISIONS_PATH, *,
                        dataset_id, context, integrated_df, samples_df):
    """Validate the selected row and atomically persist a decision (single-process lock)."""
    if not isinstance(dataset_id, str) or dataset_id != get_dataset_id(samples_df) or context.get("dataset_id") != dataset_id:
        raise ValueError("A valid dataset ID is required for audit trail.")
    if final_decision not in DECISION_OPTIONS[1:]:
        raise ValueError(f"Invalid decision: {final_decision}")
    if not str(reviewer_name).strip():
        raise ValueError("Reviewer name is required for audit trail.")
    if isinstance(row_number, bool) or not isinstance(row_number, int) or not 1 <= row_number <= len(samples_df):
        raise ValueError("Invalid sample row.")
    if str(samples_df.iloc[row_number - 1].get("sample_id", "")) != str(sample_id):
        raise ValueError("Sample ID does not match dataset row.")
    matches = integrated_df[integrated_df["row_number"] == row_number]
    if len(matches) != 1 or str(matches.iloc[0]["sample_id"]) != str(sample_id):
        raise ValueError("Invalid review row.")
    row = matches.iloc[0]
    if row["needs_attention"] and not str(reviewer_notes).strip():
        raise ValueError("Reviewer rationale is required for flagged samples.")
    if any(not str(context.get(k, "")).strip() for k in (*CONTEXT_FIELDS, "llm_mode")):
        raise ValueError("Incomplete review context.")
    path = Path(decisions_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _AUDIT_LOCK:
        history_df = load_decision_history(path)
        numbers = [int(m.group(1)) for v in history_df["decision_id"] if (m := re.fullmatch(r"DEC-(\d+)", v))]
        next_id = f"DEC-{max(numbers, default=0) + 1:04d}"
        new_record = pd.DataFrame([dict(
            decision_id=next_id, dataset_id=dataset_id,
            timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            row_number=str(row_number), sample_id=str(sample_id),
            reviewer_name=str(reviewer_name).strip(), final_decision=final_decision,
            reviewer_notes=str(reviewer_notes).strip(), deterministic_rule_ids=row["det_rule_ids"],
            llm_issue_categories=row["llm_issue_category"], llm_mode=context["llm_mode"],
            review_context_id=get_review_context_id(context, row),
            **{k: context[k] for k in CONTEXT_FIELDS},
            **{k: row.get(k, "") for k in ("det_messages", "llm_summary", "llm_evidence", "llm_recommended_action")},
        )])
        updated_df = pd.concat([history_df, new_record], ignore_index=True).fillna("")
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=path.parent, delete=False) as handle:
                tmp = Path(handle.name)
                updated_df.to_csv(handle, index=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, path)
        finally:
            if tmp is not None and tmp.exists():
                tmp.unlink()
        return updated_df
