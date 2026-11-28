/**
 * Small, polite notifications ("Questions copied", "Audio ready"). Announced to screen readers through the
 * container's aria-live region; they fade out on their own.
 */

import { $, el } from "./dom.js";

const SHOW_MS = 3200;

export function toast(message, kind = "success") {
  const box = $("toasts");
  if (!box) return;
  const item = el("div", `toast toast-${kind}`);
  item.append(el("span", "toast-icon", kind === "error" ? "!" : "✓"), el("span", null, message));
  box.append(item);
  setTimeout(() => item.classList.add("is-leaving"), SHOW_MS);
  setTimeout(() => item.remove(), SHOW_MS + 400);
}
