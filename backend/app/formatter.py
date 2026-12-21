"""Moteur deterministe de nettoyage / normalisation / mise en forme pour l'AS/400.

Pipeline : nettoyage specifique labo -> normalisation des caracteres
-> (reflow) -> decoupage en lignes de largeur fixe -> prefixe/padding -> blocs.
Aucune dependance reseau, aucun aleatoire : meme entree = meme sortie.

En plus du texte, la reponse contient :
  - "changes"          : ce qui a ete modifie (remplacements, suppressions, regles labo, mise en page)
  - "numbers_expected" : tous les nombres du texte source normalise (pour le controle d'integrite)
  - "integrity"        : comparaison de ces nombres avec ceux de la sortie
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).with_name("rules_config.json")
_INVISIBLE = re.compile("[\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060\ufeff\u00ad]")
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_NUM = re.compile(r"[0-9]+(?:[.,][0-9]+)*")   # doit rester identique a NUM_RX dans app.js
_SPACE_NAMES = {" ": "espace", "\u00a0": "espace insécable", "\u202f": "espace fine insécable",
                "\u2009": "espace fine", "\u2002": "espace", "\u2003": "espace"}
_KIND_ORDER = ("règle labo", "remplacé", "supprimé", "majuscules", "mise en page")


def load_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def get_profile(cfg: dict[str, Any], profile_id: str) -> dict[str, Any]:
    if profile_id not in cfg["profiles"]:
        raise KeyError(f"Gabarit inconnu : {profile_id}")
    return {**cfg["profile_defaults"], **cfg["profiles"][profile_id]}


def get_lab(cfg: dict[str, Any], lab_id: str) -> dict[str, Any]:
    if lab_id not in cfg["labs"]:
        raise KeyError(f"Laboratoire inconnu : {lab_id}")
    return cfg["labs"][lab_id]


# --------------------------------------------------------------------------- nombres
def number_tokens(text: str) -> list[str]:
    return _NUM.findall(text)


def compare_numbers(expected: list[str], actual: list[str]) -> dict[str, Any]:
    e, a = Counter(expected), Counter(actual)
    missing, extra = sorted((e - a).elements()), sorted((a - e).elements())
    return {"ok": not missing and not extra, "total": len(expected), "missing": missing, "extra": extra}


# --------------------------------------------------------------------------- nettoyage labo
def clean_for_lab(text: str, lab: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Regles propres au sous-traitant (executees AVANT la translitteration :
    les regex peuvent donc contenir des accents). Renvoie aussi ce qui a ete retire."""
    info: dict[str, Any] = {"cut": 0, "dropped": [], "replaced": 0}
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")

    stop = lab.get("stop_at")
    if stop:
        rx = re.compile(stop)
        for i, line in enumerate(lines):
            if rx.search(line):
                info["cut"] = len(lines) - i
                lines = lines[:i]
                break

    drops = [re.compile(p) for p in lab.get("drop_line_patterns", [])]
    kept = []
    for ln in lines:
        if any(d.search(ln) for d in drops):
            info["dropped"].append(ln)
        else:
            kept.append(ln)
    lines = kept

    for pattern, repl in lab.get("replacements", []):
        rx = re.compile(pattern)
        new = []
        for ln in lines:
            s, n = rx.subn(repl, ln)
            info["replaced"] += n
            new.append(s)
        lines = new
    return "\n".join(lines), info


# --------------------------------------------------------------------------- caracteres
def _encodable(ch: str, encoding: str) -> bool:
    try:
        ch.encode(encoding)
        return True
    except UnicodeEncodeError:
        return False


def _show(s: str) -> str:
    if s in _SPACE_NAMES:
        return _SPACE_NAMES[s]
    if len(s) == 1 and not s.isprintable():
        return f"U+{ord(s):04X}"
    return s


