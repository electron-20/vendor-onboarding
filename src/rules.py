import re
from rapidfuzz import fuzz

REQUIRED_FIELDS = {
    "company_name": "Company name",
    "country": "Country",
    "address": "Business address",
    "tax_id": "Tax ID",
    "bank_name": "Bank name",
    "account_holder_name": "Bank account holder name",
    "account_number": "Bank account number",
    "contact_email": "Contact email",
}
REQUIRED_DOCS = {
    "tax_certificate": "Tax registration certificate",
    "bank_letter": "Bank letter or cancelled cheque",
}
FREE_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com", "proton.me"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TAX_ID_RULES = {
    "India": (re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$"), "GSTIN, 15 characters, e.g. 06AABCS1234F1Z7"),
    "USA": (re.compile(r"^\d{2}-\d{7}$"), "EIN, format XX-XXXXXXX"),
    "UK": (re.compile(r"^GB\d{9}$"), "VAT number, GB followed by 9 digits"),
}
NAME_MATCH_THRESHOLD = 85
ABBREVIATIONS = {"pvt": "private", "ltd": "limited", "co": "company", "corp": "corporation", "inc": "incorporated"}
LEGAL_SUFFIXES = {"private", "limited", "company", "llc", "llp", "plc", "corporation", "incorporated"}


def _c(check, passed, message, severity="fixable", request=None):
    return {"check": check, "passed": passed, "severity": severity, "message": message, "request": request}


def _digits(value):
    return re.sub(r"\D", "", str(value or ""))


def _tax_norm(value):
    return re.sub(r"\s", "", str(value or "")).upper()


def normalize_name(name):
    words = re.sub(r"[^a-z0-9 ]", " ", str(name or "").lower()).split()
    words = [ABBREVIATIONS.get(w, w) for w in words]
    words = [w for w in words if w not in LEGAL_SUFFIXES]
    return " ".join(words)


def names_match(a, b):
    score = fuzz.token_sort_ratio(normalize_name(a), normalize_name(b))
    return score >= NAME_MATCH_THRESHOLD, score


# ---------- Stage 3: completeness ----------
def check_completeness(form, docs):
    missing_fields = [label for key, label in REQUIRED_FIELDS.items() if not str(form.get(key) or "").strip()]
    missing_docs = [label for key, label in REQUIRED_DOCS.items() if not str(docs.get(key) or "").strip()]
    return [
        _c("Required fields", not missing_fields,
           "All required fields provided" if not missing_fields else "Missing fields: " + ", ".join(missing_fields),
           request=("Please provide: " + ", ".join(missing_fields)) if missing_fields else None),
        _c("Required documents", not missing_docs,
           "All required documents attached" if not missing_docs else "Missing documents: " + ", ".join(missing_docs),
           request=("Please upload: " + ", ".join(missing_docs)) if missing_docs else None),
    ]


# ---------- Stage 4: format ----------
def check_format(form):
    out = []
    country = str(form.get("country") or "").strip()
    tax = _tax_norm(form.get("tax_id"))
    if tax:
        rule = TAX_ID_RULES.get(country)
        if rule is None:
            out.append(_c("Tax ID format", False, f"No validation rule for country '{country}'",
                          request="Please confirm your country of registration (supported: India, USA, UK)."))
        else:
            pattern, expected = rule
            ok = bool(pattern.match(tax))
            msg = f"Tax ID matches {country} format" if ok else f"Tax ID '{tax}' is not a valid {country} format"
            if not ok and country == "USA" and re.match(r"^\d{3}-\d{2}-\d{4}$", tax):
                msg += " (it looks like an SSN, not a business EIN)"
            out.append(_c("Tax ID format", ok, msg,
                          request=None if ok else f"Please provide a valid {country} tax ID ({expected})."))

    email = str(form.get("contact_email") or "").strip()
    if email:
        valid = bool(EMAIL_RE.match(email))
        out.append(_c("Email format", valid, "Email format is valid" if valid else f"Invalid email '{email}'",
                      request=None if valid else "Please provide a valid contact email address."))
        if valid and email.split("@")[1].lower() in FREE_EMAIL_DOMAINS:
            out.append(_c("Business email", False, f"Free email domain used ({email.split('@')[1].lower()})", severity="info"))

    acct = _digits(form.get("account_number"))
    if acct:
        ok = 6 <= len(acct) <= 18
        out.append(_c("Account number format", ok,
                      "Account number length is valid" if ok else f"Account number has {len(acct)} digits (expected 6 to 18)",
                      request=None if ok else "Please provide a valid bank account number."))
    return out


