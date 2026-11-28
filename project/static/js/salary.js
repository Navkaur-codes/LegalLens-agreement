/**
 * In-hand Salary tab: the Python-calculated estimate, its step-by-step breakdown, the verified pay components,
 * and every assumption. Loaded on demand the first time the tab is opened.
 */

import { $, el, emptyMessage } from "./dom.js";
import { COMPONENT_KIND_LABELS, PERIOD_LABELS, formatINR, salaryBreakdown, salarySegments } from "./offers.js";
import { sourceBlock } from "./source.js";

function headline(estimate) {
  const card = el("div", "card salary-headline");
  if (estimate.basis === "none") {
    card.append(el("p", "finding-label", "Estimated monthly in-hand"), el("p", "salary-figure muted", "Not available"));
    return card;
  }
  const isStipend = estimate.basis === "stipend";
  card.append(
    el("p", "finding-label", isStipend ? "Monthly stipend" : "Estimated monthly in-hand"),
    el("p", "salary-figure", formatINR(estimate.monthly_in_hand)),
  );
  const facts = el("dl", "facts");
  const items = isStipend
    ? [["Per year", formatINR(estimate.monthly_stipend * 12)]]
    : [
        ["Monthly gross", formatINR(estimate.monthly_gross)],
        ["Annual CTC", formatINR(estimate.annual_ctc)],
      ];
  if (!isStipend && estimate.monthly_stipend) items.push(["Internship stipend", `${formatINR(estimate.monthly_stipend)} / month`]);
  if (estimate.one_time_pay) items.push(["One-time payments", formatINR(estimate.one_time_pay)]);
  for (const [label, value] of items) {
    const item = el("div");
    item.append(el("dt", null, label), el("dd", null, value));
    facts.append(item);
  }
  card.append(facts);
  return card;
}

/** A stacked bar of where the annual CTC goes. Widths are set through the CSSOM, which the CSP allows. */
function chart(estimate) {
  const segments = salarySegments(estimate);
  if (!segments.length) return null;
  const card = el("div", "card salary-chart");
  card.append(el("h3", "plan-title", "Where your CTC goes (per year)"));
  const bar = el("div", "ctc-bar");
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", segments.map((s) => `${s.label} ${s.percent}%`).join(", "));
  const legend = el("ul", "ctc-legend");
  for (const segment of segments) {
    const part = el("span", `ctc-part seg-${segment.key}`);
    part.style.width = `${segment.percent}%`;
    part.title = `${segment.label}: ${formatINR(segment.amount)} (${segment.percent}%)`;
    bar.append(part);
    const item = el("li");
    item.append(
      el("span", `ctc-swatch seg-${segment.key}`),
      el("span", "ctc-label", segment.label),
      el("span", "ctc-amount", `${formatINR(segment.amount)} · ${segment.percent}%`),
    );
    legend.append(item);
  }
  card.append(bar, legend);
  return card;
}

function breakdown(estimate) {
  const rows = salaryBreakdown(estimate);
  if (!rows.length) return null;
  const table = el("table", "breakdown");
  table.append(el("caption", "plan-title", "How the estimate is calculated"));
  const body = el("tbody");
  for (const row of rows) {
    const tr = el("tr", row.total ? "is-total" : null);
    tr.append(el("th", null, `${row.sign ? `${row.sign} ` : ""}${row.label}`), el("td", null, formatINR(row.amount)));
    tr.firstChild.scope = "row";
    body.append(tr);
  }
  const monthly = el("tr", "is-total is-final");
  monthly.append(el("th", null, "÷ 12 = In-hand per month"), el("td", null, formatINR(estimate.monthly_in_hand)));
  monthly.firstChild.scope = "row";
  body.append(monthly);
  table.append(body);
  const card = el("div", "card");
  card.append(table, el("p", "aside-note", estimate.tax_rules));
  return card;
}

function amountBadge(item) {
  return el(
    "span",
    `badge ${item.amount_verified ? "badge-verified" : "badge-unverified"}`,
    item.amount_verified ? "✓ Amount found in quote" : "⚠ Amount not used",
  );
}

function componentCard(item, title, kindLabel) {
  const card = el("article", "card finding accent-clause");
  const head = el("div", "finding-head");
  head.append(el("h3", "card-title", title), el("span", "tag tag-topic", kindLabel));
  card.append(head, el("p", "finding-value", `${formatINR(item.amount)} ${PERIOD_LABELS[item.period] ?? ""}`));
  const check = el("p", "amount-check");
  check.append(amountBadge(item));
  card.append(check, sourceBlock(item.source));
  return card;
}

function components(facts) {
  const wrap = el("div");
  wrap.append(el("h3", "section-title", "Pay figures read from your document"));
  const grid = el("div", "card-grid");
  if (facts.stated_ctc) grid.append(componentCard(facts.stated_ctc, "Stated CTC", "Total"));
  for (const item of facts.components) {
    grid.append(componentCard(item, item.name, COMPONENT_KIND_LABELS[item.kind] ?? item.kind));
  }
  if (!grid.children.length) grid.append(emptyMessage("No salary figures were found in the document."));
  wrap.append(grid);
  return wrap;
}

function noteList(title, items) {
  const section = el("section", "card plan-section");
  section.append(el("h3", "plan-title", title));
  const list = el("ul", "note-list");
  for (const item of items) list.append(el("li", null, item));
  section.append(list);
  return section;
}

export function renderSalary(report) {
  const root = $("salary-content");
  root.replaceChildren(); // the demo / mock-mode banners above the tabs already cover this tab
  root.append(headline(report.estimate));
  const graph = chart(report.estimate);
  if (graph) root.append(graph);
  const table = breakdown(report.estimate);
  if (table) root.append(table);

  const notes = el("div", "plan-grid salary-notes");
  notes.append(noteList("Assumptions", report.estimate.assumptions));
  if (report.estimate.not_used.length) notes.append(noteList("Not used in the estimate", report.estimate.not_used));
  root.append(notes, components(report.facts));
  root.append(el("p", "aside-note", report.salary_note));
}

export function clearSalary() {
  $("salary-content").replaceChildren();
  $("salary-status").textContent = "";
  $("salary-error").hidden = true;
}
