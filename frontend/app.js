"use strict";
const $ = (s) => document.querySelector(s);
const el = {
  lab: $("#lab"), profile: $("#profile"), input: $("#input"), output: $("#output"), backdrop: $("#backdrop"),
  gutter: $("#gutter"), ruler: $("#ruler"), limit: $("#limit"), drop: $("#drop"), file: $("#file"),
  warnings: $("#warnings"), inStatus: $("#inStatus"), outStatus: $("#outStatus"), profileInfo: $("#profileInfo"),
  stLines: $("#stLines"), stChars: $("#stChars"), stLongest: $("#stLongest"), stState: $("#stState"),
};
let CONFIG = null;
let outDirty = false;      // le texte de sortie a ete modifie a la main
let charW = 8.4;           // largeur d'un caractere monospace (mesuree)
let expectedNums = null;   // nombres attendus (renvoyes par /api/format), null = pas de controle
const copiedBlocks = new Map();  // index de bloc -> texte copie
const NUM_RX = /[0-9]+(?:[.,][0-9]+)*/g;   // identique a _NUM dans formatter.py

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const curProfile = () => CONFIG.profiles.find((p) => p.id === el.profile.value);

function say(node, msg, kind = "", ms = 0) {
  node.textContent = msg; node.className = "status " + kind;
  if (ms) setTimeout(() => { if (node.textContent === msg) node.textContent = ""; }, ms);
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) {
    let detail = r.statusText;
    try { detail = (await r.json()).detail || detail; } catch (_) {}
    throw new Error(detail);
  }
  return r;
}

/* ------------------------------------------------------------------ theme */
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  $("#themeBtn").textContent = t === "dark" ? "Mode clair" : "Mode sombre";
  try { localStorage.setItem("theme", t); } catch (_) {}
}
$("#themeBtn").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");

/* ------------------------------------------------------------------ init */
function measureChar() {
  const s = document.createElement("span");
  s.style.cssText = "position:absolute;visibility:hidden;white-space:pre;font:14px/21px ui-monospace,Consolas,'Courier New',monospace";
  s.textContent = "M".repeat(100); document.body.appendChild(s);
  charW = s.getBoundingClientRect().width / 100; s.remove();
}

