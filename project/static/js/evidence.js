/**
 * Evidence view: a dialog that shows the page of the user's document with the cited quote highlighted.
 * Opened from any "View in document" button (findings, salary figures, chat citations).
 * All text is inserted with textContent; the highlight is a <mark> element, never HTML strings.
 */

import { $, el } from "./dom.js";
import { locateQuote } from "./highlight.js";

let pages = [];

/** Use the page texts of the current brief. */
export function setEvidencePages(pageTexts) {
  pages = Array.isArray(pageTexts) ? pageTexts : [];
}

export function hasEvidence() {
  return pages.length > 0;
}

/** A "View in document" button for a source; null when there is nothing to show. */
export function evidenceButton(source) {
  if (!pages.length || !source || !source.quote) return null;
  const button = el("button", "evidence-btn no-print", "View in document");
  button.type = "button";
  button.addEventListener("click", () => openEvidence(source));
  return button;
}

/**
 * Join the PDF's wrapped lines back into paragraphs: a line break after a long line becomes a space.
 * Every character keeps its position, so the quote's offsets still point at the right text.
 */
function asParagraphs(text) {
  let lineStart = 0;
  return text
    .split("") // UTF-16 units, so the length and offsets stay exactly the same
    .map((char, index) => {
      if (char !== "\n") return char;
      const wrapped = index - lineStart >= 70;
      lineStart = index + 1;
      return wrapped ? " " : char;
    })
    .join("");
}

function renderPage(page, match) {
  const body = $("evidence-text");
  body.replaceChildren();
  const text = asParagraphs(pages[page - 1] || "");
  if (match && match.start >= 0) {
    const mark = el("mark", "evidence-mark", text.slice(match.start, match.end));
    body.append(document.createTextNode(text.slice(0, match.start)), mark, document.createTextNode(text.slice(match.end)));
    return mark;
  }
  body.textContent = text;
  return null;
}

export function openEvidence(source) {
  const found = locateQuote(pages, source);
  if (!found) return;
  const dialog = $("evidence-dialog");
  $("evidence-title").textContent = `Page ${found.page} of ${pages.length}`;
  $("evidence-section").textContent = source.section || "";
  const located = found.start >= 0;
  $("evidence-status").textContent = located
    ? "The highlighted text is the exact quote, found in your document."
    : "This quote could not be found in your document, so it is shown as not verified.";
  $("evidence-status").className = `evidence-status ${located ? "is-found" : "is-missing"}`;
  const mark = renderPage(found.page, found);
  dialog.showModal();
  if (mark) mark.scrollIntoView({ block: "center" });
}

export function setupEvidence() {
  $("evidence-close").addEventListener("click", () => $("evidence-dialog").close());
  // Clicking the dark backdrop (outside the panel) closes the dialog.
  $("evidence-dialog").addEventListener("click", (event) => {
    if (event.target === $("evidence-dialog")) $("evidence-dialog").close();
  });
}
