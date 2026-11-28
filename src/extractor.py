import re
from src.llm import ask_json
import logging

PROMPT = """You are a document-extraction assistant for vendor onboarding.
Below are two uploaded documents as plain text. Extract the fields and return ONLY valid JSON, no explanation, no markdown.

Schema:
{
  "tax_doc": {"doc_type": "tax_registration | bank_letter | other", "legal_name": string or null, "tax_id": string or null},
  "bank_doc": {"doc_type": "tax_registration | bank_letter | other", "account_holder": string or null, "account_number": string or null}
}

Rules:
- doc_type is "tax_registration" only for GST, VAT, EIN or W-9 style tax documents.
- doc_type is "bank_letter" only for bank account confirmation letters or cancelled cheques.
- Anything else (for example a utility bill) is "other".
- Copy values exactly as written. Use null if a value is absent. Do not guess.

TAX DOCUMENT:
<<TAX>>

BANK DOCUMENT:
<<BANK>>
"""


def _grab(pattern, text):
    m = re.search(pattern, text, re.I)
    return m.group(1).strip() if m else None


def _fallback_extract(tax_text, bank_text):
    """Regex-based extraction, used when the LLM is unavailable."""
    out = {}
    if tax_text.strip():
        is_tax = bool(re.search(r"GOODS AND SERVICES TAX|VAT REGISTRATION|W-9|TAXPAYER", tax_text, re.I))
        out["tax_doc"] = {
            "doc_type": "tax_registration" if is_tax else "other",
            "legal_name": _grab(r"(?:Legal Name|Trading Name|Name)\s*:\s*(.+)", tax_text),
            "tax_id": _grab(r"(?:GSTIN|Tax ID|VAT Number|EIN)\s*:\s*([A-Z0-9\-]+)", tax_text),
        }
    if bank_text.strip():
        is_bank = bool(re.search(r"ACCOUNT (CONFIRMATION|VERIFICATION)|CANCELLED CHEQUE", bank_text, re.I))
        acct = _grab(r"Account Number\s*:\s*([\d ]+)", bank_text)
        out["bank_doc"] = {
            "doc_type": "bank_letter" if is_bank else "other",
            "account_holder": _grab(r"Account Holder\s*:\s*(.+)", bank_text),
            "account_number": acct.replace(" ", "") if acct else None,
        }
    return out


def extract_documents(documents):
    """Returns (extracted_dict, method) where method is 'llm' or 'fallback'."""
    tax_text = documents.get("tax_certificate") or ""
    bank_text = documents.get("bank_letter") or ""
    if not tax_text.strip() and not bank_text.strip():
        return {}, "none"
    try:
        prompt = PROMPT.replace("<<TAX>>", tax_text or "(not provided)").replace("<<BANK>>", bank_text or "(not provided)")
        data = ask_json(prompt)
        if not isinstance(data, dict) or "tax_doc" not in data or "bank_doc" not in data:
            raise ValueError("Unexpected JSON shape")
        if not tax_text.strip():
            data["tax_doc"] = {}
        if not bank_text.strip():
            data["bank_doc"] = {}
        return data, "llm"
    except Exception as e:
        logging.warning("LLM extraction failed, using fallback: %s", str(e)[:200])
        return _fallback_extract(tax_text, bank_text), "fallback"