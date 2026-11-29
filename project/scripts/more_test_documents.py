"""More FICTIONAL test documents (10-16), each aimed at a case the first set does not cover.

Used by scripts/make_test_documents.py. All companies, people and figures are invented.
"""

from scripts.make_sample_pdf import build_html

NOTE = "All names and details in this document are invented for testing purposes."


def _sign(company: str, person: str, role: str = "Employee") -> str:
    return f"<h2>Signatures</h2><p>For {company}: ____________</p><p>{role} ({person}): ____________</p>"


# 10: salary stated PER MONTH, ESOPs (not cash), joining bonus with claw-back, relocation.
STARTUP_MONTHLY = build_html(
    "Offer Letter",
    "Date: 3 December 2026. Brightloop Labs Private Limited, a fictional start-up with its office in Bengaluru, "
    f'Karnataka (the "Company"), is pleased to offer employment to H. Mehta (the "Employee"). {NOTE}',
    [
        (
            "1. Role",
            "The Employee is offered the role of Product Designer in the Design team, reporting to the Head of "
            "Design. The date of joining is 4 January 2027.",
        ),
        ("2. Monthly Salary", "The salary is paid monthly. The salary structure is set out in Annexure A."),
        (
            "3. Employee Stock Options",
            "The Employee will be granted 2,000 stock options under the Company ESOP Plan. "
            "The options vest over four years with a one-year cliff. Stock options are not "
            "part of the monthly salary and have no guaranteed value.",
        ),
        (
            "4. Joining Bonus",
            "The Employee shall receive a one-time joining bonus of INR 1,00,000 with the first "
            "salary. If the Employee resigns within 12 months of joining, the full joining bonus "
            "shall be repaid to the Company.",
        ),
        ("5. Relocation", "The Company shall reimburse relocation expenses up to INR 30,000 against bills."),
        (
            "6. Working Arrangement",
            "The Employee shall work from the Bengaluru office five days a week. Normal "
            "working hours are 10 AM to 7 PM.",
        ),
        (
            "7. Notice Period",
            "Either party may end the employment by giving 60 days written notice. The Company may "
            "place the Employee on garden leave during the notice period.",
        ),
        (
            "8. Non-Solicitation",
            "For 12 months after leaving, the Employee shall not solicit any employee or customer of the Company.",
        ),
        ("9. Leave", "The Employee is entitled to 20 days of paid leave and 10 public holidays per year."),
        ("10. Acceptance", "Please accept this offer by signing and returning it within 4 days."),
    ],
    [
        "Basic Salary: INR 55,000 per month",
        "House Rent Allowance: INR 27,500 per month",
        "Special Allowance: INR 22,500 per month",
        "Employer Contribution to Provident Fund: INR 6,600 per month",
    ],
    _sign("Brightloop Labs Private Limited", "H. Mehta"),
)

# 11: summer internship with a refundable security deposit paid BY the intern and a conditional PPO.
SUMMER_INTERNSHIP = build_html(
    "Summer Internship Offer",
    "Date: 15 March 2027. Northstar Fintech Private Limited, a fictional company with its office in Gurugram, "
    f'Haryana (the "Company"), offers a summer internship to J. Kaur (the "Intern"). {NOTE}',
    [
        (
            "1. Internship",
            "The Intern is offered a Data Science Intern position for three months, from 1 June 2027 "
            "to 31 August 2027, at the Gurugram office.",
        ),
        ("2. Stipend", "The Intern shall receive a stipend of INR 15,000 per month."),
        (
            "3. Security Deposit",
            "The Intern shall pay a refundable security deposit of INR 10,000 before joining. "
            "The deposit will be refunded after the internship, after deducting any dues.",
        ),
        (
            "4. Attendance",
            "The Intern must maintain at least 90 percent attendance. Leave taken during the internship is unpaid.",
        ),
        (
            "5. Pre-Placement Offer",
            "A pre-placement offer may be made to interns rated 'Exceeds Expectations' in "
            "the final review. The decision is at the sole discretion of the Company.",
        ),
        (
            "6. Confidentiality",
            "The Intern shall sign a non-disclosure agreement on the first day and keep all "
            "client data confidential during and after the internship.",
        ),
        (
            "7. Termination",
            "The Company may end the internship immediately in case of misconduct or a breach of "
            "confidentiality. The Intern may leave by giving 7 days notice.",
        ),
        ("8. Acceptance", "Please confirm acceptance within 7 days of the date of this letter."),
    ],
    None,
    _sign("Northstar Fintech Private Limited", "J. Kaur", "Intern"),
)

