# Vendor Onboarding Automation

An automated process that takes a vendor submission and produces an
Approved, Pending, or Rejected decision with visible reasoning and a
drafted vendor email.

## How it works

Intake, Extraction, Completeness, Format, Cross-check, Risk, Decision,
Communication, Log. Every stage is visible in the live run view and every
run is stored for the dashboard.

- Decisions come from deterministic, explainable rules (src/rules.py).
- An LLM (Google Gemini) is used only for extracting fields from documents
  and drafting vendor emails. If the LLM is unavailable, rule-based
  fallbacks keep the process running and decisions stay identical.

## Decision rules

| Situation | Status |
|---|---|
| All fields, documents and checks pass | Approved |
| Missing field or document, invalid tax ID, name mismatch, wrong document | Pending |
| Bank account or tax ID already registered to a different company | Rejected |

## Edge cases included

| Submission | Scenario | Expected |
|---|---|---|
| SUB-002 | Bank account held by an individual, not the company | Pending |
| SUB-003 | US tax ID given in SSN format instead of EIN | Pending |
| SUB-004 | Bank account already registered to another vendor | Rejected |
| SUB-005 | Utility bill uploaded instead of a bank letter | Pending |

## Run locally

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python setup_data.py
    streamlit run app.py

Create a .env file:

    GEMINI_API_KEY=your_key
    GEMINI_MODELS=gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.5-flash
    USE_LLM=true

## Project structure

    app.py            Streamlit UI (live run view and dashboard)
    run_cli.py        Command line runner
    setup_data.py     Generates sample data
    src/pipeline.py   Stage orchestration
    src/rules.py      Validation and decision rules
    src/extractor.py  Document field extraction
    src/emailer.py    Vendor email drafting
    src/llm.py        Gemini client with retry and fallback models
    src/db.py         SQLite storage
    docs/             Process map and assumptions