"""Detection de la reference d'echantillon ("Votre reference : 5510856 1") dans le texte brut."""
from __future__ import annotations

import re
from typing import Any

from .formatter import load_config


def extract_references(text: str, cfg: dict[str, Any] | None = None) -> list[dict[str, str]]:
    cfg = cfg or load_config()
    found: list[tuple[int, dict[str, str]]] = []
    for pattern in cfg.get("reference", {}).get("patterns", []):
        for m in re.finditer(pattern, text, re.IGNORECASE):
            base = m.group("base")
            suffix_raw = m.groupdict().get("suffix") or ""
            found.append((m.start(), {"base": base, "suffix": suffix_raw.strip(), "raw": base + suffix_raw}))
    found.sort(key=lambda t: t[0])
    seen, out = set(), []
    for _, ref in found:
        key = (ref["base"], ref["suffix"])
        if key not in seen:
            seen.add(key)
            out.append(ref)
    return out