# 12: campus Letter of Intent with "LPA" and "lakh" amounts, and a joining date that is not stated.
LETTER_OF_INTENT = build_html(
    "Letter of Intent",
    "Date: 10 October 2026. Ridgeway Consulting Services Limited, a fictional company with its office in Pune, "
    'Maharashtra (the "Company"), is pleased to share this Letter of Intent with K. Verma (the "Candidate"), '
    f"selected in the campus recruitment drive. {NOTE}",
    [
        (
            "1. Nature of this Letter",
            "This Letter of Intent is not an offer of employment. A formal offer letter "
            "will be issued after successful background verification.",
        ),
        (
            "2. Position and Compensation",
            "The Candidate is selected for the position of Associate Analyst with a total compensation of INR 4.5 LPA.",
        ),
        ("3. Joining", "The date of joining and the work location will be communicated later."),
        (
            "4. Training",
            "The Candidate shall undergo training for four months at the Company training centre in "
            "Mysuru and shall receive a stipend of INR 15,000 per month during training.",
        ),
        (
            "5. Service Agreement",
            "The Candidate shall sign a service agreement to serve the Company for two years "
            "after training. If the Candidate leaves earlier, the Candidate shall pay INR 1 "
            "lakh to the Company.",
        ),
        (
            "6. Eligibility",
            "The Candidate must pass all semesters with at least 60 percent marks and have no "
            "pending backlogs at the time of joining.",
        ),
        ("7. Acceptance", "Please accept this Letter of Intent on the placement portal within 3 days."),
    ],
    None,
    _sign("Ridgeway Consulting Services Limited", "K. Verma", "Candidate"),
)

# 13: BPO appointment with "₹" amounts per month, night shifts, attendance-linked incentive, notice recovery.
BPO_NIGHT_SHIFT = build_html(
    "Appointment Letter",
    "Date: 20 November 2026. Clearline Support Services Private Limited, a fictional company with its office in "
    f'Mohali, Punjab (the "Company"), appoints L. Sharma (the "Employee"). {NOTE}',
    [
        (
            "1. Appointment",
            "The Employee is appointed as Customer Support Associate (International Voice Process) "
            "with effect from 7 December 2026.",
        ),
        (
            "2. Salary",
            "The Employee shall receive a fixed monthly salary of ₹22,000 per month, subject to "
            "applicable deductions including Provident Fund and ESI.",
        ),
        (
            "3. Night Shift Allowance",
            "A night shift allowance of ₹2,000 per month is paid for months worked in night shifts.",
        ),
        (
            "4. Incentive",
            "An attendance and performance linked incentive of up to ₹3,000 per month may be paid. "
            "The incentive is variable and is not guaranteed.",
        ),
        (
            "5. Shifts and Transport",
            "The Employee shall work in rotational shifts, including night shifts, with "
            "two rotational weekly offs. Cab facility is provided for night shifts.",
        ),
        ("6. Probation", "The Employee shall be on probation for six months."),
        (
            "7. Notice Period",
            "The notice period is 30 days. If the Employee leaves without serving the full notice "
            "period, salary for the shortfall shall be deducted from the final settlement.",
        ),
        ("8. Conduct", "Personal mobile phones are not allowed on the production floor."),
        ("9. Acceptance", "Please sign and return a copy of this letter on the date of joining."),
    ],
    None,
    _sign("Clearline Support Services Private Limited", "L. Sharma"),
)

# 14: senior offer with a large CTC: income tax in the 30% slab.
SENIOR_HIGH_TAX = build_html(
    "Offer of Employment",
    "Date: 25 November 2026. Vantage Cloud Technologies Private Limited, a fictional company with its office in "
    f'Hyderabad, Telangana (the "Company"), offers employment to M. Iyer (the "Employee"). {NOTE}',
    [
        (
            "1. Position",
            "The Employee is offered the position of Senior Software Engineer in the Platform team. "
            "The date of joining is 1 February 2027 at the Hyderabad office.",
        ),
        (
            "2. Compensation",
            "The Employee shall receive a total cost to company of INR 42,00,000 per annum. The "
            "salary structure is given in Annexure A.",
        ),
        ("3. Probation", "There is no probation period for this position."),
        ("4. Notice Period", "Either party may end the employment by giving 90 days written notice."),
        (
            "5. Non-Compete",
            "For six months after leaving, the Employee shall not join a direct competitor named in "
            "the competitor list shared at joining.",
        ),
        (
            "6. Intellectual Property",
            "All work created by the Employee in the course of employment shall belong to the Company.",
        ),
        ("7. Leave", "The Employee is entitled to 24 days of paid leave per year."),
        ("8. Acceptance", "Please sign and return this offer within 7 days."),
    ],
    [
        "Basic Salary: INR 16,80,000 per annum",
        "House Rent Allowance: INR 8,40,000 per annum",
        "Special Allowance: INR 10,50,000 per annum",
        "Employer Contribution to Provident Fund: INR 2,01,600 per annum",
        "Gratuity: INR 80,808 per annum",
        "Group Health Insurance: INR 47,592 per annum",
        "Annual Performance Bonus (at target): INR 3,00,000 per annum",
        "Total Cost to Company: INR 42,00,000 per annum",
    ],
    _sign("Vantage Cloud Technologies Private Limited", "M. Iyer"),
)