def normalize_chars(text: str, p: dict[str, Any], cfg: dict[str, Any]) -> tuple[str, list[str], dict[str, Any]]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    stats: dict[str, Any] = {"replaced": Counter(), "upper": 0, "tabs": text.count("\t"), "invisible": 0}
    text = text.replace("\t", " " * p["tab_size"])
    stats["invisible"] = len(_INVISIBLE.findall(text)) + len(_CONTROL.findall(text))
    text = _CONTROL.sub("", _INVISIBLE.sub("", text))
    text = unicodedata.normalize("NFC", text)

    symbols, accents = cfg["symbols"], cfg["accents"]
    keep = set(p.get("keep_chars", ""))   # caracteres jamais translitteres (ex. µ ° ±)
    out: list[str] = []
    dropped: list[str] = []
    for ch in text:
        if ch == "\n":
            out.append(ch)
            continue
        if ch in keep:
            repl = ch
        elif p["translit_symbols"] and ch in symbols:
            repl = symbols[ch]
        elif p["translit_accents"] and ch in accents:
            repl = accents[ch]
        elif p["translit_accents"] and ord(ch) > 127:
            repl = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        else:
            repl = ch
        # "5½" ne doit jamais devenir "51/2" : espace devant une fraction collee a un chiffre
        if ch in "½¼¾" and repl != ch and out and out[-1].isdigit():
            repl = " " + repl
        if repl != ch:
            stats["replaced"][(ch, repl)] += 1
        for c in repl:
            if p.get("uppercase") and c not in keep:  # champ LIS en majuscules
                u = c.upper()
                if len(u) == 1 and u != c and _encodable(u, p["encoding"]):
                    c = u
                    stats["upper"] += 1
            if (c == " " or c.isprintable()) and _encodable(c, p["encoding"]):
                out.append(c)
            else:
                dropped.append(c)
    return "".join(out), dropped, stats


# --------------------------------------------------------------------------- decoupage
def wrap_line(line: str, width: int, overflow: str) -> tuple[list[str], dict[str, int]]:
    ev = {"truncated": 0, "split_words": 0}
    line = line.rstrip()
    if len(line) <= width:
        return [line], ev
    if overflow == "truncate":
        ev["truncated"] = 1
        return [line[:width]], ev

    lead = line[: len(line) - len(line.lstrip(" "))]
    indent = lead if len(lead) < width // 2 else ""
    eff = width - len(indent)
    out: list[str] = []
    cur = ""
    for w in line.strip(" ").split(" "):
        cand = w if cur == "" else f"{cur} {w}"
        if len(cand) <= eff:
            cur = cand
            continue
        if cur.strip():
            out.append(indent + cur.rstrip())
        cur = ""
        if w == "":
            continue
        while len(w) > eff:  # mot plus long que la largeur : coupe forcee, signalee
            out.append(indent + w[:eff])
            w = w[eff:]
            ev["split_words"] += 1
        cur = w
    if cur.strip():
        out.append(indent + cur.rstrip())
    return out or [""], ev


def _reflow(lines: list[str]) -> list[str]:
    out, block = [], []
    for ln in lines + [""]:
        if ln.strip():
            block.append(ln.strip())
        else:
            if block:
                out.append(" ".join(block))
                block = []
            out.append("")
    return out[:-1]


def _collapse_blank(lines: list[str], max_blank: int) -> list[str]:
    out, blanks = [], 0
    for ln in lines:
        if ln.strip() == "":
            blanks += 1
            if blanks <= max_blank:
                out.append("")
        else:
            blanks = 0
            out.append(ln)
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return out


