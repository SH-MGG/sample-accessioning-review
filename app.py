"""Streamlit MVP UI for AI-Assisted Sample Accessioning Review System."""

import difflib
import os
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from src.llm_reviewer import review_samples_batch
from src.review_manager import (
    DECISION_OPTIONS,
    apply_human_decisions,
    build_review_context,
    csv_export_bytes,
    get_dataset_id,
    build_integrated_review_table,
    load_decision_history,
    save_human_decision,
)
from src.validator import load_config, load_samples, validate_samples

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = ROOT_DIR / "data" / "synthetic_samples.csv"

st.set_page_config(
    page_title="AI Sample Accessioning Review",
    page_icon="🧪",
    layout="wide",
)

load_dotenv(ROOT_DIR / ".env")

# --- Calm Medical Blue Custom CSS ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #F4F8FB;
        color: #0F172A;
    }
    section[data-testid="stSidebar"] {
        background-color: #E6EFF8;
        border-right: 1px solid #CBD5E1;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #D0E1F9;
        border-left: 5px solid #1D4ED8;
        padding: 14px 18px;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    button[kind="primary"] {
        background-color: #1D4ED8 !important;
        border-color: #1D4ED8 !important;
        color: #FFFFFF !important;
    }
    button[kind="primary"]:hover {
        background-color: #1E40AF !important;
        border-color: #1E40AF !important;
    }
    h1, h2, h3 {
        color: #1E3A8A !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def generate_template_csv(config):
    """Create a blank CSV template with exact required & optional headers."""
    columns = config["required_fields"] + config["optional_fields"]
    template_df = pd.DataFrame(columns=columns)
    return template_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def get_known_customer_ids():
    """Collect known customer_ids from default dataset and current session samples."""
    ids = set()
    if DEFAULT_DATA_PATH.exists():
        base_df = load_samples(DEFAULT_DATA_PATH)
        if "customer_id" in base_df.columns:
            ids.update(v.strip() for v in base_df["customer_id"] if v and v.strip())
    if st.session_state.get("samples_df") is not None and "customer_id" in st.session_state.samples_df.columns:
        ids.update(
            v.strip() for v in st.session_state.samples_df["customer_id"] if v and v.strip()
        )
    return sorted(ids)


def suggest_similar_customer_ids(query_text, known_ids, n=4):
    """Return similar existing customer IDs based on prefix/substring and fuzzy match."""
    q = (query_text or "").strip()
    if not q or not known_ids:
        return []

    q_upper = q.upper()
    prefix_or_sub = [cid for cid in known_ids if q_upper in cid.upper()]
    fuzzy = difflib.get_close_matches(q_upper, [c.upper() for c in known_ids], n=n, cutoff=0.3)

    candidates = []
    for item in prefix_or_sub + fuzzy:
        for cid in known_ids:
            if cid.upper() == item.upper() and cid not in candidates:
                candidates.append(cid)
    return candidates[:n]


def highlight_flagged_rows(row):
    """Highlight rows with validation findings or AI flags in soft red."""
    if row.get("det_finding_count", 0) > 0 or row.get("llm_issue_category", "No Additional Concern") not in (
        "No Additional Concern",
        "Not Run",
        "Not Applicable",
    ):
        return ["background-color: #FEE2E2; color: #991B1B; font-weight: 500;"] * len(row)
    return ["background-color: #FFFFFF; color: #0F172A;"] * len(row)


def init_session_state():
    if "samples_df" not in st.session_state:
        st.session_state.samples_df = load_samples(DEFAULT_DATA_PATH)
    if "completed_run" not in st.session_state:
        st.session_state.completed_run = None
    if "initial_run" not in st.session_state:
        st.session_state.initial_run = True
    if "det_findings_df" not in st.session_state:
        st.session_state.det_findings_df = None
    if "llm_findings_df" not in st.session_state:
        st.session_state.llm_findings_df = None
    if "last_run_mode" not in st.session_state:
        st.session_state.last_run_mode = os.getenv("LLM_MODE", "mock").lower()
    if "data_mode" not in st.session_state:
        st.session_state.data_mode = "Default Synthetic Dataset (25 samples)"
    if "manual_customer_id" not in st.session_state:
        st.session_state.manual_customer_id = "C001"


def clear_results():
    st.session_state.det_findings_df = None
    st.session_state.llm_findings_df = None
    st.session_state.completed_run = None
    st.session_state.review_context = None


def set_samples(samples_df):
    old = st.session_state.samples_df
    if samples_df is None or old is None or get_dataset_id(old) != get_dataset_id(samples_df):
        clear_results()
    st.session_state.samples_df = samples_df


def run_full_pipeline(samples_df, ref_date, llm_mode):
    clear_results()
    if samples_df is None or samples_df.empty:
        raise ValueError("Provide at least one sample before running review.")
    dataset_id = get_dataset_id(samples_df)
    config = load_config()
    det_df = validate_samples(samples_df, config, reference_date=ref_date)
    llm_df = review_samples_batch(samples_df, findings_df=det_df, mode=llm_mode)

    output_dir = ROOT_DIR / "outputs"
    output_dir.mkdir(exist_ok=True)
    det_df.to_csv(output_dir / "validation_findings.csv", index=False, encoding="utf-8-sig")
    llm_df.to_csv(output_dir / "llm_review_findings.csv", index=False, encoding="utf-8-sig")

    st.session_state.det_findings_df = det_df
    st.session_state.llm_findings_df = llm_df
    st.session_state.last_run_mode = llm_mode
    st.session_state.review_context = build_review_context(
        dataset_id, config, ref_date.isoformat(), llm_mode,
        llm_df["llm_model"].iloc[0], llm_df.attrs["prompt_template"])
    st.session_state.completed_run = (dataset_id, ref_date.isoformat(), llm_mode)


init_session_state()
config = load_config()

# --- Sidebar Controls ---
with st.sidebar:
    st.header("⚙️ Review Settings")

    data_source = st.radio(
        "Data Input Mode",
        [
            "Default Synthetic Dataset (25 samples)",
            "Upload Custom CSV",
            "Manual Single Sample Entry",
        ],
    )

    if st.session_state.data_mode != data_source:
        set_samples(None)
        st.session_state.data_mode = data_source
        st.session_state.initial_run = False

    if data_source == "Default Synthetic Dataset (25 samples)":
        if st.session_state.samples_df is None:
            set_samples(load_samples(DEFAULT_DATA_PATH))

    elif data_source == "Upload Custom CSV":
        st.session_state.data_mode = data_source
        st.download_button(
            "📥 Download CSV Template",
            data=generate_template_csv(config),
            file_name="sample_accessioning_template.csv",
            mime="text/csv",
            use_container_width=True,
            help="Download an empty CSV with exact required/optional column headers.",
        )
        uploaded_file = st.file_uploader("Upload filled accessioning CSV", type=["csv"])
        if uploaded_file is not None:
            try:
                set_samples(pd.read_csv(
                    uploaded_file, dtype=str, keep_default_na=False, encoding="utf-8-sig"
                ))
            except Exception as exc:
                set_samples(None)
                st.error(f"CSV loading failed: {exc}")
        else:
            set_samples(None)

    elif data_source == "Manual Single Sample Entry":
        st.session_state.data_mode = data_source
        st.info("Fill in the single sample form on the main screen and click Validate.")

    ref_date = st.date_input(
        "Validation Reference Date",
        value=date.today(),
    )

    mode_display = st.selectbox(
        "LLM Review Mode",
        options=["mock (Local Simulation)", "live (Google Gemini API)"],
        index=0 if os.getenv("LLM_MODE", "mock").lower() == "mock" else 1,
        help="'mock' runs zero-cost local keyword simulation; 'live' calls Google Gemini API using .env key.",
    )
    selected_mode = "mock" if mode_display.startswith("mock") else "live"

    reviewer_name = st.text_input("Reviewer Name", value="", placeholder="Enter reviewer name")

    if st.session_state.completed_run is not None:
        current_settings = (ref_date.isoformat(), selected_mode)
        if st.session_state.completed_run[1:] != current_settings:
            clear_results()

    if data_source != "Manual Single Sample Entry":
        if st.button("🚀 Run Validation & AI Review", type="primary", use_container_width=True, disabled=st.session_state.samples_df is None):
            try:
                with st.spinner(f"Running deterministic rules & LLM ({selected_mode} mode)..."):
                    run_full_pipeline(st.session_state.samples_df, ref_date, selected_mode)
                st.success("Analysis completed!")
            except Exception as exc:
                st.error(f"Execution failed: {exc}")

    st.divider()
    st.caption(
        "⚠️ **Governance Notice**: AI findings are advisory only. "
        "Final accessioning decisions require human authorization."
    )

# --- Main Header ---
st.title("🧪 AI-Assisted Sample Accessioning Review System")
st.markdown(
    "Hybrid quality review combining **deterministic SOP rules** with "
    "**LLM unstructured remark analysis** and **Human-in-the-loop governance**."
)

# --- Optional Single Sample Manual Entry Form ---
if data_source == "Manual Single Sample Entry":
    allowed = config.get("allowed_values", {})
    sex_opts = allowed.get("sex", ["M", "F", "Unknown"]) + [""]
    sample_type_opts = allowed.get("sample_type", []) + [""]
    test_type_opts = allowed.get("test_type", []) + [""]
    qty_opts = allowed.get("quantity_status", ["Sufficient", "Insufficient"]) + [""]
    cond_opts = allowed.get("sample_condition", ["Normal", "Abnormal"]) + [""]

    known_customer_ids = get_known_customer_ids()

    with st.expander("📝 Single Sample Accessioning Input Form", expanded=True):
        st.caption("ID Format Guide — Customer ID: `C001` (C + 3 digits) | Sample ID: `S0001` (S + 4 digits) | Patient ID: `P0001` (P + 4 digits)")

        # Customer ID input outside form so similar candidates update immediately
        in_customer_id = st.text_input(
            "Customer ID (C + 3 digits, e.g., C001)",
            key="manual_customer_id",
        )
        similar_ids = suggest_similar_customer_ids(in_customer_id, known_customer_ids)
        if similar_ids:
            st.caption("💡 Similar existing Customer IDs (click to apply):")
            cand_cols = st.columns(len(similar_ids))
            for idx, cand in enumerate(similar_ids):
                cand_cols[idx].button(cand, key=f"cand_{cand}",
                    on_click=lambda value=cand: st.session_state.update(manual_customer_id=value))

        # Outside the form so conditional fields react immediately.
        in_sample_type = st.selectbox("Sample Type *", options=sample_type_opts,
                                      key="manual_sample_type")
        if in_sample_type != "Others":
            st.session_state.pop("manual_other_type", None)
        in_sample_type_other = st.text_input(
            "Sample Type Other (if 'Others')", key="manual_other_type",
            placeholder="e.g., Saliva, CSF", disabled=in_sample_type != "Others")
        if in_sample_type != "Others":
            in_sample_type_other = ""

        with st.form("single_sample_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                in_sample_id = st.text_input("Sample ID * (e.g., S0001)", value="S0006")
                in_patient_id = st.text_input("Patient ID * (e.g., P0001)", value="P0006")
                in_sex = st.selectbox("Sex *", options=sex_opts)
                in_dob = st.text_input("Date of Birth (YYYY-MM-DD) *", value="1988-05-14")
                in_received_by = st.text_input("Received By (e.g., OP01)", value="OP01")
            with c2:
                in_test_type = st.selectbox("Test Type *", options=test_type_opts)
                in_col_date = st.text_input("Collection Date (YYYY-MM-DD) *", value="2026-11-26")
                in_rec_date = st.text_input("Received Date (YYYY-MM-DD) *", value="2026-11-28")
            with c3:
                in_qty_status = st.selectbox("Quantity Status *", options=qty_opts)
                in_condition = st.selectbox("Sample Condition *", options=cond_opts)
                in_remarks = st.text_area(
                    "Unstructured Remarks (Optional)",
                    value="",
                    placeholder="e.g., Tube slightly hemolyzed during transport; supervisor verbal approval.",
                    height=135,
                )

            submit_single = st.form_submit_button(
                "🔍 Validate & Review Single Sample", type="primary"
            )

            if submit_single:
                expected_cols = config["required_fields"] + config["optional_fields"]
                record_map = {
                    "customer_id": in_customer_id,
                    "sample_id": in_sample_id,
                    "patient_id": in_patient_id,
                    "date_of_birth": in_dob,
                    "sex": in_sex,
                    "sample_type": in_sample_type,
                    "sample_type_other": in_sample_type_other,
                    "test_type": in_test_type,
                    "collection_date": in_col_date,
                    "received_date": in_rec_date,
                    "received_by": in_received_by,
                    "quantity_status": in_qty_status,
                    "sample_condition": in_condition,
                    "remarks": in_remarks,
                }
                single_record = pd.DataFrame([
                    {col: record_map.get(col, "") for col in expected_cols}
                ])
                set_samples(single_record[expected_cols])
                try:
                    run_full_pipeline(st.session_state.samples_df, ref_date, selected_mode)
                    st.success(f"Sample '{in_sample_id}' validated and reviewed!")
                except Exception as exc:
                    st.error(f"Validation error: {exc}")

# Auto-run the default synthetic dataset only on first load.
if st.session_state.initial_run:
    st.session_state.initial_run = False
    if st.session_state.det_findings_df is None and data_source == "Default Synthetic Dataset (25 samples)":
        try:
            run_full_pipeline(st.session_state.samples_df, ref_date, selected_mode)
        except Exception as exc:
            st.error(f"Execution failed: {exc}")

if st.session_state.samples_df is None or st.session_state.completed_run is None:
    st.info("No current review results. Provide sample data and run validation before recording decisions.")
    st.stop()

current_dataset_id = get_dataset_id(st.session_state.samples_df)
if st.session_state.completed_run != (current_dataset_id, ref_date.isoformat(), selected_mode):
    clear_results()
    st.warning("Inputs have changed. Run validation again before recording decisions.")
    st.stop()

if data_source == "Manual Single Sample Entry":
    st.caption("Results below refer to the last submitted single-sample form.")

integrated_df = build_integrated_review_table(
    st.session_state.samples_df,
    st.session_state.det_findings_df,
    st.session_state.llm_findings_df,
)
context = st.session_state.get("review_context")
if not context:
    st.warning("Run validation again to establish review context.")
    st.stop()
audit_available = True
try:
    decisions_df = load_decision_history()
except Exception:
    audit_available = False
    decisions_df = pd.DataFrame()
    st.error("Audit history could not be read. Decision saving is disabled; preserve the original file for recovery.")
integrated_df = apply_human_decisions(integrated_df, decisions_df, current_dataset_id, context)


# --- Top KPI Metrics ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Samples", len(integrated_df))
col2.metric(
    "Deterministic Rule Findings",
    len(st.session_state.det_findings_df),
    delta=f"{(integrated_df['det_finding_count'] > 0).sum()} samples flagged",
    delta_color="inverse",
)
col3.metric(
    "Mock Review Flags" if st.session_state.last_run_mode == "mock" else "LLM Review Flags",
    int(integrated_df["llm_requires_review"].sum()),
    delta=f"Mode: {st.session_state.last_run_mode.upper()}",
)
completed_count = (integrated_df["human_decision"] != "Pending Review").sum()
col4.metric("Human Decisions Recorded", f"{completed_count} / {len(integrated_df)}" if audit_available else "Unavailable")

if st.session_state.last_run_mode == "mock":
    st.info("MOCK MODE — Local simulation only. No live LLM response or model performance is demonstrated.")
st.divider()

# --- Tabs ---
tab_review, tab_overview, tab_audit = st.tabs([
    "🔍 1. Sample Review & Decision (HITL)",
    "📊 2. Integrated Findings Table",
    "📜 3. Decision Audit Trail",
])

# === TAB 1: Individual Sample Review ===
with tab_review:
    filter_flagged = st.checkbox("Show only samples requiring attention", value=False)
    selectable_df = (
        integrated_df[integrated_df["needs_attention"]]
        if filter_flagged
        else integrated_df
    )

    if selectable_df.empty:
        st.info("No samples match the current filter.")
    else:
        # Stable row identity: labels may change after a decision is saved.
        rows = selectable_df.set_index("row_number")
        options = [int(n) for n in rows.index]
        selection_key = f"selected_row_{current_dataset_id}"
        if st.session_state.get(selection_key) not in options:
            st.session_state[selection_key] = options[0]

        def row_label(n):
            r = rows.loc[n]
            marker = " | Findings" if r["needs_attention"] else ""
            return f"Row {n} | {r['sample_id'] or '(Missing ID)'} [{r['human_decision']}]{marker}"

        row_num = st.selectbox("Select Sample to Review", options,
                               format_func=row_label, key=selection_key)
        idx = options.index(row_num)
        pending = [n for n in options if rows.loc[n, "human_decision"] == "Pending Review" and n != row_num]
        next_pending = next((n for n in pending if n > row_num), pending[0] if pending else None)
        notice = st.session_state.pop("decision_saved_notice", None)
        if notice:
            st.success(notice)
        target_row = rows.loc[row_num]
        # Preserve row_number for downstream access if needed.
        raw_sample = st.session_state.samples_df.iloc[row_num - 1]

        left_col, right_col = st.columns([1.1, 1.2])

        with left_col:
            st.subheader("📋 Structured Sample Data")
            sample_kv = pd.DataFrame({
                "Field": raw_sample.index,
                "Value": raw_sample.values,
            })
            st.dataframe(sample_kv, hide_index=True, use_container_width=True, height=430)

        with right_col:
            st.subheader("1️⃣ Deterministic Rule Engine")
            det_sub = st.session_state.det_findings_df[
                st.session_state.det_findings_df["row_number"] == row_num
            ]
            if det_sub.empty:
                st.success(f"✅ No findings under the {len(config['rules'])} configured deterministic rules.")
            else:
                for _, f in det_sub.iterrows():
                    st.error(
                        f"**{f['rule_id']} ({f['category']})** — Field: `{f['field']}`\n\n"
                        f"{f['message']}\n\n"
                        f"*Recommended:* {f['recommended_action']}"
                    )

            st.subheader("2️⃣ Mock Remark Review" if st.session_state.last_run_mode == "mock"
                         else "2️⃣ LLM Unstructured Remark Review")
            if not str(raw_sample.get("remarks", "")).strip():
                st.caption("No remarks text provided for this sample.")
            else:
                st.markdown(f"> **Raw Remarks:** `{raw_sample['remarks']}`")

            if target_row["llm_requires_review"]:
                st.error(
                    f"**Category:** {target_row['llm_issue_category']}\n\n"
                    f"**Summary:** {target_row['llm_summary']}\n\n"
                    f"**Advisory Action:** {target_row['llm_recommended_action']}"
                )
            elif target_row["llm_issue_category"] == "Not Applicable":
                st.markdown("**Not Applicable — No review input**")
                st.caption("No remarks or additional sample details to review. This is not an approval.")
            elif target_row["llm_issue_category"] == "Not Run":
                st.warning("Review not performed. No AI conclusion is available.")
            else:
                st.info(
                    f"**Category:** {target_row['llm_issue_category']}\n\n"
                    f"{target_row['llm_summary']}\n\n"
                    "This does not override deterministic findings or authorize acceptance."
                )

            st.subheader("3️⃣ Human-in-the-Loop Final Decision")
            if target_row["prior_decision_requires_review"]:
                st.warning("Prior decision retained in audit history; review context changed or is missing. Re-review required.")
            if target_row["needs_attention"]:
                st.caption("Reviewer rationale is required for flagged samples.")
            with st.form(key=f"decision_form_{target_row['review_context_id']}"):
                current_dec = target_row["human_decision"]
                default_idx = (
                    DECISION_OPTIONS.index(current_dec)
                    if current_dec in DECISION_OPTIONS
                    else 0
                )
                decision_choice = st.selectbox(
                    "Final Accessioning Decision",
                    options=DECISION_OPTIONS[1:],
                    index=default_idx - 1 if default_idx > 0 else None,
                    placeholder="Select a decision",
                )
                notes_input = st.text_area(
                    "Reviewer Rationale / Confirmation Notes",
                    placeholder="Enter SOP justification, supervisor confirmation, or query details...",
                )
                submitted = st.form_submit_button("💾 Save Decision to Audit Trail", type="primary", disabled=not audit_available)

                if submitted:
                    try:
                        save_human_decision(
                            dataset_id=current_dataset_id,
                            row_number=row_num,
                            sample_id=target_row["sample_id"],
                            reviewer_name=reviewer_name,
                            final_decision=decision_choice,
                            reviewer_notes=notes_input,
                            context=context,
                            integrated_df=integrated_df,
                            samples_df=st.session_state.samples_df,
                        )
                        st.session_state.decision_saved_notice = f"Decision '{decision_choice}' recorded for Row {row_num}!"
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save decision: {exc}")

            # Navigation follows the final decision form, outside its submit scope.
            prev_col, next_col, pending_col = st.columns(3)
            def move_to(n):
                st.session_state[selection_key] = n
            prev_col.button("Previous Sample", disabled=idx == 0,
                            on_click=move_to, args=(options[max(0, idx-1)],))
            next_col.button("Next Sample", disabled=idx == len(options)-1,
                            on_click=move_to, args=(options[min(len(options)-1, idx+1)],))
            pending_col.button("Next Pending Sample", disabled=next_pending is None,
                               on_click=move_to, args=(next_pending,))

# === TAB 2: Integrated Overview ===
with tab_overview:
    st.subheader("All Samples — Combined Validation & AI Review Summary")
    only_issues = st.checkbox("Filter: Show only flagged samples", value=False, key="tab2_filter")
    display_df = integrated_df[integrated_df["needs_attention"]] if only_issues else integrated_df

    summary_cols = [
        "row_number",
        "sample_id",
        "sample_type",
        "test_type",
        "det_finding_count",
        "det_rule_ids",
        "llm_issue_category",
        "human_decision",
    ]
    styled_df = display_df[summary_cols].style.apply(highlight_flagged_rows, axis=1)

    st.dataframe(
        styled_df,
        hide_index=True,
        use_container_width=True,
    )

    csv_export = csv_export_bytes(display_df)
    st.download_button(
        "⬇️ Download Integrated Report (CSV)",
        data=csv_export,
        file_name="integrated_accessioning_review.csv",
        mime="text/csv",
        disabled=not audit_available,
    )

# === TAB 3: Audit Trail ===
with tab_audit:
    st.subheader("Human Review Decision Log (Audit Trail)")
    st.caption("History includes all datasets. Legacy entries without a matching dataset and review context are retained but never applied to a current sample.")
    if not audit_available:
        st.warning("Audit history unavailable. No records have been overwritten.")
    elif decisions_df.empty:
        st.info("No human decisions have been recorded yet. Use Tab 1 to review and approve/reject samples.")
    else:
        st.dataframe(decisions_df, hide_index=True, use_container_width=True)
        audit_export = csv_export_bytes(decisions_df)
        st.download_button(
            "⬇️ Download Audit Trail (CSV)",
            data=audit_export,
            file_name="review_decisions_audit_trail.csv",
            mime="text/csv",
        )