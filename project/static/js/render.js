/**
 * Renders a brief into the results view: meta, banners, Overview, Responsibilities, Clauses and the summary panel.
 */

import { renderActionPlan } from "./action-plan.js";
import {
  CATEGORY_LABELS,
  TOPIC_LABELS,
  documentLabel,
  noticeValue,
  pointsToClarify,
  verificationStats,
} from "./brief.js";
import { $, el, emptyMessage } from "./dom.js";
import { setEvidencePages } from "./evidence.js";
import { OFFER_KIND_LABELS } from "./offers.js";
import { sourceBlock } from "./source.js";
import { selectTab } from "./tabs.js";

function renderOverview(overview) {
  const root = $("overview-content");
  root.replaceChildren();

  const summaryCard = el("div", "card summary-card");
  summaryCard.append(el("h3", "card-title", "Summary"), el("p", "summary", overview.summary));

  const facts = el("dl", "facts");
  for (const [label, value] of [
    ["Offer type", OFFER_KIND_LABELS[overview.offer_kind ?? "employment"]],
    ["Document type", overview.document_type],
    ["Employer", overview.employer],
    ["Employee", overview.employee],
  ]) {
    const fact = el("div");
    fact.append(el("dt", null, label), el("dd", null, value || "Not stated"));
    facts.append(fact);
  }
  summaryCard.append(facts);
  root.append(summaryCard, el("h3", "section-title", "Key terms"));

  if (!overview.key_terms.length) {
    root.append(emptyMessage("No key terms were identified in the document."));
    return;
  }
  const grid = el("div", "card-grid");
  for (const term of overview.key_terms) {
    const card = el("article", "card finding key-term");
    card.append(el("p", "finding-label", term.term));
    if (term.value) card.append(el("p", "finding-value", term.value));
    card.append(el("p", null, term.explanation), sourceBlock(term.source));
    grid.append(card);
  }
  root.append(grid);
}

function findingHead(title, tagClass, tagText) {
  const head = el("div", "finding-head");
  head.append(el("h3", "card-title", title), el("span", `tag ${tagClass}`, tagText));
  return head;
}

function renderResponsibilities(items) {
  const root = $("responsibilities-content");
  root.replaceChildren();
  $("count-responsibilities").textContent = `(${items.length})`;
  if (!items.length) {
    root.append(emptyMessage("No responsibilities or deadlines were identified in the document."));
    return;
  }
  for (const item of items) {
    const card = el("article", `card finding accent-${item.category}`);
    card.append(findingHead(item.title, `tag-${item.category}`, CATEGORY_LABELS[item.category]));
    if (item.timing) card.append(el("p", "timing", `When: ${item.timing}`));
    card.append(el("p", null, item.description), sourceBlock(item.source));
    root.append(card);
  }
}

function renderClauses(items) {
  const root = $("clauses-content");
  root.replaceChildren();
  $("count-clauses").textContent = `(${items.length})`;
  if (!items.length) {
    root.append(emptyMessage("No clauses were flagged for review."));
    return;
  }
  for (const item of items) {
    const card = el("article", "card finding accent-clause");
    card.append(findingHead(item.title, "tag-topic", TOPIC_LABELS[item.topic]));
    card.append(el("p", "field-label", "What it says"), el("p", null, item.what_it_says));
    card.append(el("p", "field-label", "Why it may matter"), el("p", null, item.why_it_matters));
    if (item.questions_to_ask.length) {
      card.append(el("p", "field-label", "Questions you could ask"));
      const list = el("ul", "questions");
      for (const question of item.questions_to_ask) list.append(el("li", null, question));
      card.append(list);
    }
    card.append(sourceBlock(item.source));
    root.append(card);
  }
}

const SHORT_OFFER_KINDS = { employment: "Job offer", internship: "Internship", campus_placement: "Campus placement", other: "Other" };

function tile(label, value, className = "") {
  const box = el("div", `stat-tile ${className}`.trim());
  const text = el("p", value.length > 16 ? "stat-tile-value is-long" : "stat-tile-value", value);
  box.append(el("p", "stat-tile-label", label), text);
  return box;
}

/** Key numbers at the top of the brief. The in-hand tile is filled in once the salary is calculated. */
function renderTiles(brief) {
  const { total, verified } = verificationStats(brief);
  const salaryTile = tile("In-hand / month", "", "stat-tile-accent");
  salaryTile.id = "tile-salary";
  salaryTile.lastChild.replaceChildren(tileButton("Calculate →"));
  $("stat-tiles").replaceChildren(
    tile("Offer type", SHORT_OFFER_KINDS[brief.overview.offer_kind ?? "employment"]),
    tile("Notice period", noticeValue(brief) || "Not stated"),
    tile("To clarify", `${pointsToClarify(brief)} items`, "stat-tile-warn"),
    tile("Sources verified", `${verified} / ${total}`, verified === total ? "stat-tile-ok" : ""),
    salaryTile,
  );
}

function tileButton(text) {
  const button = el("button", "tile-action", text);
  button.type = "button";
  button.id = "tile-salary-btn";
  return button;
}

/** Fill the in-hand tile once the salary estimate is known (or offer a retry button). */
export function setSalaryTile(text, asButton = false) {
  const value = document.querySelector("#tile-salary .stat-tile-value");
  if (!value) return;
  if (asButton) value.replaceChildren(tileButton(text));
  else value.textContent = text;
}

export function renderBrief(brief) {
  setEvidencePages(brief.page_texts);
  $("doc-meta").textContent = documentLabel(brief.document);
  $("print-doc").textContent = documentLabel(brief.document);
  $("print-date").textContent = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
  renderTiles(brief);
  $("demo-banner").hidden = !brief.is_demo;
  $("mock-banner").hidden = brief.is_demo || !brief.is_mock;
  $("verification-note").textContent = brief.verification_note;
  $("disclaimer").replaceChildren(el("strong", null, "Disclaimer: "), document.createTextNode(brief.disclaimer));

  renderOverview(brief.overview);
  renderResponsibilities(brief.responsibilities);
  renderClauses(brief.clauses_to_review);
  renderActionPlan(brief);
  selectTab($("tab-overview"), false);
}
