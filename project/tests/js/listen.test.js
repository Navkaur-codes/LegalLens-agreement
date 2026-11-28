import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { LANGUAGES, MAX_KEY_POINTS, keyPoints, speechScript, translateRequest } from "../../static/js/listen-text.js";

const sample = JSON.parse(readFileSync(new URL("../../samples/sample_brief.json", import.meta.url), "utf8"));

test("keyPoints turns key terms into short 'Term: value' lines", () => {
  const points = keyPoints(sample);
  assert.equal(points.length, sample.overview.key_terms.length);
  assert.match(points[0], /^Role and start date: Software Engineer/);
});

test("keyPoints falls back to the explanation and caps the list", () => {
  const terms = Array.from({ length: 15 }, (_, i) => ({ term: `T${i}`, value: null, explanation: `E${i}` }));
  const points = keyPoints({ overview: { key_terms: terms } });
  assert.equal(points.length, MAX_KEY_POINTS);
  assert.equal(points[0], "T0: E0");
});

test("translateRequest sends only the summary and key points", () => {
  const body = translateRequest(sample, "hi");
  assert.deepEqual(Object.keys(body), ["language", "summary", "key_points"]);
  assert.equal(body.language, "hi");
  assert.ok(body.summary.length <= 2000, "fits the server limit");
});

test("speechScript reads summary, points, then disclaimer", () => {
  assert.equal(speechScript({ summary: "S", key_points: ["A", "B"], disclaimer: "D" }), "S\nA\nB\nD");
});

test("English and Hindi have labels (Punjabi was removed)", () => {
  assert.deepEqual(Object.keys(LANGUAGES), ["en", "hi"]);
});
