/**
 * Pure helpers for the evidence view: find a cited quote inside the page text so it can be highlighted.
 * Matching mirrors the server's grounding (app/grounding.py): Unicode NFKC, curly quotes and dashes folded,
 * whitespace collapsed, case ignored. No DOM access, so it is unit-tested in Node.
 */

const FOLD = {
  "‘": "'", "’": "'", "‚": "'", "′": "'",
  "“": '"', "”": '"', "„": '"', "″": '"',
  "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
};
const EDGES = /^[\s"'.,;:\-…]+|[\s"'.,;:\-…]+$/g;

function fold(char) {
  return [...char.normalize("NFKC")].map((c) => FOLD[c] ?? c).join("").toLowerCase();
}

/** The normalised form used for matching. */
export function normalizeText(text) {
  return fold(text).replace(/\s+/g, " ").trim();
}

/**
 * Where the quote appears in the text, as { start, end } offsets into the ORIGINAL text, or null.
 * Spacing, line breaks, curly quotes and case may differ between the quote and the page.
 */
export function findQuote(text, quote) {
  const needle = normalizeText(quote || "").replace(EDGES, "");
  if (!needle || !text) return null;

  let normalized = "";
  const origin = []; // origin[i] = index in `text` of normalized[i]
  let lastWasSpace = true;
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (/\s/.test(char)) {
      if (!lastWasSpace) {
        normalized += " ";
        origin.push(i);
        lastWasSpace = true;
      }
      continue;
    }
    for (const piece of fold(char)) {
      normalized += piece;
      origin.push(i);
    }
    lastWasSpace = false;
  }

  const at = normalized.indexOf(needle);
  if (at < 0) return null;
  return { start: origin[at], end: origin[at + needle.length - 1] + 1 };
}

/**
 * Find a source's quote in the document: the cited page first, then every page (like the server).
 * Returns { page, start, end } with a 1-based page, { page, start: -1 } if the page exists but the quote
 * was not found, or null when there is no page text at all.
 */
export function locateQuote(pages, source) {
  if (!pages || !pages.length) return null;
  const cited = source.page && source.page <= pages.length ? source.page : null;
  const order = cited ? [cited, ...pages.map((_, i) => i + 1).filter((n) => n !== cited)] : pages.map((_, i) => i + 1);
  for (const page of order) {
    const match = findQuote(pages[page - 1], source.quote);
    if (match) return { page, ...match };
  }
  return { page: cited ?? 1, start: -1, end: -1 };
}
