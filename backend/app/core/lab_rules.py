"""Regles propres a un laboratoire sous-traitant (lignes a ignorer, remplacements, ligne d'arret)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LabReport:
    cut: int = 0                                          # lignes ignorees apres la ligne d'arret
    dropped: list[str] = field(default_factory=list)      # lignes supprimees par motif
    replaced: int = 0                                     # remplacements effectues


def clean_for_lab(text: str, lab: dict[str, Any]) -> tuple[str, LabReport]:
    """Applique les regles AVANT la translitteration : les regex peuvent donc contenir des accents."""
    report = LabReport()
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    if lab.get("stop_at"):
        stop = re.compile(lab["stop_at"])
        for index, line in enumerate(lines):
            if stop.search(line):
                report.cut = len(lines) - index
                lines = lines[:index]
                break

    drops = [re.compile(p) for p in lab.get("drop_line_patterns", [])]
    kept = []
    for line in lines:
        (report.dropped if any(d.search(line) for d in drops) else kept).append(line)
    lines = kept

    for pattern, replacement in lab.get("replacements", []):
        rx = re.compile(pattern)
        replaced_lines = []
        for line in lines:
            new_line, count = rx.subn(replacement, line)
            report.replaced += count
            replaced_lines.append(new_line)
        lines = replaced_lines
    return "\n".join(lines), report
