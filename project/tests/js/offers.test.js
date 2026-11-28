import assert from "node:assert/strict";
import { test } from "node:test";

import {
  COMPARE_GROUP_LABELS,
  COMPONENT_KIND_LABELS,
  OFFER_KIND_LABELS,
  answerStatus,
  diffSummary,
  formatINR,
  groupRows,
  salaryBreakdown,
  salarySegments,
  salarySources,
} from "../../static/js/offers.js";

const estimate = {
  basis: "components",
  annual_ctc: 1360860,
  annual_employer_contributions: 100860,
  annual_variable_pay: 120000,
  annual_fixed_pay: 1140000,
  annual_employee_pf: 72000,
  annual_professional_tax: 2400,
  annual_income_tax: 0,
  monthly_in_hand: 88800,
};

test("formatINR uses Indian digit grouping and a dash for missing values", () => {
  assert.equal(formatINR(1360860), "₹13,60,860");
  assert.equal(formatINR(0), "₹0");
  assert.equal(formatINR(null), "—");
  assert.equal(formatINR(undefined), "—");
});

test("salaryBreakdown walks from CTC to in-hand and skips zero rows", () => {
  const rows = salaryBreakdown(estimate);
  assert.equal(rows[0].label, "Annual CTC");
  assert.ok(!rows.some((row) => row.label.startsWith("Income tax")), "zero tax row is hidden");
  const inHand = rows.at(-1);
  assert.equal(inHand.label, "In-hand per year");
  assert.equal(inHand.amount, 1140000 - 72000 - 2400);
  assert.equal(Math.round(inHand.amount / 12), estimate.monthly_in_hand); // matches the server's figure
});

test("salaryBreakdown is empty when there is nothing to break down", () => {
  assert.deepEqual(salaryBreakdown({ basis: "none" }), []);
  assert.deepEqual(salaryBreakdown({ basis: "stipend" }), []);
});

test("salarySources collects term, component and CTC sources", () => {
  const source = { verified: true };
  const report = { facts: { terms: { role: { source } }, components: [{ source }], stated_ctc: { source } } };
  assert.equal(salarySources(report).length, 3);
  assert.equal(salarySources({ facts: { terms: {}, components: [], stated_ctc: null } }).length, 0);
});

test("groupRows keeps server order and labels each group", () => {
  const rows = [
    { key: "employer", group: "offer" },
    { key: "annual_ctc", group: "money" },
    { key: "monthly_in_hand", group: "money" },
    { key: "role", group: "terms" },
  ];
  const groups = groupRows(rows);
  assert.deepEqual(
    groups.map((group) => [group.group, group.rows.length]),
    [["offer", 1], ["money", 2], ["terms", 1]],
  );
  assert.equal(groups[1].label, COMPARE_GROUP_LABELS.money);
});

test("answerStatus distinguishes verified, unverified and not-found answers", () => {
  assert.deepEqual(answerStatus({ found_in_document: true, grounded: true }), {
    verified: true,
    text: "Backed by a verified quote",
  });
  assert.equal(answerStatus({ found_in_document: true, grounded: false }).verified, false);
  assert.equal(answerStatus({ found_in_document: false, grounded: false }).text, "Not found in your document");
});

test("labels cover every value the server can send", () => {
  for (const kind of ["employment", "internship", "campus_placement", "other"]) assert.ok(OFFER_KIND_LABELS[kind]);
  const kinds = ["basic", "hra", "allowance", "other_fixed", "employer_pf", "gratuity", "insurance", "variable"];
  for (const kind of [...kinds, "one_time", "stipend", "other"]) assert.ok(COMPONENT_KIND_LABELS[kind], kind);
});

test("salarySegments splits the CTC into shares that add up to 100%", () => {
  const segments = salarySegments({ ...estimate, annual_income_tax: 50000 });
  assert.equal(segments[0].key, "inhand");
  assert.ok(!segments.some((s) => s.amount <= 0), "zero parts are left out");
  const total = segments.reduce((sum, s) => sum + s.amount, 0);
  assert.equal(total, estimate.annual_ctc);
  assert.ok(Math.abs(segments.reduce((sum, s) => sum + s.percent, 0) - 100) < 0.5);
});

test("salarySegments is empty without a CTC breakdown", () => {
  assert.deepEqual(salarySegments({ basis: "stipend", annual_ctc: null }), []);
  assert.deepEqual(salarySegments({ basis: "none", annual_ctc: null }), []);
});

test("diffSummary counts differing and matching rows", () => {
  assert.deepEqual(diffSummary([{ differs: true }, { differs: false }, { differs: true }]), { differ: 2, same: 1, total: 3 });
  assert.deepEqual(diffSummary([]), { differ: 0, same: 0, total: 0 });
});
