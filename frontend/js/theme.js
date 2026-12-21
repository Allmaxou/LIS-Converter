/** Thème clair / sombre, mémorisé dans le navigateur. */
import { el } from "./elements.js";

const STORAGE_KEY = "theme";

function apply(theme) {
  document.documentElement.dataset.theme = theme;
  el.themeBtn.textContent = theme === "dark" ? "Mode clair" : "Mode sombre";
  try { localStorage.setItem(STORAGE_KEY, theme); } catch (_) { /* stockage indisponible */ }
}

export function initTheme() {
  let saved = null;
  try { saved = localStorage.getItem(STORAGE_KEY); } catch (_) { /* stockage indisponible */ }
  apply(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  el.themeBtn.addEventListener("click", () =>
    apply(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
}
