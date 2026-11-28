from src.llm import ask_gemini

PROMPT = """Write a short, professional email (maximum 120 words) from the Procurement team to a prospective vendor.
Plain text only, no markdown. Start with a line "Subject: ...".

Vendor company: <<COMPANY>>
Onboarding status: <<STATUS>>
Items needed from the vendor:
<<ITEMS>>

Rules:
- If status is PENDING: politely list exactly the items needed, nothing else.
- If status is REJECTED: say we are unable to proceed with onboarding at this time. Do NOT mention fraud, duplicates, other vendors, or internal checks.
- If status is APPROVED: confirm approval and say the Accounts Payable team will be in touch.
- Sign off as "Procurement Team".
"""


def _fallback_email(company, status, requests):
    if status == "APPROVED":
        return (f"Subject: Vendor onboarding approved - {company}\n\nDear {company} team,\n\n"
                "Your vendor onboarding has been approved. Our Accounts Payable team will be in touch shortly.\n\n"
                "Regards,\nProcurement Team")
    if status == "PENDING":
        items = "\n".join(f"- {r}" for r in requests)
        return (f"Subject: Action needed to complete your vendor onboarding - {company}\n\nDear {company} team,\n\n"
                f"Thank you for your submission. To complete onboarding, we need the following:\n{items}\n\n"
                "Please reply with the updated information.\n\nRegards,\nProcurement Team")
    return (f"Subject: Vendor onboarding update - {company}\n\nDear {company} team,\n\n"
            "Thank you for your interest. After review, we are unable to proceed with onboarding at this time.\n\n"
            "Regards,\nProcurement Team")


def draft_email(form, status, failed_checks):
    """Returns (email_text, method)."""
    company = form.get("company_name") or "Vendor"
    requests = []
    for c in failed_checks:
        if c.get("request") and c["request"] not in requests:
            requests.append(c["request"])
    try:
        items = "\n".join(f"- {r}" for r in requests) or "(none)"
        prompt = PROMPT.replace("<<COMPANY>>", company).replace("<<STATUS>>", status).replace("<<ITEMS>>", items)
        return ask_gemini(prompt).strip(), "llm"
    except Exception:
        return _fallback_email(company, status, requests), "template"