# 15: a business NDA between two companies: not an employment document, should be declined (live mode).
BUSINESS_NDA = build_html(
    "Mutual Non-Disclosure Agreement",
    "This Mutual Non-Disclosure Agreement is made on 2 November 2026 between Orbit Retail Private Limited and "
    f"Kestrel Analytics LLP, both fictional companies, for discussing a possible business partnership. {NOTE}",
    [
        (
            "1. Purpose",
            "The parties wish to share confidential business information to evaluate a possible "
            "data analytics partnership.",
        ),
        (
            "2. Confidential Information",
            "Confidential information includes customer data, pricing, business plans "
            "and technical information shared by either party.",
        ),
        (
            "3. Obligations",
            "Each party shall use the other party's confidential information only for the purpose "
            "and shall not disclose it to any third party.",
        ),
        ("4. Term", "This agreement remains in force for two years from the date above."),
        ("5. Governing Law", "This agreement is governed by the laws of India."),
    ],
    None,
    "<h2>Signatures</h2><p>For Orbit Retail Private Limited: ____________</p>"
    "<p>For Kestrel Analytics LLP: ____________</p>",
)

# 16: a long employment agreement close to the page and character limits (chunking and retrieval on long text).
_POLICIES = [
    (
        "Attendance and Working Hours",
        "The Employee shall record attendance in the Company system every working "
        "day. Normal working hours are nine hours per day including a lunch break of forty-five minutes.",
    ),
    (
        "Leave Policy",
        "The Employee is entitled to 12 days of casual leave and 12 days of earned leave per calendar "
        "year. Earned leave may be carried forward up to 45 days. Casual leave lapses at the end of the year.",
    ),
    (
        "Travel Policy",
        "Official travel must be approved in advance by the reporting manager. Travel expenses are "
        "reimbursed within 30 days of submitting the expense claim with original bills.",
    ),
    (
        "Code of Conduct",
        "The Employee shall follow the Company code of conduct, including the policies on "
        "harassment, conflicts of interest and acceptable use of Company equipment.",
    ),
    (
        "Information Security",
        "The Employee shall use only Company-approved devices for client work, shall not "
        "copy client data to personal devices, and shall report any security incident within 24 hours.",
    ),
    (
        "Performance Review",
        "Performance is reviewed twice a year. Salary revisions, if any, are effective from 1 "
        "April and depend on individual and Company performance.",
    ),
    (
        "Transfer",
        "The Company may transfer the Employee to any office, client site or group company in India "
        "after giving 30 days notice.",
    ),
    (
        "Termination",
        "Either party may terminate the employment by giving 60 days written notice. The Company may "
        "terminate the employment without notice in case of proven misconduct.",
    ),
    (
        "Full and Final Settlement",
        "The full and final settlement shall be processed within 45 days of the last "
        "working day, after the return of all Company property.",
    ),
]
LONG_AGREEMENT = build_html(
    "Employment Agreement and Policy Handbook",
    "This Employment Agreement is made on 1 December 2026 between Meridian Infotech Private Limited, a fictional "
    f'company with its office in Noida, Uttar Pradesh (the "Company"), and N. Gupta (the "Employee"). {NOTE}',
    [
        ("1. Position", "The Employee is appointed as Quality Analyst. The date of joining is 2 January 2027."),
        ("2. Compensation", "The Employee shall receive a total cost to company of INR 7,20,000 per annum."),
        ("3. Probation", "The Employee shall be on probation for six months from the date of joining."),
        (
            "4. Service Bond",
            "The Employee agrees to serve the Company for at least 18 months. If the Employee "
            "resigns earlier, the Employee shall pay INR 80,000 towards training costs.",
        ),
    ]
    + [
        (f"{number}. {title} (Part {part})", f"{text} This clause applies to all employees of the Company.")
        for part in (1, 2, 3, 4, 5, 6)
        for number, (title, text) in enumerate(_POLICIES, start=5)
    ],
    None,
    _sign("Meridian Infotech Private Limited", "N. Gupta"),
)

MORE_DOCUMENTS = {
    "10_startup_offer_monthly_esop.pdf": STARTUP_MONTHLY,
    "11_summer_internship_deposit_ppo.pdf": SUMMER_INTERNSHIP,
    "12_campus_letter_of_intent_lpa.pdf": LETTER_OF_INTENT,
    "13_bpo_appointment_night_shift.pdf": BPO_NIGHT_SHIFT,
    "14_senior_offer_high_tax.pdf": SENIOR_HIGH_TAX,
    "15_not_employment_business_nda.pdf": BUSINESS_NDA,
    "16_long_agreement_near_limits.pdf": LONG_AGREEMENT,
}
