"""Generate the two FICTIONAL sample documents used for demos and tests:

* samples/sample_agreement.pdf     - an Indian employment agreement
* samples/sample_campus_offer.pdf  - a campus placement offer (with a pre-joining internship)

Run from the project root:  python -m scripts.make_sample_pdf
"""

import html
import io

import pymupdf

from app.config import SAMPLE_OFFER_B_PATH, SAMPLE_PDF_PATH

FICTIONAL_LABEL = "FICTIONAL DEMONSTRATION DOCUMENT - NOT A REAL AGREEMENT"

TITLE = "Employment Agreement"
INTRO = (
    "This Employment Agreement is made on 10 June 2026 between Example Technologies Private Limited, "
    'a fictional company with its office in Bengaluru, Karnataka (the "Company"), and A. Sample '
    '(the "Employee"). All names and details in this document are invented for demonstration purposes.'
)

CLAUSES = [
    (
        "1. Position and Start Date",
        "The Employee is appointed as Software Engineer in the Product Engineering team. "
        "The Employee shall join the Company on 1 July 2026 at the Bengaluru office.",
    ),
    (
        "2. Compensation",
        "The Employee shall receive a total cost to company of INR 9,00,000 per annum, payable monthly "
        "after applicable deductions. The detailed salary structure is set out in Annexure A. "
        "Any performance bonus is at the sole discretion of the Company.",
    ),
    (
        "3. Probation",
        "The Employee shall be on probation for a period of six months from the date of joining. "
        "The Company may extend the probation period by up to three months at its discretion. "
        "During probation, either party may terminate this Agreement by giving 15 days written notice.",
    ),
    (
        "4. Working Hours and Location",
        "The normal working hours are nine hours per day, including a one hour break, five days a week. "
        "The Employee may be required to work additional hours when business needs require. "
        "The Company may transfer the Employee to any of its offices or client locations in India.",
    ),
    (
        "5. Leave",
        "The Employee is entitled to 18 days of paid leave per calendar year, credited on a pro-rata basis. "
        "Unused leave may be carried forward up to a maximum of 30 days.",
    ),
    (
        "6. Joining Formalities",
        "The Employee shall submit copies of educational certificates, previous employment relieving letters "
        "and identity documents within 7 days of joining. "
        "The appointment is subject to satisfactory background verification.",
    ),
    (
        "7. Service Bond",
        "The Employee agrees to serve the Company for a minimum period of 24 months from the date of joining. "
        "If the Employee resigns before completing 24 months, the Employee shall pay the Company "
        "INR 1,50,000 towards training costs, reduced proportionately for the months already served.",
    ),
    (
        "8. Notice Period and Resignation",
        "After confirmation, either party may terminate this Agreement by giving 60 days written notice. "
        "The Company may, at its sole discretion, accept payment of basic salary in lieu of the notice period. "
        "The Company may terminate this Agreement without notice in case of misconduct.",
    ),
    (
        "9. Confidentiality",
        "The Employee shall keep all confidential information of the Company and its clients strictly confidential "
        "during employment and for a period of three years after leaving the Company.",
    ),
    (
        "10. Intellectual Property",
        "All inventions, software, designs and other work created by the Employee during the period of employment, "
        "whether or not during working hours, shall belong exclusively to the Company.",
    ),
    (
        "11. Other Employment",
        "The Employee shall not take up any other employment, business or paid work, including part-time "
        "or freelance work, without the prior written consent of the Company.",
    ),
    (
        "12. Non-Compete and Non-Solicitation",
        "For a period of 12 months after leaving the Company, the Employee shall not join or work for any "
        "competitor of the Company in India. For the same period, the Employee shall not solicit any employee "
        "or client of the Company.",
    ),
    (
        "13. Return of Property and Final Settlement",
        "On the last working day, the Employee shall return the laptop, access card and all other Company property. "
        "The full and final settlement shall be processed within 45 days of the last working day.",
    ),
    (
        "14. Governing Law",
        "This Agreement is governed by the laws of India. The courts at Bengaluru shall have exclusive jurisdiction.",
    ),
    (
        "15. Acceptance",
        "Please sign and return a copy of this Agreement within 5 days of the date of this Agreement "
        "to confirm your acceptance.",
    ),
]

SIGNATURES = (
    "<h2>Signatures</h2><p>For Example Technologies Private Limited: ____________</p>"
    "<p>Employee (A. Sample): ____________</p>"
)

# ---------- Second sample: campus placement offer ----------

CAMPUS_TITLE = "Campus Placement Offer Letter"
CAMPUS_INTRO = (
    "Date: 20 November 2026. This Campus Placement Offer is made by Sample Softworks Private Limited, a fictional "
    'company with its office in Mohali, Punjab (the "Company"), to B. Student (the "Candidate"), a final-year '
    "B.Tech student selected through the campus placement drive. All names and details in this document are "
    "invented for demonstration purposes."
)

