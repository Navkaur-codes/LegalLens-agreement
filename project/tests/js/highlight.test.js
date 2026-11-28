import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { findQuote, locateQuote, normalizeText } from "../../static/js/highlight.js";

const sample = JSON.parse(readFileSync(new URL("../../samples/sample_brief.json", import.meta.url), "utf8"));

test("normalizeText folds case, curly quotes, dashes and whitespace", () => {
  assert.equal(normalizeText("  The “Company” — shall\n PAY  "), 'the "company" - shall pay');
});

test("findQuote returns offsets in the original text across line breaks", () => {
  const text = "7. Service Bond\nIf the Employee resigns before completing 24 months, the Employee shall pay the\nCompany INR 1,50,000.";
  const match = findQuote(text, "the Employee shall pay the Company INR 1,50,000");
  assert.ok(match);
  assert.equal(text.slice(match.start, match.end), "the Employee shall pay the\nCompany INR 1,50,000");
});

test("findQuote ignores surrounding quote marks and ellipses, and handles curly quotes", () => {
  const text = "the “Company” may transfer the Employee";
  const match = findQuote(text, '"the "company" may transfer…"');
  assert.equal(text.slice(match.start, match.end), "the “Company” may transfer");
});

test("findQuote returns null when the quote is absent or empty", () => {
  assert.equal(findQuote("hello world", "goodbye"), null);
  assert.equal(findQuote("hello world", "  "), null);
  assert.equal(findQuote("", "hello"), null);
});

test("locateQuote tries the cited page first, then corrects the page", () => {
  const pages = ["page one text", "the notice period is 60 days"];
  assert.deepEqual(locateQuote(pages, { page: 1, quote: "notice period is 60 days" }), { page: 2, start: 4, end: 28 });
  assert.equal(locateQuote(pages, { page: 2, quote: "not here" }).start, -1);
  assert.equal(locateQuote([], { page: 1, quote: "x" }), null);
});

test("every quote in the committed sample brief can be highlighted in the sample PDF text", () => {
  const pages = readFileSync(new URL("./fixtures/sample_pages.json", import.meta.url), "utf8");
  const pageTexts = JSON.parse(pages);
  const sources = [
    ...sample.overview.key_terms,
    ...sample.responsibilities,
    ...sample.clauses_to_review,
    ...sample.action_plan.missing_or_unclear,
  ].map((item) => item.source);
  for (const source of sources) assert.ok(locateQuote(pageTexts, source).start >= 0, source.quote);
});
