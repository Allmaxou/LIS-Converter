/** Rendu de l'éditeur calibré : règle graduée, numéros de ligne, surlignage, repère de largeur. */
import { el } from "./elements.js";
import { esc } from "./dom.js";
import { currentProfile, state } from "./state.js";

const PAD_LEFT_PX = 12;   // doit correspondre à --px dans css/editor.css
const RULER_EXTRA_COLUMNS = 20;
const SEGMENT_CLASS = { overflow: "oc", bad: "bc" };

export function measureCharWidth() {
  const probe = document.createElement("span");
  probe.style.cssText = "position:absolute;visibility:hidden;white-space:pre;font:14px/21px ui-monospace,Consolas,'Courier New',monospace";
  probe.textContent = "M".repeat(100);
  document.body.appendChild(probe);
  state.charWidth = probe.getBoundingClientRect().width / 100;
  probe.remove();
}

const renderSegments = (segments) => segments
  .map(({ kind, text }) => (kind === "ok" ? esc(text) : `<mark class="${SEGMENT_CLASS[kind]}">${esc(text)}</mark>`))
  .join("");

function buildRuler(columns, width) {
  const tens = Array(columns).fill(" "), units = [];
  for (let column = 1; column <= columns; column++) {
    units.push(column % 10);
    if (column % 10 === 0) {
      const label = String(column);
      [...label].forEach((digit, k) => { tens[column - label.length + k] = digit; });
    }
  }
  const split = (cells) => `${esc(cells.slice(0, width).join(""))}<span class="beyond">${esc(cells.slice(width).join(""))}</span>`;
  return `${split(tens)}\n${split(units)}`;
}

export function renderEditor({ rows, totals }, profile) {
  const lines = rows.map((row) => {
    const html = renderSegments(row.segments);
    return row.extra ? `<mark class="ol">${html || " "}</mark>` : html;
  });
  el.backdrop.innerHTML = `${lines.join("\n")}\n `;
  el.gutter.innerHTML = `${rows.map((row) => (row.extra ? `<span class="over">${row.label}</span>` : row.label)).join("\n")}\n `;
  el.ruler.innerHTML = buildRuler(Math.max(profile.width, totals.longest) + RULER_EXTRA_COLUMNS, profile.width);
}

/** Aligne surlignage, numéros, règle et repère de largeur sur le défilement du textarea. */
export function syncScroll() {
  const { scrollTop, scrollLeft } = el.output;
  el.backdrop.scrollTop = scrollTop;
  el.backdrop.scrollLeft = scrollLeft;
  el.gutter.scrollTop = scrollTop;
  el.ruler.scrollLeft = scrollLeft;
  const profile = currentProfile();
  if (profile) el.limit.style.left = `${PAD_LEFT_PX + profile.width * state.charWidth - scrollLeft}px`;
}
