"""Generate FICTIONAL test documents that exercise every feature and error state.

Writes to samples/test_documents/. All companies, people and figures are invented.
Run from the project root:  python -m scripts.make_test_documents
"""

import shutil

import pymupdf

from app.config import SAMPLE_OFFER_B_PATH, SAMPLES_DIR
from scripts.make_sample_pdf import build_html, render_pdf
from scripts.more_test_documents import MORE_DOCUMENTS

OUT_DIR = SAMPLES_DIR / "test_documents"


def signatures(company: str, person: str, role: str = "Employee") -> str:
    return f"<h2>Signatures</h2><p>For {company}: ____________</p><p>{role} ({person}): ____________</p>"


# ---------- 01: job offer with a full salary breakdown (income tax is above zero) ----------

JOB_OFFER = build_html(
    "Offer of Employment",
    "Date: 15 November 2026. Northwind Analytics Private Limited, a fictional company with its office in Gurugram, "
    'Haryana (the "Company"), is pleased to offer employment to C. Kumar (the "Employee"). All names and '
    "details in this document are invented for testing purposes.",
    [
        (
            "1. Position and Joining",
            "The Employee is offered the position of Data Analyst in the Business Insights team. "
            "The date of joining is 5 January 2027 at the Gurugram office.",
        ),
        (
            "2. Compensation",
            "The Employee shall receive a total cost to company of INR 18,40,032 per annum. "
            "The salary structure is set out in Annexure A.",
        ),
        (
            "3. Probation",
            "The Employee shall be on probation for three months from the date of joining.",
        ),
        (
            "4. Notice Period",
            "After confirmation, either party may end the employment by giving 90 days written notice. "
            "During probation, the notice period is 30 days.",
        ),
        (
            "5. Working Arrangement",
            "The Employee shall work from the office at least three days a week and may work from home on other days. "
            "Normal working hours are nine hours per day, five days a week.",
        ),
        (
            "6. Leave",
            "The Employee is entitled to 24 days of paid leave per calendar year.",
        ),
        (
            "7. Non-Compete",
            "For six months after leaving the Company, the Employee shall not join a direct competitor of the "
            "Company in the analytics consulting business in India.",
        ),
        (
            "8. Confidentiality and Data Protection",
            "The Employee shall keep all client data confidential and follow the Company data protection policy, "
            "which will be shared on the first day of employment.",
        ),
        (
            "9. Acceptance",
            "Please sign and return this offer within 3 days of the date of this letter.",
        ),
    ],
    [
        "Basic Salary: INR 7,20,000 per annum",
        "House Rent Allowance: INR 3,60,000 per annum",
        "Special Allowance: INR 4,32,000 per annum",
        "Employer Contribution to Provident Fund: INR 86,400 per annum",
        "Gratuity: INR 34,632 per annum",
        "Group Medical Insurance Premium: INR 15,000 per annum",
        "Annual Performance Bonus (at target): INR 1,92,000 per annum",
        "Total Cost to Company: INR 18,40,032 per annum",
    ],
    signatures("Northwind Analytics Private Limited", "C. Kumar"),
)

# ---------- 02: internship offer with a monthly stipend only ----------

INTERNSHIP = build_html(
    "Internship Offer Letter",
    "Date: 1 December 2026. Riverbend Labs Private Limited, a fictional company with its office in Pune, "
    'Maharashtra (the "Company"), offers an internship to D. Singh (the "Intern"), a third-year B.Tech student. '
    "All names and details in this document are invented for testing purposes.",
    [
        (
            "1. Internship Role and Duration",
            "The Intern is offered a Machine Learning Intern position in the Research team. "
            "The internship will run for six months from 2 January 2027 to 30 June 2027.",
        ),
        (
            "2. Stipend",
            "The Intern shall receive a stipend of INR 30,000 per month, paid on the last working day of each month. "
            "No other allowances are payable during the internship.",
        ),
        (
            "3. Working Mode",
            "The internship is fully remote. The Intern shall attend a weekly review meeting every Friday.",
        ),
        (
            "4. Leave",
            "The Intern may take up to 2 days of leave per month with prior approval from the mentor.",
        ),
        (
            "5. Pre-Placement Offer",
            "Based on performance, the Company may make a pre-placement offer for a full-time role. "
            "This letter does not guarantee a pre-placement offer.",
        ),
        (
            "6. Confidentiality and Intellectual Property",
            "The Intern shall keep all project information confidential. All code, models and reports created "
            "during the internship shall belong to the Company.",
        ),
        (
            "7. Termination",
            "Either party may end the internship by giving 7 days written notice.",
        ),
        (
            "8. Certificate",
            "On successful completion, the Intern shall receive an internship completion certificate.",
        ),
        (
            "9. Acceptance",
            "Please confirm acceptance by email within 5 days of the date of this letter, along with a "
            "no-objection certificate from your college.",
        ),
    ],
    None,
    signatures("Riverbend Labs Private Limited", "D. Singh", "Intern"),
)

# ---------- 04: job offer that states only the CTC, with a strict bond and missing annexure ----------

