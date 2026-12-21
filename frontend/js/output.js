/** Rafraîchit toute la colonne de prévisualisation à partir du texte de sortie courant. */
import { el } from "./elements.js";
import { currentProfile, state } from "./state.js";
import { analyzeOutput, describeProblems } from "./analysis.js";
import { describeNumberProblems, diffNumbers, extractNumbers } from "./numbers.js";
import { renderEditor, syncScroll } from "./editor.js";
import { renderAlerts } from "./alerts.js";
import { renderBlocks } from "./blocks.js";

function numberProblems(text) {
  if (state.expectedNumbers === null || !text.trim()) return [];
  return describeNumberProblems(diffNumbers(state.expectedNumbers, extractNumbers(text)));
}

export function refreshOutput() {
  const profile = currentProfile();
  if (!profile) return;
  const text = el.output.value;
  const analysis = analyzeOutput(text, profile);
  renderEditor(analysis, profile);
  renderAlerts([...describeProblems(analysis.totals, profile), ...numberProblems(text)]);
  renderBlocks();
  syncScroll();
}
