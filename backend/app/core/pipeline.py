"""Chaine complete de conversion : regles labo -> caracteres -> lignes -> decoupage -> prefixe -> blocs.

Deterministe : meme entree = meme sortie, aucun appel externe.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from .changes import LAB_RULE, LAYOUT, REMOVED, REPLACED, UPPERCASE, ChangeLog
from .characters import normalize_chars, show
from .config import Config, Profile, get_lab, get_profile, load_config
from .lab_rules import clean_for_lab
from .numbers import compare_numbers, number_tokens
from .wrapping import collapse_blank, insert_block_separators, reflow, wrap_lines

Warnings = list[dict[str, str]]
MAX_LISTED_LINES = 5
MAX_LISTED_REPLACEMENTS = 25
MAX_LISTED_DROPPED = 15


def format_text(text: str, lab_id: str, profile_id: str, cfg: Config | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    profile, lab = get_profile(cfg, profile_id), get_lab(cfg, lab_id)
    log, warnings = ChangeLog(), []

    text = _apply_lab_rules(text, lab, log)
    text = _normalize(text, profile, cfg, log, warnings)
    lines = _prepare_lines(text, profile, log)
    expected_numbers = number_tokens("\n".join(lines))   # avant tout decoupage
    body = _wrap_and_prefix(lines, profile, log, warnings)
    out_lines = _apply_layout(body, profile, log, warnings)

    return {
        "text": "\n".join(out_lines),
        "lines": out_lines,
        "warnings": warnings,
        "changes": log.as_list(),
        "numbers_expected": expected_numbers,
        "integrity": compare_numbers(expected_numbers, number_tokens("\n".join(out_lines))),
    }


def _apply_lab_rules(text: str, lab: dict[str, Any], log: ChangeLog) -> str:
    text, report = clean_for_lab(text, lab)
    log.add(LAB_RULE, "lignes ignorées à partir de la ligne d'arrêt", report.cut)
    for line in report.dropped[:MAX_LISTED_LINES]:
        log.add(LAB_RULE, f"ligne supprimée : « {line.strip()[:60]} »", 1)
    log.add(LAB_RULE, "autres lignes supprimées", max(len(report.dropped) - MAX_LISTED_LINES, 0))
    log.add(LAB_RULE, "remplacements par règle (regex)", report.replaced)
    return text


def _normalize(text: str, profile: Profile, cfg: Config, log: ChangeLog, warnings: Warnings) -> str:
    text, report = normalize_chars(text, profile, cfg)
    log.add(REPLACED, f"tabulation → {profile['tab_size']} espaces", report.tabs)
    for (before, after), count in report.replaced.most_common(MAX_LISTED_REPLACEMENTS):
        log.add(REPLACED, f"{show(before)} → {show(after)}", count)
    log.add(REMOVED, "caractères invisibles ou de contrôle", report.invisible)
    for char, count in Counter(report.dropped).most_common(MAX_LISTED_DROPPED):
        log.add(REMOVED, f"{show(char)} (U+{ord(char):04X}) non compatible {profile['encoding'].upper()}", count)
    log.add(UPPERCASE, "lettres passées en majuscules", report.uppercased)
    if report.dropped:
        sample = " ".join(sorted({repr(c)[1:-1] for c in report.dropped})[:6])
        warnings.append({"level": "warn",
                         "message": f"{len(report.dropped)} caractère(s) non compatible(s) supprimé(s) : {sample}"})
    return text


def _prepare_lines(text: str, profile: Profile, log: ChangeLog) -> list[str]:
    lines = [line.rstrip() for line in text.split("\n")]
    before = len(lines)
    lines = collapse_blank(lines, profile["max_blank_lines"])
    log.add(LAYOUT, "lignes vides en trop supprimées", before - len(lines))
    return reflow(lines) if profile["reflow"] else lines


def _wrap_and_prefix(lines: list[str], profile: Profile, log: ChangeLog, warnings: Warnings) -> list[str]:
    prefix = profile["prefix"]
    text_width = profile["width"] - len(prefix)   # colonnes utiles, hors prefixe
    if text_width < 1:
        raise ValueError("Largeur du gabarit inférieure au préfixe.")

    wrapped, events = wrap_lines(lines, text_width, profile["overflow"])
    log.add(LAYOUT, f"retours à la ligne ajoutés ({text_width} colonnes de texte)", max(len(wrapped) - len(lines), 0))
    if events.truncated:
        warnings.append({"level": "error",
                         "message": f"{events.truncated} ligne(s) tronquée(s) à {text_width} caractères (texte perdu)."})
    if events.split_words:
        warnings.append({"level": "warn",
                         "message": f"{events.split_words} mot(s) plus long(s) que {text_width} car. coupé(s) de force."})

    if prefix:
        wrapped = [prefix + line for line in wrapped]
        log.add(LAYOUT, f"« {prefix} » ajouté en colonne 1 de chaque ligne", len(wrapped))
    if profile["pad"]:
        wrapped = [line.ljust(profile["width"]) for line in wrapped]
    return wrapped


def _apply_layout(lines: list[str], profile: Profile, log: ChangeLog, warnings: Warnings) -> list[str]:
    block_size, max_lines = profile["block_size"], profile["max_lines"]
    if block_size:
        out = insert_block_separators(lines, block_size)
        log.add(LAYOUT, "lignes blanches insérées entre les blocs", len(out) - len(lines))
        return out
    if max_lines and len(lines) > max_lines:
        warnings.append({"level": "error", "message": f"{len(lines)} lignes pour un maximum de {max_lines}."})
        if profile["truncate_lines"]:
            warnings.append({"level": "error", "message": "Texte tronqué au plafond de lignes."})
            return lines[:max_lines]
    return lines
