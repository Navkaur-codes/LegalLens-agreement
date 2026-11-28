/**
 * "Listen to your summary" card in the Overview tab: English or Hindi text, and MP3 audio from gTTS.
 * Results are cached per language for the current brief, so switching back never repeats an AI or audio call.
 */

import { postJson, postJsonForBlob } from "./api.js";
import { $, el } from "./dom.js";
import { keyPoints, speechScript, translateRequest } from "./listen-text.js";
import { toast } from "./toast.js";

let brief = null;
let language = "en";
let busy = false;
const texts = new Map(); // language → ListenText
const audio = new Map(); // language → object URL of the MP3

function setStatus(message) {
  $("listen-status").textContent = message;
}

function showError(message) {
  $("listen-error").textContent = message;
  $("listen-error").hidden = !message;
}

function renderText(text) {
  const box = $("listen-text");
  box.replaceChildren();
  box.lang = text.language;
  if (text.is_mock) {
    box.append(el("p", "aside-note", "Mock mode: a pre-written translation of the fictional sample brief."));
  }
  box.append(el("p", "summary", text.summary));
  if (text.key_points.length) {
    const list = el("ul", "note-list");
    for (const point of text.key_points) list.append(el("li", null, point));
    box.append(list);
  }
  box.append(el("p", "listen-disclaimer", text.disclaimer));
  if (text.note) {
    const note = el("p", "aside-note", text.note);
    note.lang = "en";
    box.append(note);
  }
  box.hidden = false;
}

function showAudio(url) {
  const player = $("listen-audio");
  player.src = url;
  player.hidden = false;
  const link = $("listen-download");
  link.href = url;
  link.download = `legallens-summary-${language}.mp3`;
  link.hidden = false;
}

function hideAudio() {
  $("listen-audio").pause();
  $("listen-audio").hidden = true;
  $("listen-download").hidden = true;
}

async function loadText(lang) {
  if (texts.has(lang)) return texts.get(lang);
  // English is the brief itself, so it needs no request; Hindi is translated on the server.
  const text =
    lang === "en"
      ? { language: "en", summary: brief.overview.summary, key_points: keyPoints(brief), disclaimer: brief.disclaimer }
      : await postJson("/api/translate", translateRequest(brief, lang));
  texts.set(lang, text);
  return text;
}

async function chooseLanguage(lang) {
  if (!brief) return;
  if (busy) {
    setStatus("Please wait for the current translation or audio to finish…");
    return;
  }
  language = lang;
  for (const button of document.querySelectorAll(".lang-btn")) {
    button.setAttribute("aria-pressed", String(button.dataset.lang === lang));
  }
  showError("");
  hideAudio();
  busy = true;
  setStatus(lang === "en" ? "" : "Translating the summary…");
  try {
    renderText(await loadText(lang));
    setStatus("");
    if (audio.has(lang)) showAudio(audio.get(lang));
  } catch (error) {
    showError(error.message);
    setStatus("");
  } finally {
    busy = false;
  }
}

async function play() {
  if (busy || !brief) return;
  if (audio.has(language)) {
    showAudio(audio.get(language));
    $("listen-audio").play();
    return;
  }
  busy = true;
  showError("");
  $("listen-play").disabled = true;
  setStatus("Preparing the audio, this takes a few seconds…");
  try {
    const text = await loadText(language);
    const blob = await postJsonForBlob("/api/speech", { language, text: speechScript(text) });
    const url = URL.createObjectURL(blob);
    audio.set(language, url);
    showAudio(url);
    setStatus("Audio ready.");
    toast("Audio ready");
    $("listen-audio").play().catch(() => {}); // autoplay may be blocked; the controls are visible
  } catch (error) {
    showError(error.message);
    setStatus("");
  } finally {
    busy = false;
    $("listen-play").disabled = false;
  }
}

/** Reset the card for a new brief and show the English text. */
export function resetListen(newBrief) {
  for (const url of audio.values()) URL.revokeObjectURL(url);
  texts.clear();
  audio.clear();
  brief = newBrief;
  busy = false;
  hideAudio();
  chooseLanguage("en");
}

/** Hide the audio button when the server has text-to-speech turned off. */
export function setAudioEnabled(enabled) {
  $("listen-play").hidden = !enabled;
  $("listen-privacy").hidden = !enabled;
}

export function setupListen() {
  for (const button of document.querySelectorAll(".lang-btn")) {
    button.addEventListener("click", () => chooseLanguage(button.dataset.lang));
  }
  $("listen-play").addEventListener("click", play);
}
