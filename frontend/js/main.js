/** Point d'entrée : charge la configuration puis relie les éléments de la page aux actions. */
import { el } from "./elements.js";
import { esc, say } from "./dom.js";
import { fetchConfig } from "./api.js";
import { state } from "./state.js";
import { initTheme } from "./theme.js";
import { measureCharWidth, syncScroll } from "./editor.js";
import { refreshOutput } from "./output.js";
import { clearAll, convert, copyOutput } from "./actions.js";
import { bindReference, detectReference, scheduleReferenceDetection } from "./reference.js";
import { bindPdfUpload } from "./pdf.js";
import { initTour } from "./tour/tour.js";

const option = ({ id, label }) => `<option value="${esc(id)}">${esc(label)}</option>`;

function populateSelectors() {
  const { labs, profiles } = state.config;
  el.lab.innerHTML = labs.map(option).join("");
  el.profile.innerHTML = profiles.map(option).join("");
  el.profile.value = labs[0].default_profile;
  if (labs.length === 1) el.lab.closest("label").hidden = true;   // un seul labo : sélecteur inutile
}

function bindEvents() {
  el.lab.addEventListener("change", () => {
    el.profile.value = state.config.labs.find((lab) => lab.id === el.lab.value).default_profile;
    refreshOutput();
  });
  el.profile.addEventListener("change", refreshOutput);

  el.output.addEventListener("input", () => { state.outputDirty = true; refreshOutput(); });
  el.output.addEventListener("scroll", syncScroll);
  window.addEventListener("resize", syncScroll);
  el.input.addEventListener("input", scheduleReferenceDetection);

  el.convert.addEventListener("click", convert);
  el.clear.addEventListener("click", clearAll);
  el.copy.addEventListener("click", copyOutput);
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") convert();
  });

  bindReference();
  bindPdfUpload(detectReference);
}

async function init() {
  initTheme();
  measureCharWidth();
  state.config = await fetchConfig();
  el.appVersion.textContent = `v${state.config.version}`;
  populateSelectors();
  bindEvents();
  refreshOutput();
  initTour();
}

init().catch((error) => say(el.inStatus, `Initialisation impossible : ${error.message}`, "err"));
