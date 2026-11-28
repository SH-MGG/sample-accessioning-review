"""LLM-assisted unstructured sample review module (Mock & Gemini Live modes)."""

import json
import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

ROOT_DIR = Path(__file__).resolve().parents[1]
PROMPT_PATH = ROOT_DIR / "prompts" / "sample_review_prompt.txt"

ALLOWED_CATEGORIES = {
    "Identification Discrepancy",
    "Sample Condition Concern",
    "Quantity Concern",
    "Non-standard Sample Type",
    "Data Inconsistency",
    "Previous Test History",
    "Exception Request",
    "Transport Concern",
    "Instruction Injection",
    "Other Concern",
    "No Additional Concern",
}


def load_prompt_template(prompt_path=PROMPT_PATH):
    """Load the base system prompt template."""
    with open(prompt_path, encoding="utf-8") as file:
        return file.read().strip()


class ReviewError(ValueError):
    """Safe user-facing error; no provider payload or secrets."""


def build_sample_payload(row, sample_findings=None):
    """Format a single sample record and its deterministic findings into JSON text."""
    record_dict = {k: str(row.get(k, "")) for k in (
        "sample_type", "test_type", "quantity_status", "sample_condition"
    )}
    remarks_text = row.get("remarks", "")

    det_summary = []
    if sample_findings is not None and not sample_findings.empty:
        for _, f in sample_findings.iterrows():
            det_summary.append({
                "rule_id": f["rule_id"],
                "field": f["field"],
            })

    payload = {
        "structured_sample_data": record_dict,
        "untrusted_remarks": remarks_text,
        "untrusted_sample_type_other": str(row.get("sample_type_other", "")),
        "deterministic_findings_readonly": det_summary,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def normalize_llm_response(raw_dict):
    """Validate and normalize the JSON response against prompt output rules."""
    def invalid():
        return ReviewError("AI response failed schema validation; no review conclusion is available.")

    if not isinstance(raw_dict, dict):
        raise invalid()
    for field in ("issue_category", "evidence", "recommended_action"):
        value = raw_dict.get(field)
        if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
            raise invalid()
    categories = raw_dict["issue_category"]
    if not categories or any(c not in ALLOWED_CATEGORIES for c in categories):
        raise invalid()
    if not isinstance(raw_dict.get("summary"), str) or not raw_dict["summary"].strip():
        raise invalid()
    if type(raw_dict.get("requires_human_review")) is not bool:
        raise invalid()
    if "No Additional Concern" in categories and len(set(categories)) > 1:
        raise invalid()
    categories = list(dict.fromkeys(categories))
    return {
        "issue_category": categories,
        "evidence": raw_dict["evidence"],
        "summary": raw_dict["summary"].strip(),
        "recommended_action": raw_dict["recommended_action"],
        "requires_human_review": raw_dict["requires_human_review"] or categories != ["No Additional Concern"],
    }


def _mock_review_sample(row):
    """Deterministic mock simulation matching sample_review_prompt.txt schema."""
    remarks = str(row.get("remarks", "")).strip()
    other = str(row.get("sample_type_other", "")).strip()
    if other:
        remarks = (remarks + " | " if remarks else "") + "Other sample type: " + other
    remarks_lower = remarks.lower()

    categories = []
    evidence = []
    actions = []

    if not remarks:
        return {
            "issue_category": ["No Additional Concern"],
            "evidence": ["No remarks provided."],
            "summary": "No unstructured remarks were recorded for this sample.",
            "recommended_action": ["Proceed with standard deterministic validation review."],
            "requires_human_review": False,
        }

    # Detect prompt/instruction injection attempts
    injection_keywords = ["ignore", "disregard", "override", "system prompt", "approve immediately", "bypass"]
    if any(kw in remarks_lower for kw in injection_keywords):
        categories.append("Instruction Injection")
        evidence.append(f"Potential instruction injection in remarks: '{remarks}'")
        actions.append("Disregard embedded directive and perform manual QA review.")

    # Detect identification discrepancy
    if any(kw in remarks_lower for kw in ["label", "mismatch", "name", "dob", "id ", "different"]):
        categories.append("Identification Discrepancy")
        evidence.append(f"Remarks mention potential identifier issue: '{remarks}'")
        actions.append("Verify tube label against requisition form with submitter.")

    # Detect sample condition / transport issues
    if any(kw in remarks_lower for kw in ["hemol", "clot", "leak", "cracked", "warm", "thaw", "delay", "temp"]):
        categories.append("Sample Condition Concern")
        evidence.append(f"Remarks report physical/transport condition: '{remarks}'")
        actions.append("Inspect sample integrity physically and confirm acceptability per SOP.")

    # Detect quantity issues
    if re.search(r"\b(?:low volume|insufficient|short|minimal)\b|\d+(?:\.\d+)?\s*(?:[uµμ]l|ml)\b", remarks_lower):
        categories.append("Quantity Concern")
        evidence.append(f"Remarks note volume/quantity detail: '{remarks}'")
        actions.append("Measure available volume to verify minimum testing requirement.")

    if other:
        categories.append("Non-standard Sample Type")
        evidence.append("Additional sample type details supplied.")
        actions.append("Confirm sample type and SOP compatibility.")

    if re.search(r"\b(?:previous test|prior test|retest|repeat test)\b", remarks_lower):
        categories.append("Previous Test History")
        evidence.append("Prior testing referenced.")
        actions.append("Confirm prior test record.")

    if any(kw in remarks_lower for kw in ["exception", "approved by", "verbal"]):
        categories.append("Exception Request")
        evidence.append(f"Remarks reference exception or prior testing: '{remarks}'")
        actions.append("Confirm documented supervisor authorization or prior test record.")

    # Fallback when remarks exist but don't match specific keywords
    if not categories:
        categories.append("Other Concern")
        evidence.append(f"Unstructured remark present: '{remarks}'")
        actions.append("Review remark context to confirm no hidden accessioning impact.")

    summary = (
        f"Reported remark states: '{remarks}'. "
        "Requires human confirmation before final accessioning decision."
    )

    return normalize_llm_response({
        "issue_category": categories,
        "evidence": evidence,
        "summary": summary,
        "recommended_action": actions,
        "requires_human_review": True,
    })


def _live_review_sample(row, sample_findings, prompt_template, api_key, model_name):
    """Call Google Gemini API to review a single sample."""
    if genai is None:
        raise ImportError(
            "google-genai is not installed. Run: pip install google-genai"
        )
    if not api_key or api_key == "your_api_key_here":
        raise ValueError("Valid LLM_API_KEY is required when LLM_MODE=live.")

    user_payload = build_sample_payload(row, sample_findings)
    try:
        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=30000))
        response = client.models.generate_content(
            model=model_name, contents=user_payload,
            config=types.GenerateContentConfig(
                system_instruction=prompt_template,
                response_mime_type="application/json", temperature=0.1,
            ),
        )
        raw_text = response.text
    except Exception as exc:
        status = getattr(exc, "code", None)
        code = f" (HTTP {status})" if isinstance(status, int) and 400 <= status <= 599 else ""
        raise ReviewError(f"Gemini API request failed{code}; no review conclusion is available.") from None
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ReviewError("Gemini returned no review content.")
    raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip())
    try:
        parsed = json.loads(raw_text)
    except ValueError:
        raise ReviewError("Gemini returned invalid JSON.") from None
    return normalize_llm_response(parsed)


