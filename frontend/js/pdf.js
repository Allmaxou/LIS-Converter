/** Chargement d'un PDF (clic ou glisser-déposer) : le texte extrait est placé dans la zone de saisie. */
import { el } from "./elements.js";
import { say } from "./dom.js";
import { extractPdf } from "./api.js";

export function bindPdfUpload(onTextLoaded) {
  async function upload(file) {
    if (!file) return;
    if (!/\.pdf$/i.test(file.name) && file.type !== "application/pdf") {
      return say(el.inStatus, "Seuls les fichiers .pdf sont acceptés.", "err");
    }
    el.drop.classList.add("busy");
    say(el.inStatus, "Extraction en cours…");
    try {
      const result = await extractPdf(file, el.tables.checked);
      el.input.value = result.text;
      onTextLoaded();
      const warning = result.warnings[0];
      say(el.inStatus, warning || `${result.pages} page(s) extraite(s). Vérifiez le texte puis convertissez.`, warning ? "err" : "ok");
    } catch (error) {
      say(el.inStatus, error.message, "err");
    } finally {
      el.drop.classList.remove("busy");
      el.file.value = "";
    }
  }

  const isInteractive = (target) => target.tagName === "INPUT" || target.tagName === "LABEL";
  el.drop.addEventListener("click", (event) => { if (!isInteractive(event.target)) el.file.click(); });
  el.drop.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); el.file.click(); }
  });
  el.file.addEventListener("change", () => upload(el.file.files[0]));

  ["dragenter", "dragover"].forEach((type) =>
    el.drop.addEventListener(type, (event) => { event.preventDefault(); el.drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((type) =>
    el.drop.addEventListener(type, (event) => { event.preventDefault(); el.drop.classList.remove("over"); }));
  el.drop.addEventListener("drop", (event) => upload(event.dataTransfer.files[0]));
  // évite que le navigateur ouvre le PDF si on rate la zone de dépôt
  ["dragover", "drop"].forEach((type) => window.addEventListener(type, (event) => event.preventDefault()));
}
