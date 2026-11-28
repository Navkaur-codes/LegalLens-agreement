/**
 * Pure helpers for the salary estimate, the comparison and chat answers. No DOM access, so they are unit-tested
 * in Node. The server does all the arithmetic; these only format and arrange what it returns.
 */

export const OFFER_KIND_LABELS = {
  employment: "Employment offer / agreement",
  internship: "Internship offer",
  campus_placement: "Campus placement offer",
  other: "Other",
};

export const COMPONENT_KIND_LABELS = {
  basic: "Basic salary",
  hra: "House rent allowance",
  allowance: "Allowance",
  other_fixed: "Other fixed pay",
  employer_pf: "Employer PF",
  gratuity: "Gratuity",
  insurance: "Insurance",
  variable: "Variable pay",
  one_time: "One-time payment",
  stipend: "Stipend",
  other: "Other",
};

export const PERIOD_LABELS = { annual: "per year", monthly: "per month", one_time: "one time" };

export const COMPARE_GROUP_LABELS = {
  offer: "The offer",
  money: "Pay (calculated by Python from verified amounts)",
  terms: "Key terms",
};

const INR = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

/** 1360860 → "₹13,60,860"; null/undefined → "—". */
export function formatINR(amount) {
  return amount === null || amount === undefined ? "—" : INR.format(amount);
}

/**
 * The steps from CTC to monthly in-hand, as rows for a breakdown table. `sign` is "+", "−" or "=".
 * Rows that are zero are left out, except the totals.
 */
export function salaryBreakdown(estimate) {
  if (estimate.basis === "none" || estimate.basis === "stipend") return [];
  const rows = [
    { label: "Annual CTC", amount: estimate.annual_ctc, sign: "" },
    { label: "Employer PF, gratuity and insurance (not paid monthly)", amount: estimate.annual_employer_contributions, sign: "−" },
    { label: "Variable pay (paid later, if earned)", amount: estimate.annual_variable_pay, sign: "−" },
    { label: "Fixed pay per year", amount: estimate.annual_fixed_pay, sign: "=", total: true },
    { label: "Your PF contribution", amount: estimate.annual_employee_pf, sign: "−" },
    { label: "Professional tax", amount: estimate.annual_professional_tax, sign: "−" },
    { label: "Income tax (estimated)", amount: estimate.annual_income_tax, sign: "−" },
  ];
  const inHandYear = estimate.annual_fixed_pay - estimate.annual_employee_pf - estimate.annual_professional_tax -
    estimate.annual_income_tax;
  rows.push({ label: "In-hand per year", amount: inHandYear, sign: "=", total: true });
  return rows.filter((row) => row.total || row.sign === "" || row.amount > 0);
}

/** Every source in a salary report, for the "sources verified" count. */
export function salarySources(report) {
  const facts = report.facts;
  return [
    ...Object.values(facts.terms).map((fact) => fact.source),
    ...facts.components.map((component) => component.source),
    ...(facts.stated_ctc ? [facts.stated_ctc.source] : []),
  ];
}

/** Rows grouped for the comparison table, in server order: [{ group, label, rows }]. */
export function groupRows(rows) {
  const groups = [];
  for (const row of rows) {
    let current = groups[groups.length - 1];
    if (!current || current.group !== row.group) {
      current = { group: row.group, label: COMPARE_GROUP_LABELS[row.group] ?? row.group, rows: [] };
      groups.push(current);
    }
    current.rows.push(row);
  }
  return groups;
}

/** Badge text for a chat answer. */
export function answerStatus(answer) {
  if (!answer.found_in_document) return { verified: false, text: "Not found in your document" };
  if (answer.grounded) return { verified: true, text: "Backed by a verified quote" };
  return { verified: false, text: "No verified quote: check the document yourself" };
}

/**
 * Where the annual CTC goes, for the salary chart: [{ key, label, amount, percent }], largest share first
 * after "in-hand". Empty when there is no breakdown to draw (stipend-only or no figures).
 */
export function salarySegments(estimate) {
  if (!estimate.annual_ctc || (estimate.basis !== "components" && estimate.basis !== "stated_ctc")) return [];
  const inHand =
    estimate.annual_fixed_pay - estimate.annual_employee_pf - estimate.annual_professional_tax - estimate.annual_income_tax;
  const parts = [
    { key: "inhand", label: "In-hand pay", amount: inHand },
    { key: "tax", label: "Income tax", amount: estimate.annual_income_tax },
    { key: "pf", label: "Your PF", amount: estimate.annual_employee_pf },
    { key: "pt", label: "Professional tax", amount: estimate.annual_professional_tax },
    { key: "employer", label: "Employer PF, gratuity, insurance", amount: estimate.annual_employer_contributions },
    { key: "variable", label: "Variable pay (if earned)", amount: estimate.annual_variable_pay },
  ];
  return parts
    .filter((part) => part.amount > 0)
    .map((part) => ({ ...part, percent: Math.round((part.amount / estimate.annual_ctc) * 1000) / 10 }));
}

/** How many comparison rows differ and how many match. */
export function diffSummary(rows) {
  const differ = rows.filter((row) => row.differs).length;
  return { differ, same: rows.length - differ, total: rows.length };
}
