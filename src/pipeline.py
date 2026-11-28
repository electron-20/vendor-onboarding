from datetime import datetime
from src import rules
from src.extractor import extract_documents
from src.emailer import draft_email


def _ev(stage, status, detail=None, data=None):
    return {"stage": stage, "status": status, "detail": detail, "data": data}


def run_pipeline(submission, existing_vendors):
    form = submission["form"]
    docs = submission.get("documents", {})
    checks = []

    # Stage 1: intake
    yield _ev("Intake", "running")
    yield _ev("Intake", "done", f"Received {submission['submission_id']} from {form.get('company_name', '(unnamed)')}")

    # Stage 2: extraction
    yield _ev("Extraction", "running")
    extracted, extraction_method = extract_documents(docs)
    yield _ev("Extraction", "done", f"Documents processed via {extraction_method}", extracted)

    # Stages 3-6: rule checks
    steps = [
        ("Completeness", lambda: rules.check_completeness(form, docs)),
        ("Format", lambda: rules.check_format(form)),
        ("Cross-check", lambda: rules.check_consistency(form, extracted)),
        ("Risk", lambda: rules.check_risk(form, existing_vendors)),
    ]
    for stage, fn in steps:
        yield _ev(stage, "running")
        results = fn()
        checks.extend(results)
        passed = sum(1 for c in results if c["passed"])
        yield _ev(stage, "done", f"{passed}/{len(results)} checks passed", results)

    # Stage 7: decision
    yield _ev("Decision", "running")
    status, failed = rules.decide(checks)
    reasons = [("[warning] " if c["severity"] == "info" else "") + c["message"] for c in failed]
    yield _ev("Decision", "done", f"Status: {status}")

    # Stage 8: communication
    yield _ev("Communication", "running")
    email, email_method = draft_email(form, status, failed)
    yield _ev("Communication", "done", f"Email drafted via {email_method}")

    result = {
        "submission_id": submission["submission_id"],
        "company": form.get("company_name"),
        "status": status,
        "reasons": reasons,
        "checks": checks,
        "extracted": extracted,
        "extraction_method": extraction_method,
        "email": email,
        "email_method": email_method,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    yield _ev("Result", "done", data=result)