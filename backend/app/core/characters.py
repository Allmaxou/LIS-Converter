"""Normalisation des caracteres : translitteration, majuscules, suppression du non-encodable."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from .config import Config, Profile

_INVISIBLE = re.compile("[\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060\ufeff\u00ad]")
_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_FRACTIONS = "½¼¾"
_SPACE_NAMES = {" ": "espace", "\u00a0": "espace insécable", "\u202f": "espace fine insécable",
                "\u2009": "espace fine", "\u2002": "espace", "\u2003": "espace"}


@dataclass
class NormalizationReport:
    replaced: Counter = field(default_factory=Counter)   # (avant, apres) -> occurrences
    dropped: list[str] = field(default_factory=list)     # caracteres supprimes
    uppercased: int = 0
    tabs: int = 0
    invisible: int = 0


def can_encode(text: str, encoding: str) -> bool:
    try:
        text.encode(encoding)
        return True
    except UnicodeEncodeError:
        return False


def show(text: str) -> str:
    """Forme lisible d'un caractere (espaces nommes, invisibles en U+XXXX)."""
    if text in _SPACE_NAMES:
        return _SPACE_NAMES[text]
    if len(text) == 1 and not text.isprintable():
        return f"U+{ord(text):04X}"
    return text


def _transliterate(ch: str, previous: str, profile: Profile, cfg: Config, keep: set[str]) -> str:
    if ch in keep:
        return ch
    if profile["translit_symbols"] and ch in cfg["symbols"]:
        replacement = cfg["symbols"][ch]
    elif profile["translit_accents"] and ch in cfg["accents"]:
        replacement = cfg["accents"][ch]
    elif profile["translit_accents"] and ord(ch) > 127:
        replacement = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
    else:
        return ch
    if ch in _FRACTIONS and previous.isdigit():   # "5½" ne doit jamais devenir "51/2"
        replacement = " " + replacement
    return replacement


def _uppercase(c: str, profile: Profile, keep: set[str], report: NormalizationReport) -> str:
    if not profile.get("uppercase") or c in keep:
        return c
    upper = c.upper()
    if len(upper) == 1 and upper != c and can_encode(upper, profile["encoding"]):
        report.uppercased += 1
        return upper
    return c


def normalize_chars(text: str, profile: Profile, cfg: Config) -> tuple[str, NormalizationReport]:
    report = NormalizationReport()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    report.tabs = text.count("\t")
    text = text.replace("\t", " " * profile["tab_size"])
    report.invisible = len(_INVISIBLE.findall(text)) + len(_CONTROL.findall(text))
    text = unicodedata.normalize("NFC", _CONTROL.sub("", _INVISIBLE.sub("", text)))

    keep = set(profile.get("keep_chars", ""))   # caracteres jamais translitteres (ex. µ ° ±)
    out: list[str] = []
    for ch in text:
        if ch == "\n":
            out.append(ch)
            continue
        replacement = _transliterate(ch, out[-1] if out else "", profile, cfg, keep)
        if replacement != ch:
            report.replaced[(ch, replacement)] += 1
        for c in replacement:
            c = _uppercase(c, profile, keep, report)
            if (c == " " or c.isprintable()) and can_encode(c, profile["encoding"]):
                out.append(c)
            else:
                report.dropped.append(c)
    return "".join(out), report
