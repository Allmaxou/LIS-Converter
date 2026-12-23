/** Utilitaires DOM generiques, sans connaissance du metier. */

export const $ = (selector) => document.querySelector(selector);

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const esc = (value) => String(value).replace(/[&<>"']/g, (c) => ESCAPES[c]);

/** Affiche un message de statut (kind : "ok" | "err" | ""), effacé après `clearAfterMs` si fourni. */
export function say(node, message, kind = "", clearAfterMs = 0) {
  node.textContent = message;
  node.className = `status ${kind}`;
  if (clearAfterMs) setTimeout(() => { if (node.textContent === message) node.textContent = ""; }, clearAfterMs);
}

/** Copie dans le presse-papiers. En HTTP (réseau interne) l'API moderne est bloquée : repli sur execCommand. */
export async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch (_) { /* repli ci-dessous */ }
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.cssText = "position:fixed;top:0;left:0;opacity:0";
  document.body.appendChild(area);
  area.select();
  let copied = false;
  try { copied = document.execCommand("copy"); } catch (_) { copied = false; }
  area.remove();
  return copied;
}
