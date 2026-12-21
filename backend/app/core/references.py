"""Detection de la reference d'echantillon ("Votre reference : 5510856 1") dans le texte brut."""
from __future__ import annotations

import re

from .config import Config, load_config


def extract_references(text: str, cfg: Config | None = None) -> list[dict[str, str]]:
    """Chaque motif (rules_config.json > reference.patterns) a un groupe `base` (7 chiffres)
    et un groupe `suffix` optionnel. Resultat dedoublonne, dans l'ordre du texte."""
    cfg = cfg or load_config()
    found: list[tuple[int, dict[str, str]]] = []
    for pattern in cfg.get("reference", {}).get("patterns", []):
        for match in re.finditer(pattern, text, re.IGNORECASE):
            base = match.group("base")
            suffix_raw = match.groupdict().get("suffix") or ""
            found.append((match.start(), {"base": base, "suffix": suffix_raw.strip(), "raw": base + suffix_raw}))
    found.sort(key=lambda item: item[0])

    seen: set[tuple[str, str]] = set()
    unique = []
    for _, reference in found:
        key = (reference["base"], reference["suffix"])
        if key not in seen:
            seen.add(key)
            unique.append(reference)
    return unique