# --------------------------------------------------------------------------- pipeline
def format_text(text: str, lab_id: str, profile_id: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    p = get_profile(cfg, profile_id)
    lab = get_lab(cfg, lab_id)
    warnings: list[dict[str, str]] = []
    changes: list[dict[str, Any]] = []

    def add(kind: str, detail: str, count: int) -> None:
        if count:
            changes.append({"kind": kind, "detail": detail, "count": count})

    text, lab_info = clean_for_lab(text, lab)
    add("règle labo", "lignes ignorées à partir de la ligne d'arrêt", lab_info["cut"])
    for ln in lab_info["dropped"][:5]:
        add("règle labo", f"ligne supprimée : « {ln.strip()[:60]} »", 1)
    add("règle labo", "autres lignes supprimées", max(len(lab_info["dropped"]) - 5, 0))
    add("règle labo", "remplacements par règle (regex)", lab_info["replaced"])

    text, dropped, ns = normalize_chars(text, p, cfg)
    add("remplacé", f"tabulation → {p['tab_size']} espaces", ns["tabs"])
    for (a, b), n in ns["replaced"].most_common(25):
        add("remplacé", f"{_show(a)} → {_show(b)}", n)
    add("supprimé", "caractères invisibles ou de contrôle", ns["invisible"])
    for c, n in Counter(dropped).most_common(15):
        add("supprimé", f"{_show(c)} (U+{ord(c):04X}) non compatible {p['encoding'].upper()}", n)
    add("majuscules", "lettres passées en majuscules", ns["upper"])
    if dropped:
        sample = " ".join(sorted({repr(c)[1:-1] for c in dropped})[:6])
        warnings.append({"level": "warn",
                         "message": f"{len(dropped)} caractère(s) non compatible(s) supprimé(s) : {sample}"})

    lines = [ln.rstrip() for ln in text.split("\n")]
    n_before = len(lines)
    lines = _collapse_blank(lines, p["max_blank_lines"])
    add("mise en page", "lignes vides en trop supprimées", n_before - len(lines))
    if p["reflow"]:
        lines = _reflow(lines)

    # nombres attendus : ceux du texte source normalise, avant tout decoupage
    expected = number_tokens("\n".join(lines))

    prefix = p["prefix"]
    tw = p["width"] - len(prefix)  # colonnes de texte utiles (hors prefixe)
    if tw < 1:
        raise ValueError("Largeur du gabarit inférieure au préfixe.")

    wrapped: list[str] = []
    totals = {"truncated": 0, "split_words": 0}
    for ln in lines:
        parts, ev = wrap_line(ln, tw, p["overflow"])
        wrapped.extend(parts)
        for k in totals:
            totals[k] += ev[k]
    add("mise en page", f"retours à la ligne ajoutés ({tw} colonnes de texte)", max(len(wrapped) - len(lines), 0))
    if totals["truncated"]:
        warnings.append({"level": "error",
                         "message": f"{totals['truncated']} ligne(s) tronquée(s) à {tw} caractères (texte perdu)."})
    if totals["split_words"]:
        warnings.append({"level": "warn",
                         "message": f"{totals['split_words']} mot(s) plus long(s) que {tw} car. coupé(s) de force."})

    if prefix:  # ex. "&" en colonne 1 de chaque ligne (y compris les lignes vides du texte)
        wrapped = [prefix + ln for ln in wrapped]
        add("mise en page", f"« {prefix} » ajouté en colonne 1 de chaque ligne", len(wrapped))
    if p["pad"]:
        wrapped = [ln.ljust(p["width"]) for ln in wrapped]

    data_lines = len(wrapped)
    blocks = 0
    bs = p["block_size"]
    if bs:  # blocs de `bs` lignes, separes par une ligne totalement blanche
        blocks = -(-data_lines // bs)
        out_lines: list[str] = []
        for i, ln in enumerate(wrapped):
            if i and i % bs == 0:
                out_lines.append("")
            out_lines.append(ln)
        if blocks:
            warnings.append({"level": "info",
                             "message": f"{blocks} bloc(s) de {bs} lignes maximum, séparés par une ligne blanche."})
        add("mise en page", "lignes blanches insérées entre les blocs", max(blocks - 1, 0))
    else:
        out_lines = wrapped
        if p["max_lines"] and len(out_lines) > p["max_lines"]:
            warnings.append({"level": "error",
                             "message": f"{len(out_lines)} lignes pour un maximum de {p['max_lines']}."})
            if p["truncate_lines"]:
                out_lines = out_lines[: p["max_lines"]]
                warnings.append({"level": "error", "message": "Texte tronqué au plafond de lignes."})

    changes.sort(key=lambda c: _KIND_ORDER.index(c["kind"]))
    return {
        "text": "\n".join(out_lines),
        "lines": out_lines,
        "warnings": warnings,
        "changes": changes,
        "numbers_expected": expected,
        "integrity": compare_numbers(expected, number_tokens("\n".join(out_lines))),
        "stats": {
            "lines": data_lines,
            "blocks": blocks,
            "chars": sum(len(ln) for ln in wrapped),
            "longest": max((len(ln) for ln in out_lines), default=0),
        },
    }


def encode_for_download(text: str, profile: dict[str, Any]) -> bytes:
    eol = "\r\n" if profile["line_ending"] == "crlf" else "\n"
    return text.replace("\r\n", "\n").replace("\n", eol).encode(profile["encoding"], errors="replace")
