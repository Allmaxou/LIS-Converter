/** Bandeau « Référence » : détection de « Votre référence : … » et copie en un clic. */
import { el } from "./elements.js";
import { copyText, esc, say } from "./dom.js";
import { findReferences } from "./api.js";

const DEBOUNCE_MS = 300;
const view = { references: [], selected: 0, sequence: 0, timer: null };

function render() {
  const reference = view.references[view.selected];
  el.refNum.textContent = reference ? reference.base : "–";
  el.refSuffix.textContent = reference ? reference.suffix : "";
  el.copyRef.disabled = !reference;
  el.copyRefFull.hidden = !(reference && reference.suffix);
  el.refPick.hidden = view.references.length < 2;
  el.refPick.innerHTML = view.references
    .map((item, index) => `<option value="${index}"${index === view.selected ? " selected" : ""}>${esc(item.raw)}</option>`).join("");
  el.refNote.textContent = reference ? "" : (el.input.value.trim() ? "Aucune « Votre référence » trouvée" : "");
}

export async function detectReference() {
  const text = el.input.value;
  const sequence = ++view.sequence;   // ignore les réponses devenues obsolètes
  view.selected = 0;
  if (!text.trim()) {
    view.references = [];
    return render();
  }
  try {
    const data = await findReferences(text);
    if (sequence === view.sequence) view.references = data.references;
  } catch (_) {
    if (sequence === view.sequence) view.references = [];
  }
  if (sequence === view.sequence) render();
}

export function scheduleReferenceDetection() {
  clearTimeout(view.timer);
  view.timer = setTimeout(detectReference, DEBOUNCE_MS);
}

async function copyReference(key) {
  const reference = view.references[view.selected];
  if (!reference) return;
  const copied = await copyText(reference[key]);
  say(el.refStatus, copied ? `Copié : ${reference[key]}` : "Copie impossible", copied ? "ok" : "err", 3000);
}

export function bindReference() {
  el.copyRef.addEventListener("click", () => copyReference("base"));
  el.copyRefFull.addEventListener("click", () => copyReference("raw"));
  el.refPick.addEventListener("change", (event) => { view.selected = Number(event.target.value); render(); });
}
