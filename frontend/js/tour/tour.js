/** Guide d'utilisation : une bulle pas à pas qui met en évidence chaque zone de l'outil. */
import { esc } from "../dom.js";
import { STEPS } from "./steps.js";
import { placeBubble } from "./position.js";

const STORAGE_KEY = "tourSeen";
const AUTO_START_DELAY_MS = 500;
const SPOT_PADDING_PX = 6;
const HELP_BUTTON = "#helpBtn";

let ui = null;        // éléments du guide ; null = guide fermé
let index = 0;
let opener = null;    // élément qui avait le focus avant l'ouverture
let frame = 0;

const richText = (text) => esc(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
const isVisible = (node) => Boolean(node) && node.getClientRects().length > 0;
const findTarget = (selectors) => (selectors || []).map((s) => document.querySelector(s)).find(isVisible) || null;

const hasSeenTour = () => { try { return localStorage.getItem(STORAGE_KEY) === "1"; } catch (_) { return false; } };
const markTourSeen = () => { try { localStorage.setItem(STORAGE_KEY, "1"); } catch (_) { /* stockage indisponible */ } };

function buildUi() {
  const root = document.createElement("div");
  root.className = "tour-root";
  root.innerHTML = `
    <div class="tour-backdrop" data-ref="backdrop"></div>
    <div class="tour-spot" data-ref="spot" hidden></div>
    <div class="tour-bubble" data-ref="bubble" role="dialog" aria-modal="true" aria-labelledby="tourTitle" aria-describedby="tourText">
      <span class="tour-arrow" data-ref="arrow" hidden></span>
      <p class="tour-counter" data-ref="counter"></p>
      <h3 class="tour-title" id="tourTitle" data-ref="title"></h3>
      <p class="tour-text" id="tourText" data-ref="text"></p>
      <div class="tour-actions">
        <button type="button" class="ghost" data-ref="skip">Passer</button>
        <span class="tour-spacer"></span>
        <button type="button" class="ghost" data-ref="prev">Précédent</button>
        <button type="button" class="primary" data-ref="next">Suivant</button>
      </div>
    </div>`;
  const refs = { root };
  root.querySelectorAll("[data-ref]").forEach((node) => { refs[node.dataset.ref] = node; });
  return refs;
}

function position(target) {
  const zone = target && (({ top, left, width, height }) => ({
    top: top - SPOT_PADDING_PX, left: left - SPOT_PADDING_PX,
    width: width + 2 * SPOT_PADDING_PX, height: height + 2 * SPOT_PADDING_PX,
  }))(target.getBoundingClientRect());

  ui.backdrop.classList.toggle("dim", !zone);
  ui.spot.hidden = !zone;
  if (zone) Object.assign(ui.spot.style, { top: `${zone.top}px`, left: `${zone.left}px`, width: `${zone.width}px`, height: `${zone.height}px` });

  const placed = placeBubble(zone, { width: ui.bubble.offsetWidth, height: ui.bubble.offsetHeight },
    { width: window.innerWidth, height: window.innerHeight });
  Object.assign(ui.bubble.style, { top: `${placed.top}px`, left: `${placed.left}px` });

  ui.arrow.hidden = !placed.arrow;
  if (placed.arrow) {
    const { side, offset } = placed.arrow;
    ui.arrow.className = `tour-arrow arrow-${side}`;
    const horizontal = side === "top" || side === "bottom";
    ui.arrow.style.left = horizontal ? `${offset}px` : "";
    ui.arrow.style.top = horizontal ? "" : `${offset}px`;
  }
}

function showStep() {
  const step = STEPS[index];
  const target = findTarget(step.target);
  if (target) target.scrollIntoView({ block: "center", inline: "nearest" });

  ui.counter.textContent = `Étape ${index + 1} / ${STEPS.length}`;
  ui.title.textContent = step.title;
  ui.text.innerHTML = richText(step.text);
  ui.prev.hidden = index === 0;
  ui.skip.hidden = index === STEPS.length - 1;
  ui.next.textContent = index === STEPS.length - 1 ? "Terminer" : "Suivant";

  position(target);
  ui.next.focus({ preventScroll: true });
}

const reposition = () => {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(() => { if (ui) position(findTarget(STEPS[index].target)); });
};

function go(delta) {
  index = Math.max(0, index + delta);
  if (index >= STEPS.length) return stopTour();
  showStep();
}

function trapFocus(event) {
  const buttons = [...ui.bubble.querySelectorAll("button")].filter((button) => !button.hidden);
  const first = buttons[0], last = buttons[buttons.length - 1];
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
}

function onKeydown(event) {
  if (event.key === "Escape") { event.preventDefault(); stopTour(); }
  else if (event.key === "ArrowRight") { event.preventDefault(); go(1); }
  else if (event.key === "ArrowLeft") { event.preventDefault(); go(-1); }
  else if (event.key === "Tab") trapFocus(event);
  else if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {   // pas de conversion pendant le guide
    event.preventDefault();
    event.stopImmediatePropagation();
  }
}

export function startTour() {
  if (ui) return;
  opener = document.activeElement;
  ui = buildUi();
  document.body.appendChild(ui.root);
  ui.next.addEventListener("click", () => go(1));
  ui.prev.addEventListener("click", () => go(-1));
  ui.skip.addEventListener("click", stopTour);
  document.addEventListener("keydown", onKeydown, true);
  window.addEventListener("resize", reposition);
  document.addEventListener("scroll", reposition, true);
  index = 0;
  showStep();
}

export function stopTour() {
  if (!ui) return;
  document.removeEventListener("keydown", onKeydown, true);
  window.removeEventListener("resize", reposition);
  document.removeEventListener("scroll", reposition, true);
  cancelAnimationFrame(frame);
  ui.root.remove();
  ui = null;
  markTourSeen();
  const help = document.querySelector(HELP_BUTTON);
  (help || opener)?.focus?.();
}

/** Relie le bouton Aide et lance le guide automatiquement à la première visite. */
export function initTour() {
  document.querySelector(HELP_BUTTON)?.addEventListener("click", startTour);
  if (!hasSeenTour()) setTimeout(startTour, AUTO_START_DELAY_MS);
}
