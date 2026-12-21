/** Actions de l'utilisateur : convertir, vider, copier, télécharger. */
import { el } from "./elements.js";
import { copyText, say } from "./dom.js";
import { state } from "./state.js";
import { convertText } from "./api.js";
import { refreshOutput } from "./output.js";
import { renderChanges } from "./changes.js";
import { renderWarnings } from "./alerts.js";
import { detectReference } from "./reference.js";

export async function convert() {
  const text = el.input.value;
  if (!text.trim()) return say(el.inStatus, "Rien à convertir.", "err", 3000);
  if (state.outputDirty && el.output.value && !confirm("La sortie a été modifiée à la main. La remplacer ?")) return;
  try {
    const result = await convertText(text, el.lab.value, el.profile.value);
    el.output.value = result.text;
    state.outputDirty = false;
    state.expectedNumbers = result.numbers_expected;
    state.copiedBlocks.clear();
    renderWarnings(result.warnings);
    renderChanges(result.changes);
    say(el.inStatus, "Converti.", "ok", 2500);
    refreshOutput();
  } catch (error) {
    say(el.inStatus, error.message, "err");
  }
}

export function clearAll() {
  if ((el.input.value || el.output.value) && !confirm("Vider la source et la sortie ?")) return;
  el.input.value = "";
  el.output.value = "";
  state.outputDirty = false;
  state.expectedNumbers = null;
  state.copiedBlocks.clear();
  renderWarnings([]);
  renderChanges([]);
  say(el.inStatus, "");
  refreshOutput();
  detectReference();
}

export async function copyOutput() {
  const text = el.output.value;
  if (!text) return say(el.outStatus, "Rien à copier.", "err", 3000);
  const copied = await copyText(text);
  say(el.outStatus, copied ? `Copié : ${text.split("\n").length} ligne(s).` : "Copie impossible : sélectionnez le texte (Ctrl+A) puis Ctrl+C.",
    copied ? "ok" : "err", 4000);
}
