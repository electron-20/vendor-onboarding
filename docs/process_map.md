# Vendor Onboarding: Process Map

**Input:** Vendor submission (form fields + uploaded documents)
**Output:** Status (Approved / Pending / Rejected) + reasoning + vendor email draft

## Pipeline

1. **Intake**
   Save the submission, assign a submission ID and timestamp.

2. **Extraction**
   Use an LLM to extract fields from uploaded documents
   (tax certificate, bank letter).

3. **Completeness Check**
   Are all required fields and documents present?
   If not, record the missing items.

4. **Format Check**
   Is the tax ID valid for the claimed country?
   Are the email and account number formats valid?

5. **Cross-Check (Consistency)**
   - Company name on form vs tax document vs bank account holder
   - Country on form vs bank country vs tax ID country

6. **Risk Check**
   - Duplicate vendor (same tax ID or bank account already exists)
   - Free email domain (gmail, yahoo, etc.)

7. **Decision**
   - Hard fail (fraud signal or duplicate) -> REJECTED
   - Fixable issues or missing items -> PENDING
   - All checks pass -> APPROVED

8. **Communication**
   For Pending or Rejected: draft an email to the vendor explaining
   exactly what is needed or why the submission was rejected.

9. **Log**
   Save status, reasoning, and email draft to the database
   so the dashboard can display history.

## Decision Rules

| Situation | Status |
|---|---|
| All fields, documents, and checks pass | Approved |
| Required field or document missing | Pending |
| Tax ID format invalid for country | Pending |
| Name mismatch across documents | Pending (flagged) |
| Duplicate bank account under a different name | Rejected |