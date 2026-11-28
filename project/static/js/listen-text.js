/**
 * Pure helpers for "Listen to your summary". No DOM access, so they are unit-tested in Node.
 */

export const LANGUAGES = { en: "English", hi: "हिन्दी" };
export const MAX_KEY_POINTS = 10;

/** The brief's key terms as short "Term: value" lines, ready to translate or read aloud. */
export function keyPoints(brief) {
  return brief.overview.key_terms
    .slice(0, MAX_KEY_POINTS)
    .map((term) => `${term.term}: ${term.value || term.explanation}`);
}

/** What is sent for translation: the summary and key points of the brief. */
export function translateRequest(brief, language) {
  return { language, summary: brief.overview.summary, key_points: keyPoints(brief) };
}

/** The text read aloud: summary, key points, then the disclaimer, one per line. */
export function speechScript(listenText) {
  return [listenText.summary, ...listenText.key_points, listenText.disclaimer].join("\n");
}
