# Assumptions

1. Vendor submissions arrive via a web form with uploaded documents
   (PDF, image, or text).
2. Supported countries: India, USA, UK.
   - India: GSTIN (15 characters)
   - USA: EIN (9 digits, format XX-XXXXXXX)
   - UK: VAT number (GB + 9 digits)
3. Required fields: company name, country, address, tax ID, bank name,
   account holder name, account number, contact email.
4. Required documents: tax registration certificate and bank letter
   (or cancelled cheque).
5. Name matching is fuzzy, not exact
   (for example, "Acme Pvt Ltd" matches "ACME Private Limited").
6. The existing vendor database is simulated (SQLite table with a few
   pre-approved vendors).
7. Hard rejection is reserved for strong fraud signals only
   (for example, a duplicate bank account under a different company name).
   Everything else fixable is Pending.
8. Tax IDs are validated by format only. No live government API
   verification (would be added in production).
9. Vendor emails are drafted, not sent, so a human can review them
   before anything goes out.