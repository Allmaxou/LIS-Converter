/** Calcul PUR (sans DOM) de la position de la bulle par rapport à la zone mise en évidence. */

const MARGIN = 8;   // distance minimale au bord de l'écran
const GAP = 14;     // distance entre la zone et la bulle
const ARROW_MIN = 16;
const ARROW_SIZE = 12;

const clamp = (value, min, max) => Math.min(Math.max(value, min), Math.max(min, max));

/**
 * @param target   {top,left,width,height} de la zone, ou null (bulle centrée)
 * @param bubble   {width,height}
 * @param viewport {width,height}
 * @returns {{top, left, placement, arrow}} arrow = {side, offset} ou null ;
 *          side = bord de la bulle qui porte la flèche.
 */
export function placeBubble(target, bubble, viewport, { margin = MARGIN, gap = GAP } = {}) {
  if (!target) {
    return {
      top: Math.max(margin, (viewport.height - bubble.height) / 2),
      left: Math.max(margin, (viewport.width - bubble.width) / 2),
      placement: "center", arrow: null,
    };
  }
  const centerX = target.left + target.width / 2, centerY = target.top + target.height / 2;
  const clampX = (x) => clamp(x, margin, viewport.width - margin - bubble.width);
  const clampY = (y) => clamp(y, margin, viewport.height - margin - bubble.height);
  const fits = ({ top, left }) => top >= margin && left >= margin
    && top + bubble.height <= viewport.height - margin && left + bubble.width <= viewport.width - margin;

  const candidates = [
    { placement: "bottom", side: "top", top: target.top + target.height + gap, left: clampX(centerX - bubble.width / 2) },
    { placement: "top", side: "bottom", top: target.top - gap - bubble.height, left: clampX(centerX - bubble.width / 2) },
    { placement: "right", side: "left", top: clampY(centerY - bubble.height / 2), left: target.left + target.width + gap },
    { placement: "left", side: "right", top: clampY(centerY - bubble.height / 2), left: target.left - gap - bubble.width },
  ];
  const chosen = candidates.find(fits);
  if (!chosen) {   // zone trop grande : la bulle se pose à l'intérieur, en haut
    return { top: clampY(target.top + gap), left: clampX(centerX - bubble.width / 2), placement: "inside", arrow: null };
  }
  const horizontal = chosen.side === "top" || chosen.side === "bottom";
  const offset = horizontal
    ? clamp(centerX - chosen.left - ARROW_SIZE / 2, ARROW_MIN, bubble.width - ARROW_MIN - ARROW_SIZE)
    : clamp(centerY - chosen.top - ARROW_SIZE / 2, ARROW_MIN, bubble.height - ARROW_MIN - ARROW_SIZE);
  return { top: chosen.top, left: chosen.left, placement: chosen.placement, arrow: { side: chosen.side, offset } };
}
