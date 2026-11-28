import glob
import html
import json
import os
import time

import pandas as pd
import streamlit as st

from src import db
from src.pipeline import run_pipeline

st.set_page_config(page_title="Vendor Onboarding", layout="wide")
db.init_db()

STAGES = ["Intake", "Extraction", "Completeness", "Format", "Cross-check",
          "Risk", "Decision", "Communication", "Log"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
p, h1, h2, h3, h4, label, li, td, th, textarea, input {
    font-family: 'Inter', sans-serif !important;
}
h1, h2, h3 { font-weight: 600; letter-spacing: -0.01em; color: #0F172A; }
footer { visibility: hidden; }

.stage {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 14px; margin-bottom: 6px;
    border: 1px solid #E5E7EB; border-radius: 8px; background: #FFFFFF;
}
.stage .dot { width: 10px; height: 10px; border-radius: 50%; background: #CBD5E1; flex: none; }
.stage.running .dot { background: #1D4ED8; box-shadow: 0 0 0 4px #DBEAFE; }
.stage.done .dot { background: #15803D; }
.stage .sname { font-weight: 600; min-width: 140px; color: #0F172A; }
.stage.waiting .sname { color: #94A3B8; }
.stage .sdetail { color: #475569; font-size: 0.9rem; }

.result-head { display: flex; align-items: center; gap: 14px; margin: 8px 0 4px 0; }
.result-head .meta { color: #64748B; font-size: 0.9rem; }
.badge {
    display: inline-block; padding: 5px 16px; border-radius: 999px;
    font-weight: 600; font-size: 0.85rem; letter-spacing: 0.06em;
}
.badge.approved { background: #DCFCE7; color: #166534; }
.badge.pending  { background: #FEF3C7; color: #92400E; }
.badge.rejected { background: #FEE2E2; color: #991B1B; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def load_vendors():
    with open("data/existing_vendors.json", encoding="utf-8") as f:
        return json.load(f)


def stage_row(name, state, detail=""):
    return (f'<div class="stage {state}"><span class="dot"></span>'
            f'<span class="sname">{html.escape(name)}</span>'
            f'<span class="sdetail">{html.escape(detail or "")}</span></div>')


def badge(status):
    return f'<span class="badge {status.lower()}">{status}</span>'


def check_label(c):
    if c["passed"]:
        return "Pass"
    if c["severity"] == "hard":
        return "Hard fail"
    if c["severity"] == "fixable":
        return "Fail"
    return "Warning"


def run_silent(submission, vendors):
    """Run the pipeline without live UI updates and save the result."""
    result = None
    for ev in run_pipeline(submission, vendors):
        if ev["stage"] == "Result":
            result = ev["data"]
    db.save_run(result)
    return result


def show_result(r):
    st.markdown(
        f'<div class="result-head">{badge(r["status"])}'
        f'<span class="meta">{html.escape(r["submission_id"])} | '
        f'{html.escape(str(r["company"]))} | {r["timestamp"]}</span></div>',
        unsafe_allow_html=True,
    )

    st.subheader("Reasoning")
    if r["reasons"]:
        for reason in r["reasons"]:
            st.markdown(f"- {reason}")
    else:
        st.markdown("- All checks passed")

    st.subheader("Checks performed")
    rows = [{"Check": c["check"], "Result": check_label(c), "Detail": c["message"]} for c in r["checks"]]
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Vendor email draft")
        st.caption(f"Generated via: {r['email_method']}")
        st.text_area("Email", r["email"], height=260, label_visibility="collapsed",
                     key=f"email_{r['submission_id']}_{r['timestamp']}")
    with right:
        st.subheader("Extracted document data")
        st.caption(f"Extraction method: {r['extraction_method']}")
        st.json(r["extracted"])


def page_run():
    st.title("Process a Submission")
    st.caption("Select a vendor submission and watch each stage of the onboarding process execute.")

    source = st.radio("Input source", ["Sample submission", "Upload JSON"], horizontal=True)

    submission = None
    if source == "Sample submission":
        files = sorted(glob.glob("data/submissions/*.json"))
        path = st.selectbox("Submission", files, format_func=os.path.basename)
        if path:
            with open(path, encoding="utf-8") as f:
                submission = json.load(f)
    else:
        up = st.file_uploader("Upload a submission JSON file", type="json")
        if up:
            try:
                submission = json.load(up)
            except Exception:
                st.error("The uploaded file is not valid JSON.")

    if submission:
        with st.expander("View submission data"):
            st.json(submission)

    if st.button("Run process", type="primary", disabled=submission is None):
        if "form" not in submission or "submission_id" not in submission:
            st.error("The submission must contain 'submission_id' and 'form'.")
            return

        st.subheader("Live run")
        slots = {s: st.empty() for s in STAGES}
        for s in STAGES:
            slots[s].markdown(stage_row(s, "waiting"), unsafe_allow_html=True)

        result = None
        try:
            for ev in run_pipeline(submission, load_vendors()):
                if ev["stage"] == "Result":
                    result = ev["data"]
                    continue
                detail = ev["detail"] if ev["status"] == "done" else "In progress"
                slots[ev["stage"]].markdown(stage_row(ev["stage"], ev["status"], detail),
                                            unsafe_allow_html=True)
                time.sleep(0.5)

            slots["Log"].markdown(stage_row("Log", "running", "In progress"), unsafe_allow_html=True)
            db.save_run(result)
            time.sleep(0.3)
            slots["Log"].markdown(stage_row("Log", "done", "Saved to database"), unsafe_allow_html=True)
        except Exception as e:
            st.error(f"The process failed: {e}")
            return

        st.divider()
        show_result(result)


def page_dashboard():
    st.title("Dashboard")
    st.caption("History, status and outputs across all runs.")

    top_left, top_right = st.columns([3, 1])
    with top_right:
        if st.button("Load sample runs", help="Process all sample submissions and add them to history"):
            vendors = load_vendors()
            with st.spinner("Processing sample submissions..."):
                for path in sorted(glob.glob("data/submissions/*.json")):
                    with open(path, encoding="utf-8") as f:
                        run_silent(json.load(f), vendors)
            st.rerun()

    runs = db.get_runs()
    if not runs:
        st.info("No runs yet. Process a submission on the Run page, or load the sample runs.")
        return

    counts = db.status_counts()
    metrics = [("Total runs", len(runs)), ("Approved", counts.get("APPROVED", 0)),
               ("Pending", counts.get("PENDING", 0)), ("Rejected", counts.get("REJECTED", 0))]
    for col, (label, value) in zip(st.columns(4), metrics):
        with col.container(border=True):
            st.metric(label, value)

    chosen = st.multiselect("Filter by status", ["APPROVED", "PENDING", "REJECTED"],
                            default=["APPROVED", "PENDING", "REJECTED"])
    filtered = [r for r in runs if r["status"] in chosen]

    table = pd.DataFrame([{
        "Run": r["id"],
        "Time": r["timestamp"],
        "Submission": r["submission_id"],
        "Company": r["company"],
        "Status": r["status"],
        "Primary reason": r["reasons"][0] if r["reasons"] else "All checks passed",
    } for r in filtered])
    st.dataframe(table, hide_index=True)

    if filtered:
        st.subheader("Run details")
        labels = {r["id"]: f"#{r['id']} | {r['submission_id']} | {r['company']} | {r['status']}"
                  for r in filtered}
        pick = st.selectbox("Select a run", list(labels.keys()), format_func=lambda i: labels[i])
        show_result(next(r for r in filtered if r["id"] == pick))

    st.divider()
    if st.button("Clear history"):
        db.clear_runs()
        st.rerun()


st.sidebar.markdown("### Vendor Onboarding")
st.sidebar.caption("Automated vendor verification")
page = st.sidebar.radio("Navigation", ["Run", "Dashboard"], label_visibility="collapsed")
use_llm = st.sidebar.toggle("Use LLM (Gemini)", value=os.getenv("USE_LLM", "true").lower() != "false")
os.environ["USE_LLM"] = "true" if use_llm else "false"
st.sidebar.caption("When off, extraction and emails use rule-based fallbacks. Decisions are identical either way.")

if page == "Run":
    page_run()
else:
    page_dashboard()