CAMPUS_CLAUSES = [
    (
        "1. Position and Joining",
        "The Candidate is offered the position of Graduate Engineer Trainee in the Cloud Services team. "
        "The expected date of joining is 2 August 2027 at the Mohali office. "
        "This offer is subject to the Candidate completing the degree with no pending backlogs.",
    ),
    (
        "2. Pre-Joining Internship",
        "The Candidate may join a pre-joining internship from 1 February 2027 for a duration of six months. "
        "During the internship the Candidate shall receive a stipend of INR 25,000 per month.",
    ),
    (
        "3. Compensation",
        "On joining as a full-time employee, the Candidate shall receive a total cost to company of "
        "INR 13,60,860 per annum. The salary breakdown is given in Annexure A.",
    ),
    (
        "4. Training and Probation",
        "The Candidate shall undergo a training period of three months followed by a probation period of "
        "six months from the date of joining.",
    ),
    (
        "5. Training Commitment",
        "The Candidate agrees to serve the Company for at least 12 months after completing training. "
        "If the Candidate leaves earlier, the Candidate shall pay the Company INR 75,000 towards training costs.",
    ),
    (
        "6. Notice Period",
        "During probation, either party may end the employment by giving 30 days written notice. "
        "After confirmation, the notice period is 90 days.",
    ),
    (
        "7. Working Hours and Location",
        "The normal working hours are eight hours per day, five days a week. "
        "The Candidate may be required to work in rotational shifts. "
        "The Company may transfer the Candidate to any of its offices in India based on business needs.",
    ),
    (
        "8. Leave",
        "The Candidate is entitled to 21 days of paid leave per calendar year after confirmation.",
    ),
    (
        "9. Acceptance",
        "Please confirm acceptance of this offer on the campus placement portal within 7 days of the date of "
        "this letter.",
    ),
]

CAMPUS_ANNEXURE = [
    "Basic Salary: INR 6,00,000 per annum",
    "House Rent Allowance: INR 3,00,000 per annum",
    "Special Allowance: INR 2,40,000 per annum",
    "Employer Contribution to Provident Fund: INR 72,000 per annum",
    "Gratuity: INR 28,860 per annum",
    "Performance Linked Variable Pay (at 100% target): INR 1,20,000 per annum",
    "Total Cost to Company: INR 13,60,860 per annum",
    "One-time Joining Bonus: INR 50,000, payable with the first salary and recoverable if the Candidate "
    "leaves within 12 months.",
]

CAMPUS_SIGNATURES = (
    "<h2>Signatures</h2><p>For Sample Softworks Private Limited: ____________</p>"
    "<p>Candidate (B. Student): ____________</p>"
)

CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.45; }
h1 { font-size: 16pt; text-align: center; margin-bottom: 6pt; }
h2 { font-size: 11.5pt; margin-top: 10pt; margin-bottom: 2pt; }
p { margin-top: 0; margin-bottom: 4pt; text-align: left; }
"""


def build_html(
    title: str = TITLE,
    intro: str = INTRO,
    clauses: list[tuple[str, str]] = CLAUSES,
    annexure: list[str] | None = None,
    signatures: str = SIGNATURES,
) -> str:
    parts = [f"<h1>{html.escape(title)}</h1>", f"<p>{html.escape(intro)}</p>"]
    for heading, text in clauses:
        parts.append(f"<h2>{html.escape(heading)}</h2><p>{html.escape(text)}</p>")
    if annexure:
        parts.append("<h2>Annexure A - Salary Structure</h2>")
        parts.extend(f"<p>{html.escape(line)}</p>" for line in annexure)
    parts.append(signatures)
    return "".join(parts)


def build_campus_html() -> str:
    return build_html(CAMPUS_TITLE, CAMPUS_INTRO, CAMPUS_CLAUSES, CAMPUS_ANNEXURE, CAMPUS_SIGNATURES)


def render_pdf(document_html: str | None = None) -> bytes:
    """Lay out a document with pymupdf.Story, then stamp the fictional label on every page."""
    story = pymupdf.Story(html=document_html or build_html(), user_css=CSS)
    mediabox = pymupdf.paper_rect("a4")
    content_area = mediabox + (60, 72, -60, -72)
    raw = io.BytesIO()
    writer = pymupdf.DocumentWriter(raw)
    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(content_area)
        story.draw(device)
        writer.end_page()
    writer.close()

    with pymupdf.open(stream=raw.getvalue(), filetype="pdf") as doc:
        for number, page in enumerate(doc, start=1):
            page.insert_text((60, 40), FICTIONAL_LABEL, fontsize=8.5, fontname="hebo", color=(0.6, 0.1, 0.1))
            footer = f"{FICTIONAL_LABEL}  |  Page {number} of {doc.page_count}"
            page.insert_text((60, mediabox.height - 36), footer, fontsize=8, fontname="helv", color=(0.4, 0.4, 0.4))
        return doc.tobytes(garbage=3, deflate=True)


def main() -> None:
    SAMPLE_PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    for path, document_html in ((SAMPLE_PDF_PATH, build_html()), (SAMPLE_OFFER_B_PATH, build_campus_html())):
        path.write_bytes(render_pdf(document_html))
        with pymupdf.open(path) as doc:
            chars = sum(len(page.get_text("text")) for page in doc)
            print(f"Wrote {path} ({doc.page_count} pages, ~{chars} characters)")


if __name__ == "__main__":
    main()