# ---------- Stage 5: cross-check ----------
def check_consistency(form, extracted):
    out = []
    tax_doc = extracted.get("tax_doc") or {}
    bank_doc = extracted.get("bank_doc") or {}
    company = form.get("company_name") or ""
    holder = form.get("account_holder_name") or ""

    if tax_doc:
        ok = tax_doc.get("doc_type") == "tax_registration"
        out.append(_c("Tax document type", ok,
                      "Tax document is a valid registration document" if ok else "Uploaded tax document is not a tax registration document",
                      request=None if ok else "Please upload your official tax registration certificate (GST certificate, W-9, or VAT certificate)."))
        if ok and tax_doc.get("legal_name"):
            m, score = names_match(company, tax_doc["legal_name"])
            out.append(_c("Company name vs tax document", m,
                          f"Form: '{company}' | Tax document: '{tax_doc['legal_name']}' (similarity {score:.0f})",
                          request=None if m else "The company name on your form does not match your tax certificate. Please confirm your legal name."))
        if ok and tax_doc.get("tax_id"):
            same = _tax_norm(tax_doc["tax_id"]) == _tax_norm(form.get("tax_id"))
            out.append(_c("Tax ID vs tax document", same,
                          "Tax ID matches the document" if same else f"Form tax ID '{form.get('tax_id')}' differs from document '{tax_doc['tax_id']}'",
                          request=None if same else "The tax ID on your form does not match your tax certificate. Please correct one of them."))

    if bank_doc:
        ok = bank_doc.get("doc_type") == "bank_letter"
        out.append(_c("Bank document type", ok,
                      "Bank document is a valid bank letter" if ok else "Uploaded bank document is not a bank letter or cancelled cheque",
                      request=None if ok else "Please upload a bank account confirmation letter or a cancelled cheque (we received a different type of document)."))
        if ok and bank_doc.get("account_holder"):
            m, score = names_match(holder, bank_doc["account_holder"])
            out.append(_c("Account holder vs bank letter", m,
                          f"Form: '{holder}' | Bank letter: '{bank_doc['account_holder']}' (similarity {score:.0f})",
                          request=None if m else "The account holder name on your form does not match your bank letter."))
        if ok and bank_doc.get("account_number"):
            same = _digits(bank_doc["account_number"]) == _digits(form.get("account_number"))
            out.append(_c("Account number vs bank letter", same,
                          "Account number matches the bank letter" if same else "Account number on form differs from the bank letter",
                          request=None if same else "The account number on your form does not match your bank letter. Please correct one of them."))

    if holder and company:
        m, score = names_match(holder, company)
        out.append(_c("Account holder vs company name", m,
                      f"Company: '{company}' | Account holder: '{holder}' (similarity {score:.0f})",
                      request=None if m else f"The bank account must be held in the company's name. Please provide a bank letter for an account in the name of '{company}'."))
    return out


# ---------- Stage 6: risk ----------
def check_risk(form, existing_vendors):
    company = form.get("company_name") or ""
    acct = _digits(form.get("account_number"))
    tax = _tax_norm(form.get("tax_id"))
    for v in existing_vendors:
        same_acct = bool(acct) and acct == _digits(v.get("account_number"))
        same_tax = bool(tax) and tax == _tax_norm(v.get("tax_id"))
        if same_acct or same_tax:
            same_name, _ = names_match(company, v["company_name"])
            what = "bank account" if same_acct else "tax ID"
            if same_name:
                msg = f"Duplicate: this vendor already exists as '{v['company_name']}' (same {what})"
            else:
                msg = f"FRAUD SIGNAL: {what} already registered to a different company ('{v['company_name']}')"
            return [_c("Duplicate / conflict check", False, msg, severity="hard")]
    return [_c("Duplicate / conflict check", True, "No conflict with existing vendors")]


# ---------- Stage 7: decision ----------
def decide(checks):
    failed = [c for c in checks if not c["passed"]]
    if any(c["severity"] == "hard" for c in failed):
        return "REJECTED", failed
    if any(c["severity"] == "fixable" for c in failed):
        return "PENDING", failed
    return "APPROVED", failed