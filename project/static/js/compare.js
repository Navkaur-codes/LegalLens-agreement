/**
 * Compare view: pick two PDFs (or the fictional samples) and show them side by side.
 * The server builds the rows; this only renders them. No "better/worse" verdicts.
 */

import { postForm } from "./api.js";
import { sourceLocation } from "./brief.js";
import { $, el } from "./dom.js";
import { diffSummary, groupRows } from "./offers.js";
import { toast } from "./toast.js";

const files = { a: null, b: null };

function showError(message) {
  $("compare-error").textContent = message;
  $("compare-error").hidden = !message;
}

function pickFile(slot, file) {
  showError("");
  files[slot] = null;
  if (file) {
    const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
    if (isPdf) files[slot] = file;
    else showError("Please choose PDF files.");
  }
  $("compare-btn").disabled = !(files.a && files.b);
}

function cell(data) {
  const td = el("td");
  if (!data.value) {
    td.append(el("span", "empty", "Not stated"));
    return td;
  }
  td.append(el("span", "cell-value", data.value));
  if (data.source) {
    const meta = el("span", "cell-source");
    const verified = data.source.verified;
    meta.append(el("span", `badge ${verified ? "badge-verified" : "badge-unverified"}`, verified ? "✓ Verified" : "⚠ Not verified"));
    const location = sourceLocation(data.source);
    if (location) meta.append(el("span", "source-location", location));
    td.append(meta);
    if (data.source.quote) td.append(el("q", "cell-quote", data.source.quote));
  }
  return td;
}

function renderComparison(result) {
  const a = result.offer_a;
  const b = result.offer_b;
  $("compare-meta").textContent = `${a.document.filename}  vs  ${b.document.filename}`;
  $("compare-head-a").textContent = a.document.filename;
  $("compare-head-b").textContent = b.document.filename;
  $("compare-demo-banner").hidden = !result.is_demo;
  $("compare-mock-banner").hidden = result.is_demo || !result.is_mock;
  $("compare-note").textContent = result.compare_note;
  const { differ, same, total } = diffSummary(result.rows);
  const summary = $("compare-summary");
  summary.replaceChildren(
    el("span", "diff-chip diff-chip-differ", `${differ} of ${total} differ`),
    el("span", "diff-chip diff-chip-same", `${same} the same`),
  );
  $("compare-verification").textContent = result.verification_note;

  const body = $("compare-rows");
  body.replaceChildren();
  for (const group of groupRows(result.rows)) {
    const head = el("tr", "group-row");
    const th = el("th", null, group.label);
    th.colSpan = 3;
    th.scope = "colgroup";
    head.append(th);
    body.append(head);
    for (const row of group.rows) {
      const tr = el("tr", row.differs ? "differs" : "same");
      const label = el("th", null, row.label);
      label.scope = "row";
      label.append(row.differs ? el("span", "tag differ-tag", "Differs") : el("span", "tag same-tag", "Same"));
      tr.append(label, cell(row.a), cell(row.b));
      body.append(tr);
    }
  }
  for (const [id, report] of [["compare-assume-a", a], ["compare-assume-b", b]]) {
    const list = $(id);
    list.replaceChildren();
    for (const note of [...report.estimate.assumptions, ...report.estimate.not_used]) list.append(el("li", null, note));
  }
  $("compare-results").hidden = false;
  $("compare-print").hidden = false;
}

async function requestComparison(url, body) {
  showError("");
  $("compare-results").hidden = true;
  $("compare-loading").hidden = false;
  $("compare-btn").disabled = true;
  $("compare-sample-btn").disabled = true;
  try {
    renderComparison(await postForm(url, body));
    toast("Comparison ready");
    $("compare-results").scrollIntoView({ block: "start", behavior: "smooth" });
  } catch (error) {
    showError(error.message);
  } finally {
    $("compare-loading").hidden = true;
    $("compare-btn").disabled = !(files.a && files.b);
    $("compare-sample-btn").disabled = false;
  }
}

export function setupCompare() {
  $("compare-a").addEventListener("change", (event) => pickFile("a", event.target.files[0]));
  $("compare-b").addEventListener("change", (event) => pickFile("b", event.target.files[0]));
  $("compare-form").addEventListener("submit", (event) => {
    event.preventDefault();
    if (!files.a || !files.b) return;
    const body = new FormData();
    body.append("file_a", files.a);
    body.append("file_b", files.b);
    requestComparison("/api/compare", body);
  });
  $("compare-sample-btn").addEventListener("click", () => requestComparison("/api/compare/sample"));
  $("compare-print").addEventListener("click", () => window.print());
}
