import json
import os

os.makedirs("data/submissions", exist_ok=True)

existing_vendors = [
    {
        "company_name": "Orion Industrial Supplies Pvt Ltd",
        "country": "India",
        "tax_id": "27AABCO5521K1Z9",
        "account_number": "50100234567890",
    },
    {
        "company_name": "Cascade Office Solutions LLC",
        "country": "USA",
        "tax_id": "84-2917365",
        "account_number": "004512398760",
    },
]

submissions = {
    "01_happy_path.json": {
        "submission_id": "SUB-001",
        "scenario": "Happy path: everything valid and consistent",
        "form": {
            "company_name": "Sharma Textiles Pvt Ltd",
            "country": "India",
            "address": "Plot 14, Industrial Area Phase 2, Panipat, Haryana 132103",
            "tax_id": "06AABCS1234F1Z7",
            "bank_name": "HDFC Bank",
            "account_holder_name": "Sharma Textiles Pvt Ltd",
            "account_number": "50200098761234",
            "contact_email": "accounts@sharmatextiles.in",
        },
        "documents": {
            "tax_certificate": "GOODS AND SERVICES TAX - REGISTRATION CERTIFICATE\nLegal Name: SHARMA TEXTILES PRIVATE LIMITED\nGSTIN: 06AABCS1234F1Z7\nAddress: Plot 14, Industrial Area Phase 2, Panipat, Haryana 132103\nStatus: Active",
            "bank_letter": "HDFC BANK - ACCOUNT CONFIRMATION LETTER\nAccount Holder: Sharma Textiles Private Limited\nAccount Number: 50200098761234\nBranch: Panipat Main\nIFSC: HDFC0000412",
        },
    },
    "02_name_mismatch.json": {
        "submission_id": "SUB-002",
        "scenario": "Edge case: bank account holder is a person, not the company",
        "form": {
            "company_name": "Nova Packaging Pvt Ltd",
            "country": "India",
            "address": "B-22, Sector 63, Noida, Uttar Pradesh 201301",
            "tax_id": "09AAHCN7788P1Z2",
            "bank_name": "ICICI Bank",
            "account_holder_name": "Rajesh Kumar",
            "account_number": "123401005678",
            "contact_email": "finance@novapackaging.in",
        },
        "documents": {
            "tax_certificate": "GOODS AND SERVICES TAX - REGISTRATION CERTIFICATE\nLegal Name: NOVA PACKAGING PRIVATE LIMITED\nGSTIN: 09AAHCN7788P1Z2\nAddress: B-22, Sector 63, Noida, Uttar Pradesh 201301\nStatus: Active",
            "bank_letter": "ICICI BANK - ACCOUNT CONFIRMATION LETTER\nAccount Holder: Rajesh Kumar\nAccount Number: 123401005678\nBranch: Noida Sector 62\nIFSC: ICIC0001234",
        },
    },
    "03_wrong_tax_id.json": {
        "submission_id": "SUB-003",
        "scenario": "Edge case: tax ID in SSN format instead of EIN format",
        "form": {
            "company_name": "Brightline Logistics LLC",
            "country": "USA",
            "address": "410 Market Street, Suite 200, Austin, TX 78701",
            "tax_id": "123-45-6789",
            "bank_name": "Chase Bank",
            "account_holder_name": "Brightline Logistics LLC",
            "account_number": "887766554433",
            "contact_email": "billing@brightlinelogistics.com",
        },
        "documents": {
            "tax_certificate": "IRS FORM W-9 (Request for Taxpayer Identification Number)\nName: Brightline Logistics LLC\nTax ID: 123-45-6789\nAddress: 410 Market Street, Suite 200, Austin, TX 78701",
            "bank_letter": "CHASE BANK - ACCOUNT VERIFICATION\nAccount Holder: Brightline Logistics LLC\nAccount Number: 887766554433\nRouting: 111000614",
        },
    },
    "04_duplicate_bank.json": {
        "submission_id": "SUB-004",
        "scenario": "Edge case: new vendor reuses an existing vendor's bank account",
        "form": {
            "company_name": "Zenith Trading Co",
            "country": "India",
            "address": "Shop 9, Lajpat Market, Delhi 110024",
            "tax_id": "07AAJCZ4410Q1Z4",
            "bank_name": "State Bank of India",
            "account_holder_name": "Zenith Trading Co",
            "account_number": "50100234567890",
            "contact_email": "zenith.trading@gmail.com",
        },
        "documents": {
            "tax_certificate": "GOODS AND SERVICES TAX - REGISTRATION CERTIFICATE\nLegal Name: ZENITH TRADING COMPANY\nGSTIN: 07AAJCZ4410Q1Z4\nAddress: Shop 9, Lajpat Market, Delhi 110024\nStatus: Active",
            "bank_letter": "STATE BANK OF INDIA - ACCOUNT CONFIRMATION\nAccount Holder: Zenith Trading Co\nAccount Number: 50100234567890\nBranch: Lajpat Nagar",
        },
    },
    "05_wrong_document.json": {
        "submission_id": "SUB-005",
        "scenario": "Edge case: wrong document attached as bank letter",
        "form": {
            "company_name": "Thames Valley Components Ltd",
            "country": "UK",
            "address": "12 Station Road, Reading, RG1 1LG",
            "tax_id": "GB123456789",
            "bank_name": "Barclays",
            "account_holder_name": "Thames Valley Components Ltd",
            "account_number": "40123456",
            "contact_email": "ap@thamesvalleycomponents.co.uk",
        },
        "documents": {
            "tax_certificate": "HMRC VAT REGISTRATION CERTIFICATE\nTrading Name: Thames Valley Components Ltd\nVAT Number: GB123456789\nAddress: 12 Station Road, Reading, RG1 1LG",
            "bank_letter": "THAMES WATER - UTILITY BILL\nCustomer: Thames Valley Components Ltd\nService Address: 12 Station Road, Reading, RG1 1LG\nAmount Due: GBP 184.20\nBilling Period: Oct 2026",
        },
    },
}

with open("data/existing_vendors.json", "w", encoding="utf-8") as f:
    json.dump(existing_vendors, f, indent=2)

for name, content in submissions.items():
    with open(os.path.join("data", "submissions", name), "w", encoding="utf-8") as f:
        json.dump(content, f, indent=2)

print("Created data/existing_vendors.json and", len(submissions), "submission files")