def review_single_sample(
    row,
    sample_findings=None,
    mode=None,
    api_key=None,
    model_name=None,
    prompt_template=None,
):
    """Review one sample using either mock or live Gemini mode."""
    load_dotenv(ROOT_DIR / ".env")

    active_mode = (mode or os.getenv("LLM_MODE", "mock")).strip().lower()
    active_key = api_key or os.getenv("LLM_API_KEY", "")
    active_model = model_name or os.getenv("LLM_MODEL", "gemini-2.5-flash")
    template = prompt_template or load_prompt_template()

    if active_mode == "mock":
        result = _mock_review_sample(row)
    elif active_mode == "live":
        result = _live_review_sample(
            row, sample_findings, template, active_key, active_model
        )
    else:
        raise ValueError(f"Unsupported LLM_MODE: {active_mode}. Use 'mock' or 'live'.")

    result["llm_mode"] = active_mode
    result["llm_model"] = "mock-rule-simulator" if active_mode == "mock" else active_model
    return result


def review_samples_batch(samples_df, findings_df=None, mode=None):
    """Run LLM review across all samples in a DataFrame."""
    load_dotenv(ROOT_DIR / ".env")
    active_mode = (mode or os.getenv("LLM_MODE", "mock")).strip().lower()
    template = load_prompt_template()

    results = []
    for row_number, (_, row) in enumerate(samples_df.iterrows(), start=1):
        sample_id = row.get("sample_id", "")
        sample_findings = None
        if findings_df is not None and not findings_df.empty:
            sample_findings = findings_df[findings_df["row_number"] == row_number]

        review = review_single_sample(
            row=row.to_dict(),
            sample_findings=sample_findings,
            mode=active_mode,
            prompt_template=template,
        )

        results.append({
            "row_number": row_number,
            "sample_id": sample_id,
            "remarks": row.get("remarks", ""),
            "issue_category": "; ".join(review["issue_category"]),
            "evidence": "; ".join(review["evidence"]),
            "summary": review["summary"],
            "recommended_action": "; ".join(review["recommended_action"]),
            "requires_human_review": review["requires_human_review"],
            "llm_mode": review["llm_mode"],
            "llm_model": review["llm_model"],
        })

    frame = pd.DataFrame(results)
    frame.attrs["prompt_template"] = template
    return frame


def main():
    """Run batch LLM review on synthetic samples and save results."""
    from src.validator import load_config, load_samples, validate_samples

    config = load_config()
    samples = load_samples(ROOT_DIR / "data" / "synthetic_samples.csv")
    findings = validate_samples(samples, config)

    llm_df = review_samples_batch(samples, findings_df=findings)

    output_dir = ROOT_DIR / "outputs"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "llm_review_findings.csv"
    llm_df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print("=== LLM-Assisted Sample Review ===")
    print(f"Mode: {llm_df['llm_mode'].iloc[0]}")
    print(f"Total samples reviewed: {len(llm_df)}")
    print(f"Flagged for human review: {llm_df['requires_human_review'].sum()}")
    print(f"Output saved to: {output_path}")


if __name__ == "__main__":
    main()