CTC_ONLY = build_html(
    "Appointment Letter",
    "Date: 10 November 2026. Bluepeak Systems Private Limited, a fictional company with its office in Chennai, "
    'Tamil Nadu (the "Company"), appoints E. Thomas (the "Employee"). All names and details in this document are '
    "invented for testing purposes.",
    [
        (
            "1. Appointment",
            "The Employee is appointed as Associate Software Engineer. The date of joining is 1 February 2027 at the "
            "Chennai office.",
        ),
        (
            "2. Remuneration",
            "The Employee shall receive a total cost to company of INR 6,50,000 per annum. The break-up of salary "
            "and applicable deductions is given in Annexure B.",
        ),
        (
            "3. Probation",
            "The Employee shall be on probation for twelve months. The Company may extend probation at its discretion.",
        ),
        (
            "4. Service Agreement",
            "The Employee agrees to serve the Company for a minimum period of 36 months from the date of joining. "
            "If the Employee leaves before completing 36 months, the Employee shall pay the Company INR 2,00,000 "
            "as liquidated damages.",
        ),
        (
            "5. Original Documents",
            "The Employee shall deposit original educational certificates with the Company, which will be returned "
            "after completion of the service period.",
        ),
        (
            "6. Notice Period",
            "Either party may terminate the employment by giving 90 days written notice or salary in lieu of notice.",
        ),
        (
            "7. Working Hours and Shifts",
            "The Employee may be required to work in rotational shifts, including night shifts and weekends, "
            "based on project requirements.",
        ),
        (
            "8. Non-Compete",
            "For 24 months after leaving the Company, the Employee shall not work for any client or competitor of "
            "the Company anywhere in the world.",
        ),
        (
            "9. Leave",
            "Leave shall be as per the Company leave policy.",
        ),
        (
            "10. Acceptance",
            "Please sign and return a copy of this letter within 2 days.",
        ),
    ],
    None,
    signatures("Bluepeak Systems Private Limited", "E. Thomas"),
)

# ---------- 05: not an employment document (should be politely declined) ----------

RENTAL = build_html(
    "Residential Rental Agreement",
    'This Rental Agreement is made on 1 November 2026 between F. Owner (the "Landlord") and G. Tenant '
    '(the "Tenant") for a flat in Ludhiana, Punjab. All names and details in this document are invented for '
    "testing purposes.",
    [
        ("1. Rent", "The Tenant shall pay a monthly rent of INR 15,000 on or before the 5th day of each month."),
        ("2. Security Deposit", "The Tenant shall pay a refundable security deposit of INR 45,000."),
        ("3. Term", "This agreement is for eleven months from 1 November 2026."),
        ("4. Maintenance", "The Tenant shall pay electricity and water charges as per actual usage."),
        ("5. Termination", "Either party may terminate this agreement by giving one month written notice."),
    ],
    None,
    "<h2>Signatures</h2><p>Landlord (F. Owner): ____________</p><p>Tenant (G. Tenant): ____________</p>",
)


# ---------- Error-state documents ----------


def scanned_image_only(text_pdf: bytes) -> bytes:
    """Turn each page into a picture, like a phone scan: it looks normal but has no extractable text."""
    with pymupdf.open(stream=text_pdf, filetype="pdf") as source, pymupdf.open() as scanned:
        for page in source:
            pixmap = page.get_pixmap(dpi=110)
            new_page = scanned.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pixmap)
        return scanned.tobytes(deflate=True)


def too_many_pages(count: int = 12) -> bytes:
    with pymupdf.open() as doc:
        for number in range(1, count + 1):
            page = doc.new_page()
            page.insert_text(
                (60, 80), f"FICTIONAL TEST DOCUMENT - Employment Policy Handbook, page {number}", fontsize=11
            )
            page.insert_text((60, 110), "This page exists only to test the page limit.", fontsize=11)
        return doc.tobytes()


def password_protected(text_pdf: bytes, password: str = "test123") -> bytes:  # noqa: S107 (a test-only file)
    with pymupdf.open(stream=text_pdf, filetype="pdf") as doc:
        return doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    job_offer = render_pdf(JOB_OFFER)
    files = {
        "01_job_offer_full_salary.pdf": job_offer,
        "02_internship_offer_stipend.pdf": render_pdf(INTERNSHIP),
        "04_job_offer_ctc_only_strict_terms.pdf": render_pdf(CTC_ONLY),
        "05_not_employment_rental_agreement.pdf": render_pdf(RENTAL),
        "06_scanned_image_only.pdf": scanned_image_only(job_offer),
        "07_too_many_pages.pdf": too_many_pages(),
        "08_password_protected.pdf": password_protected(job_offer),
        "09_not_a_pdf.txt": b"This is a plain text file, not a PDF. LegalLens should ask for a PDF.\n",
    }
    files.update({name: render_pdf(document_html) for name, document_html in MORE_DOCUMENTS.items()})
    for name, data in files.items():
        (OUT_DIR / name).write_bytes(data)
    shutil.copyfile(SAMPLE_OFFER_B_PATH, OUT_DIR / "03_campus_placement_offer.pdf")

    for path in sorted(OUT_DIR.iterdir()):
        if path.suffix != ".pdf":
            print(f"{path.name}: {path.stat().st_size} bytes")
            continue
        with pymupdf.open(path) as doc:
            if doc.needs_pass:
                print(f"{path.name}: password-protected")
                continue
            chars = sum(len(page.get_text("text")) for page in doc)
            print(f"{path.name}: {doc.page_count} pages, ~{chars} characters")


if __name__ == "__main__":
    main()
