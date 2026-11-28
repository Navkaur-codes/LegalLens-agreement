/**
 * "Ask your document" tab: a question box and a log of answers, each with server-verified citations.
 * The PDF is not stored on the server, so it is sent again with every question.
 */

import { postForm } from "./api.js";
import { $, el } from "./dom.js";
import { answerStatus } from "./offers.js";
import { sourceBlock } from "./source.js";

let context = null; // { file, isDemo } for the current brief
let busy = false;

function bubbleRow(child) {
  const row = el("div", "chat-row");
  row.append(el("span", "chat-avatar", "LL"), child);
  return row;
}

function typingIndicator() {
  const dots = el("div", "card chat-answer typing");
  dots.setAttribute("aria-label", "Searching your document");
  dots.append(el("span", "typing-dot"), el("span", "typing-dot"), el("span", "typing-dot"));
  return bubbleRow(dots);
}

function answerCard(answer) {
  const card = el("article", "card chat-answer");
  const status = answerStatus(answer);
  const head = el("div", "finding-head");
  head.append(
    el("p", "finding-label", "Answer"),
    el("span", `badge ${status.verified ? "badge-verified" : "badge-unverified"}`, status.text),
  );
  card.append(head, el("p", "chat-text", answer.answer));
  for (const citation of answer.citations) card.append(sourceBlock(citation));
  if (answer.is_mock && !answer.is_demo) {
    card.append(el("p", "aside-note", "Mock mode: answers quote the best-matching passage instead of using AI."));
  }
  return bubbleRow(card);
}

function showError(message) {
  $("chat-error").textContent = message;
  $("chat-error").hidden = !message;
}

async function ask(question) {
  question = question.trim();
  if (!question || busy || !context) return;
  if (!context.isDemo && !context.file) {
    showError("Please upload your document again to ask questions about it.");
    return;
  }
  busy = true;
  showError("");
  $("chat-send").disabled = true;
  $("chat-status").textContent = "Searching your document…";

  const body = new FormData();
  body.append("question", question);
  if (!context.isDemo) body.append("file", context.file);
  const log = $("chat-log");
  const asked = el("p", "chat-question", question);
  const typing = typingIndicator();
  log.append(asked, typing);
  $("chat-input").value = "";
  typing.scrollIntoView({ block: "nearest", behavior: "smooth" });
  try {
    const answer = await postForm(context.isDemo ? "/api/chat/sample" : "/api/chat", body);
    typing.replaceWith(answerCard(answer));
    $("chat-status").textContent = "Answer ready.";
    log.lastElementChild.scrollIntoView({ block: "nearest", behavior: "smooth" });
  } catch (error) {
    typing.remove();
    asked.remove();
    $("chat-input").value = question; // give the question back so it can be retried
    showError(error.message);
    $("chat-status").textContent = "";
  } finally {
    busy = false;
    $("chat-send").disabled = false;
  }
}

/** Reset the chat for a new brief. */
export function resetChat(file, isDemo) {
  context = { file, isDemo };
  $("chat-log").replaceChildren();
  $("chat-status").textContent = "";
  $("chat-input").value = "";
  showError("");
}

export function setupChat() {
  $("chat-form").addEventListener("submit", (event) => {
    event.preventDefault();
    ask($("chat-input").value);
  });
  $("chat-input").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      ask($("chat-input").value);
    }
  });
  for (const chip of document.querySelectorAll(".suggestions .chip")) {
    chip.addEventListener("click", () => ask(chip.textContent));
  }
}
