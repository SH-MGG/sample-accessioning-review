"""Streamlit MVP UI for AI-Assisted Sample Accessioning Review System."""

import os
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from src.llm_reviewer import review_samples_batch
from src.review_manager import (
    DECISION_OPTIONS,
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


def init_session_state():
    if "samples_df" not in st.session_state:
        st.session_state.samples_df = load_samples(DEFAULT_DATA_PATH)
    if "det_findings_df" not in st.session_state:
        st.session_state.det_findings_df = None
    if "llm_findings_df" not in st.session_state:
        st.session_state.llm_findings_df = None
    if "last_run_mode" not in st.session_state:
        st.session_state.last_run_mode = os.getenv("LLM_MODE", "mock").lower()


def run_full_pipeline(samples_df, ref_date, llm_mode):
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


init_session_state()

# --- Sidebar Controls ---
with st.sidebar:
    st.header("⚙️ Review Settings")

    data_source = st.radio(
        "Data Source",
        ["Default Synthetic Dataset (25 samples)", "Upload Custom CSV"],
    )

    if data_source == "Upload Custom CSV":
        uploaded_file = st.file_uploader("Upload accessioning CSV", type=["csv"])
        if uploaded_file is not None:
            st.session_state.samples_df = pd.read_csv(
                uploaded_file, dtype=str, keep_default_na=False, encoding="utf-8-sig"
            )
    else:
        st.session_state.samples_df = load_samples(DEFAULT_DATA_PATH)

    ref_date = st.date_input(
        "Validation Reference Date",
        value=date(2026, 11, 28),
    )

    selected_mode = st.selectbox(
        "LLM Review Mode",
        options=["mock", "live"],
        index=0 if os.getenv("LLM_MODE", "mock").lower() == "mock" else 1,
        help="'mock' uses zero-cost local simulation; 'live' calls Google Gemini API.",
    )

    reviewer_name = st.text_input("Reviewer Name", value="QA_Reviewer_01")

    if st.button("🚀 Run Validation & AI Review", type="primary", use_container_width=True):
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

# Auto-run once on initial load so dashboard is immediately populated
if st.session_state.det_findings_df is None:
    run_full_pipeline(
        st.session_state.samples_df,
        ref_date,
        st.session_state.last_run_mode,
    )

# --- Main Header ---
st.title("🧪 AI-Assisted Sample Accessioning Review System")
st.markdown(
    "Hybrid quality review combining **deterministic SOP rules** with "
    "**LLM unstructured remark analysis** and **Human-in-the-loop governance**."
)

integrated_df = build_integrated_review_table(
    st.session_state.samples_df,
    st.session_state.det_findings_df,
    st.session_state.llm_findings_df,
)
decisions_df = load_decision_history()

# Map latest human decision per row_number
latest_decisions = {}
if not decisions_df.empty:
    for _, d_row in decisions_df.iterrows():
        latest_decisions[str(d_row["row_number"])] = d_row["final_decision"]

integrated_df["human_decision"] = integrated_df["row_number"].astype(str).map(
    lambda r: latest_decisions.get(r, "Pending Review")
)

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
    "AI Remark Flags",
    int(integrated_df["llm_requires_review"].sum()),
    delta=f"Mode: {st.session_state.last_run_mode.upper()}",
)
completed_count = (integrated_df["human_decision"] != "Pending Review").sum()
col4.metric("Human Decisions Recorded", f"{completed_count} / {len(integrated_df)}")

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
        options = [
            f"Row {r['row_number']} | {r['sample_id'] or '(Missing ID)'} "
            f"[{r['human_decision']}] "
            f"{'⚠️' if r['needs_attention'] else '✅'}"
            for _, r in selectable_df.iterrows()
        ]
        selected_label = st.selectbox("Select Sample to Review", options)
        selected_idx = options.index(selected_label)
        target_row = selectable_df.iloc[selected_idx]
        row_num = int(target_row["row_number"])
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
                st.success("✅ Passed all 16 deterministic validation rules.")
            else:
                for _, f in det_sub.iterrows():
                    st.error(
                        f"**{f['rule_id']} ({f['category']})** — Field: `{f['field']}`\n\n"
                        f"{f['message']}\n\n"
                        f"*Recommended:* {f['recommended_action']}"
                    )

            st.subheader("2️⃣ AI Unstructured Remark Review")
            if not str(raw_sample.get("remarks", "")).strip():
                st.info("No remarks text provided for this sample.")
            else:
                st.markdown(f"> **Raw Remarks:** `{raw_sample['remarks']}`")

            if target_row["llm_requires_review"]:
                st.warning(
                    f"**Category:** {target_row['llm_issue_category']}\n\n"
                    f"**Summary:** {target_row['llm_summary']}\n\n"
                    f"**Advisory Action:** {target_row['llm_recommended_action']}"
                )
            else:
                st.success(
                    f"**Category:** {target_row['llm_issue_category']}\n\n"
                    f"{target_row['llm_summary']}"
                )

            st.subheader("3️⃣ Human-in-the-Loop Final Decision")
            with st.form(key=f"decision_form_{row_num}"):
                current_dec = target_row["human_decision"]
                default_idx = (
                    DECISION_OPTIONS.index(current_dec)
                    if current_dec in DECISION_OPTIONS
                    else 0
                )
                decision_choice = st.selectbox(
                    "Final Accessioning Decision",
                    options=DECISION_OPTIONS[1:],  # Exclude Pending Review
                    index=max(0, default_idx - 1),
                )
                notes_input = st.text_area(
                    "Reviewer Rationale / Confirmation Notes",
                    placeholder="Enter SOP justification, supervisor confirmation, or query details...",
                )
                submitted = st.form_submit_button("💾 Save Decision to Audit Trail", type="primary")

                if submitted:
                    try:
                        save_human_decision(
                            row_number=row_num,
                            sample_id=target_row["sample_id"],
                            reviewer_name=reviewer_name,
                            final_decision=decision_choice,
                            reviewer_notes=notes_input,
                            deterministic_rule_ids=target_row["det_rule_ids"],
                            llm_issue_categories=target_row["llm_issue_category"],
                            llm_mode=st.session_state.last_run_mode,
                        )
                        st.success(f"Decision '{decision_choice}' recorded for Row {row_num}!")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save decision: {exc}")

# === TAB 2: Integrated Overview ===
with tab_overview:
    st.subheader("All Samples — Combined Validation & AI Review Summary")
    only_issues = st.checkbox("Filter: Show only flagged samples", value=False, key="tab2_filter")
    display_df = integrated_df[integrated_df["needs_attention"]] if only_issues else integrated_df

    st.dataframe(
        display_df[[
            "row_number",
            "sample_id",
            "sample_type",
            "test_type",
            "det_finding_count",
            "det_rule_ids",
            "llm_issue_category",
            "human_decision",
        ]],
        hide_index=True,
        use_container_width=True,
    )

    csv_export = display_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        "⬇️ Download Integrated Report (CSV)",
        data=csv_export,
        file_name="integrated_accessioning_review.csv",
        mime="text/csv",
    )

# === TAB 3: Audit Trail ===
with tab_audit:
    st.subheader("Human Review Decision Log (Audit Trail)")
    if decisions_df.empty:
        st.info("No human decisions have been recorded yet. Use Tab 1 to review and approve/reject samples.")
    else:
        st.dataframe(decisions_df, hide_index=True, use_container_width=True)
        audit_export = decisions_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button(
            "⬇️ Download Audit Trail (CSV)",
            data=audit_export,
            file_name="review_decisions_audit_trail.csv",
            mime="text/csv",
        )