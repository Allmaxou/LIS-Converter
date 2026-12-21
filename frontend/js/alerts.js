/** Listes de messages : alertes en direct (problèmes seulement) et avertissements de conversion. */
import { el } from "./elements.js";
import { esc } from "./dom.js";

const renderList = (list, messages) => {
  list.innerHTML = messages.map(({ level, message }) => `<li class="${esc(level)}">${esc(message)}</li>`).join("");
  list.hidden = messages.length === 0;
};

export const renderAlerts = (problems) => renderList(el.alerts, problems);
export const renderWarnings = (warnings) => renderList(el.warnings, warnings);
