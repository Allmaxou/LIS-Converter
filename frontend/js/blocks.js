/** Copie par bloc : un bouton par bloc + « bloc suivant ». Les blocs sont relus dans le texte affiché. */
import { el } from "./elements.js";
import { copyText, say } from "./dom.js";
import { splitBlocks } from "./analysis.js";
import { currentProfile, state } from "./state.js";

const currentBlocks = () => {
  const profile = currentProfile();
  return profile ? splitBlocks(el.output.value, profile.block_size || 0) : [];
};

async function copyBlock(index) {
  const blocks = currentBlocks();
  if (!blocks[index]) return;
  const text = blocks[index].join("\n");
  const copied = await copyText(text);
  if (copied) state.copiedBlocks.set(index, text);
  say(el.outStatus, copied ? `Bloc ${index + 1}/${blocks.length} copié : ${blocks[index].length} ligne(s).` : "Copie impossible.",
    copied ? "ok" : "err", 4000);
  renderBlocks();
}

export function renderBlocks() {
  const blocks = currentBlocks();
  el.blocks.hidden = blocks.length < 2;
  if (el.blocks.hidden) return;

  const texts = blocks.map((block) => block.join("\n"));
  el.blockButtons.innerHTML = "";
  texts.forEach((text, index) => {
    const done = state.copiedBlocks.get(index) === text;
    const button = document.createElement("button");
    button.type = "button";
    button.className = `ghost${done ? " done" : ""}`;
    button.textContent = done ? `${index + 1} ✓` : String(index + 1);
    button.title = `Copier le bloc ${index + 1} (${blocks[index].length} ligne(s))`;
    button.addEventListener("click", () => copyBlock(index));
    el.blockButtons.appendChild(button);
  });

  const next = texts.findIndex((text, index) => state.copiedBlocks.get(index) !== text);
  el.blockNext.disabled = next < 0;
  el.blockNext.textContent = next < 0 ? "Tous les blocs copiés ✓" : `Copier le bloc suivant (${next + 1}/${texts.length})`;
  el.blockNext.onclick = () => copyBlock(next);
}
