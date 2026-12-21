/** Analyse PURE (sans DOM) du texte de sortie : segments à surligner, numéros de ligne, compteurs. */

export const isEncodable = (code, encoding) =>
  encoding === "ascii" ? code >= 32 && code < 127 : code >= 32 && code < 256 && code !== 127;

/** "ok" | "overflow" (au-delà de la largeur) | "bad" (caractère non encodable). */
const classify = (index, code, profile) =>
  !isEncodable(code, profile.encoding) ? "bad" : index >= profile.width ? "overflow" : "ok";

function buildSegments(raw, profile, hasPrefix, missingPrefix) {
  const segments = [];
  const push = (kind, text) => {
    const last = segments[segments.length - 1];
    if (last && last.kind === kind) last.text += text; else segments.push({ kind, text });
  };
  let start = 0;
  if (hasPrefix) { push("ok", profile.prefix); start = profile.prefix.length; }   // le repère n'est jamais signalé
  else if (missingPrefix) { push("bad", raw[0]); start = 1; }

  let overflow = 0, bad = 0;
  for (let index = start; index < raw.length; index++) {
    const kind = classify(index, raw.charCodeAt(index), profile);
    push(kind, raw[index]);
    if (kind === "overflow") overflow++; else if (kind === "bad") bad++;
  }
  return { segments, overflow, bad };
}

/**
 * @returns {{rows: Array, totals: object}} une ligne d'analyse par ligne de texte :
 *   { separator, extra, label, segments } ; en mode blocs, une ligne blanche sépare deux blocs.
 */
export function analyzeOutput(text, profile) {
  const blockSize = profile.block_size || 0;
  const prefix = profile.prefix || "";
  const totals = { dataLines: 0, longest: 0, overflowChars: 0, badChars: 0, missingPrefix: 0, extraLines: 0 };
  let positionInBlock = 0;

  const rows = (text === "" ? [] : text.split("\n")).map((raw) => {
    totals.longest = Math.max(totals.longest, raw.length);
    if (blockSize && raw.trim() === "") {
      positionInBlock = 0;
      return { separator: true, extra: false, label: "", segments: [] };
    }
    totals.dataLines++;
    positionInBlock++;
    const extra = blockSize ? positionInBlock > blockSize : profile.max_lines > 0 && totals.dataLines > profile.max_lines;
    const hasPrefix = prefix !== "" && raw.startsWith(prefix);
    const missingPrefix = prefix !== "" && raw.length > 0 && !hasPrefix;
    const { segments, overflow, bad } = buildSegments(raw, profile, hasPrefix, missingPrefix);

    totals.overflowChars += overflow;
    totals.badChars += bad;
    if (missingPrefix) totals.missingPrefix++;
    if (extra) totals.extraLines++;
    return { separator: false, extra, label: String(blockSize ? positionInBlock : totals.dataLines), segments };
  });
  return { rows, totals };
}

/** Problèmes de mise en forme à signaler (liste vide = rien à signaler). */
export function describeProblems(totals, profile) {
  const problems = [];
  const add = (message) => problems.push({ level: "error", message });
  if (totals.extraLines) {
    add(profile.block_size
      ? `${totals.extraLines} ligne(s) au-delà de ${profile.block_size} dans un bloc : ligne blanche manquante ?`
      : `${totals.extraLines} ligne(s) au-delà de ${profile.max_lines}`);
  }
  if (totals.missingPrefix) add(`${totals.missingPrefix} ligne(s) sans « ${profile.prefix} » en colonne 1`);
  if (totals.overflowChars) add(`${totals.overflowChars} caractère(s) au-delà de la colonne ${profile.width}`);
  if (totals.badChars) add(`${totals.badChars} caractère(s) non compatible(s) avec ${profile.encoding.toUpperCase()}`);
  return problems;
}

/** Blocs de lignes séparés par des lignes blanches ([] si le gabarit n'utilise pas de blocs). */
export function splitBlocks(text, blockSize) {
  if (!blockSize) return [];
  const blocks = [];
  let current = [];
  for (const line of text.split("\n")) {
    if (line.trim() === "") {
      if (current.length) blocks.push(current);
      current = [];
    } else {
      current.push(line);
    }
  }
  if (current.length) blocks.push(current);
  return blocks;
}