async function init() {
  let saved = null; try { saved = localStorage.getItem("theme"); } catch (_) {}
  setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  measureChar();
  CONFIG = await (await api("/api/config")).json();
  el.lab.innerHTML = CONFIG.labs.map((l) => `<option value="${esc(l.id)}">${esc(l.label)}</option>`).join("");
  el.profile.innerHTML = CONFIG.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.label)}</option>`).join("");
  el.profile.value = CONFIG.labs[0].default_profile;
  if (CONFIG.labs.length === 1) el.lab.closest("label").hidden = true;  // un seul labo : selecteur inutile
  refresh();
}

el.lab.onchange = () => {
  el.profile.value = CONFIG.labs.find((l) => l.id === el.lab.value).default_profile;
  refresh();
};
el.profile.onchange = refresh;

/* ------------------------------------------------------------------ rendu / alertes */
function encodable(code, enc) { return enc === "ascii" ? code >= 32 && code < 127 : code >= 32 && code < 256 && code !== 127; }

function refresh() {
  const p = curProfile(); if (!p) return;
  const lines = el.output.value.split("\n");
  if (lines.length === 1 && lines[0] === "") lines.length = 0;
  const W = p.width, MAX = p.max_lines, BS = p.block_size || 0, PF = p.prefix || "";

  let longest = 0, chars = 0, overCols = 0, bad = 0, noPrefix = 0, dataLines = 0, blocks = 0, overLines = 0, run = 0;
  const html = [], nums = [];
  lines.forEach((ln) => {
    const sep = BS && ln.trim() === "";          // ligne blanche = separateur de bloc
    if (sep) run = 0; else { dataLines++; run++; if (BS && run === 1) blocks++; chars += ln.length; }
    longest = Math.max(longest, ln.length);
    const lineOver = !sep && (BS ? run > BS : MAX > 0 && dataLines > MAX);
    if (lineOver) overLines++;
    const label = sep ? "" : String(BS ? run : dataLines);
    let out = "";
    let c0 = 0;
    if (PF && !sep && ln.length && ln[0] !== PF) { out += `<mark class="bc">${esc(ln[0])}</mark>`; noPrefix++; c0 = 1; }
    for (let c = c0; c < ln.length;) {
      const code = ln.charCodeAt(c);
      if (!encodable(code, p.encoding)) { out += `<mark class="bc">${esc(ln[c])}</mark>`; bad++; c++; continue; }
      // segment [c, next) homogene : dans / hors largeur
      const inside = c < W;
      let j = c;
      while (j < ln.length && (j < W) === inside && encodable(ln.charCodeAt(j), p.encoding)) j++;
      const seg = esc(ln.slice(c, j));
      out += inside ? seg : `<mark class="oc">${seg}</mark>`;
      if (!inside) overCols += j - c;
      c = j;
    }
    html.push(lineOver ? `<mark class="ol">${out || " "}</mark>` : out);
    nums.push(lineOver ? `<span class="over">${label}</span>` : label);
  });
  el.backdrop.innerHTML = html.join("\n") + "\n ";
  el.gutter.innerHTML = nums.join("\n") + "\n ";

  // regle graduee
  const cols = Math.max(W, longest) + 20;
  const tens = Array(cols).fill(" "), units = [];
  for (let i = 1; i <= cols; i++) {
    units.push(i % 10);
    if (i % 10 === 0) { const s = String(i); for (let k = 0; k < s.length; k++) tens[i - s.length + k] = s[k]; }
  }
  const split = (arr) => esc(arr.slice(0, W).join("")) + `<span class="beyond">${esc(arr.slice(W).join(""))}</span>`;
  el.ruler.innerHTML = split(tens) + "\n" + split(units);

  // compteurs
  const lineBad = BS ? overLines > 0 : (MAX > 0 && dataLines > MAX);
  const enc = `${p.encoding.toUpperCase()}${p.pad ? " · padding" : ""}`;
  el.profileInfo.textContent = BS
    ? `${W} col. dont « ${PF} » en col. 1 · blocs de ${BS} lignes · ${enc}`
    : `${W} col. × ${MAX} lignes · ${enc}`;
  el.stLines.textContent = BS ? `Lignes ${dataLines} · ${blocks} bloc(s) de ${BS} max` : `Lignes ${dataLines} / ${MAX}`;
  el.stLines.className = "chip " + (lineBad ? "bad" : "ok");
  el.stChars.textContent = `Caractères ${chars}`; el.stChars.className = "chip";
  el.stLongest.textContent = `Ligne max ${longest} / ${W}`;
  el.stLongest.className = "chip " + (longest > W ? "bad" : "ok");
  const problems = [];
  if (lineBad) problems.push(BS ? `${overLines} ligne(s) au-delà de ${BS} (ligne blanche manquante ?)` : `${dataLines - MAX} ligne(s) en trop`);
  if (noPrefix) problems.push(`${noPrefix} ligne(s) sans « ${PF} » en colonne 1`);
  if (overCols) problems.push(`${overCols} car. hors largeur`);
  if (bad) problems.push(`${bad} car. non compatible(s)`);
  el.stState.textContent = problems.length ? problems.join(" · ") : (lines.length ? "Conforme" : "En attente");
  el.stState.className = "chip " + (problems.length ? "bad" : lines.length ? "ok" : "");

  checkNumbers();
  renderBlocks();
  syncScroll();
}

function syncScroll() {
  const o = el.output;
  el.backdrop.scrollTop = o.scrollTop; el.backdrop.scrollLeft = o.scrollLeft;
  el.gutter.scrollTop = o.scrollTop; el.ruler.scrollLeft = o.scrollLeft;
  const p = curProfile();
  el.limit.style.left = `${12 + p.width * charW - o.scrollLeft}px`;
}
el.output.addEventListener("scroll", syncScroll);
window.addEventListener("resize", syncScroll);
el.output.addEventListener("input", () => { outDirty = true; refresh(); });

/* ------------------------------------------------------------------ conversion */
async function convert() {
  const text = el.input.value;
  if (!text.trim()) return say(el.inStatus, "Rien à convertir.", "err", 3000);
  if (outDirty && el.output.value && !confirm("La sortie a été modifiée à la main. La remplacer ?")) return;
  try {
    const r = await (await api("/api/format", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, lab: el.lab.value, profile: el.profile.value }),
    })).json();
    el.output.value = r.text; outDirty = false;
    expectedNums = r.numbers_expected; copiedBlocks.clear(); renderChanges(r.changes);
    el.warnings.innerHTML = r.warnings.map((w) => `<li class="${esc(w.level)}">${esc(w.message)}</li>`).join("");
    say(el.inStatus, "Converti.", "ok", 2500);
    refresh();
  } catch (e) { say(el.inStatus, e.message, "err"); }
}
$("#convert").onclick = convert;
document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter") convert(); });
$("#clear").onclick = () => {
  el.input.value = ""; el.output.value = ""; outDirty = false; expectedNums = null; copiedBlocks.clear(); renderChanges([]);
  el.warnings.innerHTML = ""; say(el.inStatus, ""); refresh(); detectRef();
};

/* ------------------------------------------------------------------ PDF */
async function uploadPdf(file) {
  if (!file) return;
  if (!/\.pdf$/i.test(file.name) && file.type !== "application/pdf") return say(el.inStatus, "Seuls les fichiers .pdf sont acceptés.", "err");
  el.drop.classList.add("busy"); say(el.inStatus, "Extraction en cours…");
  try {
    const fd = new FormData(); fd.append("file", file);
    const r = await (await api(`/api/extract-pdf?tables=${$("#tables").checked}`, { method: "POST", body: fd })).json();
    el.input.value = r.text; detectRef();
    say(el.inStatus, r.warnings[0] || `${r.pages} page(s) extraite(s). Vérifiez le texte puis convertissez.`, r.warnings.length ? "err" : "ok");
  } catch (e) { say(el.inStatus, e.message, "err"); }
  finally { el.drop.classList.remove("busy"); el.file.value = ""; }
}
el.drop.onclick = (e) => { if (e.target.tagName !== "INPUT" && e.target.tagName !== "LABEL") el.file.click(); };
el.drop.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); el.file.click(); } };
el.file.onchange = () => uploadPdf(el.file.files[0]);
["dragenter", "dragover"].forEach((t) => el.drop.addEventListener(t, (e) => { e.preventDefault(); el.drop.classList.add("over"); }));
["dragleave", "drop"].forEach((t) => el.drop.addEventListener(t, (e) => { e.preventDefault(); el.drop.classList.remove("over"); }));
el.drop.addEventListener("drop", (e) => uploadPdf(e.dataTransfer.files[0]));
// empeche le navigateur d'ouvrir le PDF si on rate la zone
["dragover", "drop"].forEach((t) => window.addEventListener(t, (e) => e.preventDefault()));

/* ------------------------------------------------------------------ copie / telechargement */
$("#copy").onclick = async () => {
  const text = el.output.value;
  if (!text) return say(el.outStatus, "Rien à copier.", "err", 3000);
  let ok = false;
  try { if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); ok = true; } } catch (_) {}
  if (!ok) { // HTTP sur reseau interne : API clipboard indisponible, repli execCommand
    const y = el.output.scrollTop; el.output.focus(); el.output.select();
    try { ok = document.execCommand("copy"); } catch (_) {}
    el.output.setSelectionRange(0, 0); el.output.scrollTop = y;
  }
  say(el.outStatus, ok ? `Copié : ${text.split("\n").length} ligne(s).` : "Copie impossible : sélectionnez le texte (Ctrl+A) puis Ctrl+C.", ok ? "ok" : "err", 4000);
};

$("#download").onclick = async () => {
  const text = el.output.value;
  if (!text) return say(el.outStatus, "Rien à télécharger.", "err", 3000);
  try {
    const r = await api("/api/export", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, profile: el.profile.value }),
    });
    const blob = await r.blob(); const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = (r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/)?.[1] || "resultat.txt";
    document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(a.href);
    say(el.outStatus, "Fichier téléchargé.", "ok", 3000);
  } catch (e) { say(el.outStatus, e.message, "err"); }
};

/* ------------------------------------------------------------------ reference d'echantillon */
async function copyText(text) {
  try { if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; } } catch (_) {}
  const t = document.createElement("textarea");   // repli HTTP (reseau interne)
  t.value = text; t.setAttribute("readonly", ""); t.style.cssText = "position:fixed;top:0;left:0;opacity:0";
  document.body.appendChild(t); t.select();
  let ok = false; try { ok = document.execCommand("copy"); } catch (_) {}
  t.remove(); return ok;
}
let refs = [], refSel = 0, refSeq = 0, refTimer;
function renderRef() {
  const r = refs[refSel], pick = $("#refPick");
  $("#refNum").textContent = r ? r.base : "–";
  $("#refSuffix").textContent = r ? r.suffix : "";
  $("#copyRef").disabled = !r;
  $("#copyRefFull").hidden = !(r && r.suffix);
  pick.hidden = refs.length < 2;
  pick.innerHTML = refs.map((x, i) => `<option value="${i}"${i === refSel ? " selected" : ""}>${esc(x.raw)}</option>`).join("");
  $("#refNote").textContent = r ? "" : (el.input.value.trim() ? "Aucune « Votre référence » trouvée" : "");
}
async function detectRef() {
  const text = el.input.value, seq = ++refSeq;
  detectSender(text);
  refSel = 0;
  if (!text.trim()) { refs = []; return renderRef(); }
  try {
    const d = await (await api("/api/reference", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) })).json();
    if (seq === refSeq) refs = d.references;
  } catch (_) { if (seq === refSeq) refs = []; }
  if (seq === refSeq) renderRef();
}
async function copyRefValue(key) {
  const r = refs[refSel]; if (!r) return;
  const ok = await copyText(r[key]);
  say($("#refStatus"), ok ? `Copié : ${r[key]}` : "Copie impossible", ok ? "ok" : "err", 3000);
}
$("#copyRef").onclick = () => copyRefValue("base");
$("#copyRefFull").onclick = () => copyRefValue("raw");
$("#refPick").onchange = (e) => { refSel = +e.target.value; renderRef(); };
el.input.addEventListener("input", () => { clearTimeout(refTimer); refTimer = setTimeout(detectRef, 300); });

/* ------------------------------------------------------------------ provenance (laboratoire expediteur) */
let senderSeq = 0;
async function detectSender(text) {
  const seq = ++senderSeq, name = $("#senderName"), hint = $("#senderHint"), chips = $("#senderChips");
  const set = (label, known, note, labs = []) => {
    name.textContent = label; name.hidden = !label; name.className = "sender-name" + (known ? "" : " unknown");
    hint.textContent = note; chips.innerHTML = "";
    labs.forEach((l) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "ghost"; b.textContent = `${l.cdev} · ${l.name}`; b.title = `Copier le code ${l.cdev}`;
      b.onclick = async () => { const ok = await copyText(l.cdev); say($("#senderStatus"), ok ? `Code ${l.cdev} copié` : "Copie impossible", ok ? "ok" : "err", 3000); };
      chips.appendChild(b);
    });
  };
  if (!text.trim()) return set("–", false, "");
  try {
    const d = await (await api("/api/sender", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) })).json();
    if (seq !== senderSeq) return;
    if (d.labs.length) {
      const kinds = new Set(d.labs.map((l) => l.match)), via = [...new Set(d.labs.map((l) => l.via))].join(", ");
      const how = kinds.size === 1 ? (kinds.has("email") ? "adresse exacte" : "même domaine") : "adresse ou domaine";
      set("", true, `${d.labs.length > 1 ? d.labs.length + " possibilités · " : ""}via ${via} (${how}) · clic = copier le code`, d.labs);
    } else if (d.found.length) set(d.found.map((f) => f.label).join(" + "), true, "détecté : " + d.found.map((f) => f.hints.join(", ")).join(" ; "));
    else set("Non identifié", false, d.emails.length ? "adresses vues : " + d.emails.join(", ") : "");
  } catch (_) { if (seq === senderSeq) set("–", false, ""); }
}

/* ------------------------------------------------------------------ controle d'integrite des nombres */
function diffNums(expected, actual) {
  const count = (arr) => { const m = new Map(); arr.forEach((t) => m.set(t, (m.get(t) || 0) + 1)); return m; };
  const e = count(expected), a = count(actual), missing = [], extra = [];
  e.forEach((n, t) => { for (let i = n - (a.get(t) || 0); i > 0; i--) missing.push(t); });
  a.forEach((n, t) => { for (let i = n - (e.get(t) || 0); i > 0; i--) extra.push(t); });
  return { missing, extra };
}
function checkNumbers() {
  const chip = $("#stNums"), box = $("#intg"), out = el.output.value;
  if (expectedNums === null || !out.trim()) { chip.textContent = "Nombres : –"; chip.className = "chip"; box.hidden = true; return; }
  const { missing, extra } = diffNums(expectedNums, out.match(NUM_RX) || []);
  const sh = (a) => a.slice(0, 12).join(" · ") + (a.length > 12 ? ` … (+${a.length - 12})` : "");
  if (!missing.length && !extra.length) {
    chip.textContent = `Nombres conformes (${expectedNums.length})`; chip.className = "chip ok"; box.hidden = true; return;
  }
  chip.textContent = missing.length ? `Nombres : ${missing.length} absent(s)` : `Nombres : ${extra.length} ajouté(s)`;
  chip.className = "chip " + (missing.length ? "bad" : "warn");
  const parts = [];
  if (missing.length) parts.push(`Absents de la sortie : ${sh(missing)}`);
  if (extra.length) parts.push(`Ajoutés ou modifiés : ${sh(extra)}`);
  box.textContent = parts.join(" — "); box.className = "intg" + (missing.length ? " bad" : ""); box.hidden = false;
}

/* ------------------------------------------------------------------ ce qui a change */
function renderChanges(list) {
  const box = $("#changes");
  if (!list || !list.length) { box.hidden = true; box.open = false; return; }
  $("#changesSum").textContent = `Ce qui a changé à la conversion (${list.length})`;
  $("#changesBody").innerHTML = list.map((c) =>
    `<tr><td class="k">${esc(c.kind)}</td><td>${esc(c.detail)}</td><td class="n">×${c.count}</td></tr>`).join("");
  box.hidden = false;
}

/* ------------------------------------------------------------------ copie par bloc */
function getBlocks() {
  const p = curProfile(); if (!p || !p.block_size) return [];
  const blocks = []; let cur = [];
  el.output.value.split("\n").forEach((ln) => {
    if (ln.trim() === "") { if (cur.length) blocks.push(cur); cur = []; } else cur.push(ln);
  });
  if (cur.length) blocks.push(cur);
  return blocks;
}
async function copyBlock(i) {
  const bs = getBlocks(); if (!bs[i]) return;
  const text = bs[i].join("\n");
  const ok = await copyText(text);
  if (ok) copiedBlocks.set(i, text);
  say(el.outStatus, ok ? `Bloc ${i + 1}/${bs.length} copié : ${bs[i].length} ligne(s).` : "Copie impossible.", ok ? "ok" : "err", 4000);
  renderBlocks();
}
function renderBlocks() {
  const bs = getBlocks(), box = $("#blocks");
  box.hidden = bs.length < 2;
  if (box.hidden) return;
  const texts = bs.map((b) => b.join("\n")), btns = $("#blockBtns");
  btns.innerHTML = "";
  texts.forEach((t, i) => {
    const done = copiedBlocks.get(i) === t, b = document.createElement("button");
    b.type = "button"; b.className = "ghost" + (done ? " done" : "");
    b.textContent = done ? `${i + 1} ✓` : String(i + 1);
    b.title = `Copier le bloc ${i + 1} (${bs[i].length} ligne(s))`;
    b.onclick = () => copyBlock(i);
    btns.appendChild(b);
  });
  const next = texts.findIndex((t, i) => copiedBlocks.get(i) !== t), nb = $("#blockNext");
  nb.disabled = next < 0;
  nb.textContent = next < 0 ? "Tous les blocs copiés ✓" : `Copier le bloc suivant (${next + 1}/${texts.length})`;
  nb.onclick = () => copyBlock(next);
}

init().catch((e) => say(el.inStatus, "Initialisation impossible : " + e.message, "err"));
