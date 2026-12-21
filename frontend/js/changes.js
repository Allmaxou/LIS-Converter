/** « Ce qui a changé à la conversion » : liste dépliable. */
import { el } from "./elements.js";
import { esc } from "./dom.js";

export function renderChanges(changes) {
  if (!changes || !changes.length) {
    el.changes.hidden = true;
    el.changes.open = false;
    return;
  }
  el.changesSummary.textContent = `Ce qui a changé à la conversion (${changes.length})`;
  el.changesBody.innerHTML = changes.map((change) =>
    `<tr><td class="k">${esc(change.kind)}</td><td>${esc(change.detail)}</td><td class="n">×${change.count}</td></tr>`).join("");
  el.changes.hidden = false;
}
