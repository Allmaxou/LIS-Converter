"""Journal de ce qui a ete modifie pendant la conversion (affiche a l'utilisateur)."""
from __future__ import annotations

from typing import Any

LAB_RULE = "règle labo"
REPLACED = "remplacé"
REMOVED = "supprimé"
UPPERCASE = "majuscules"
LAYOUT = "mise en page"
KIND_ORDER = (LAB_RULE, REPLACED, REMOVED, UPPERCASE, LAYOUT)


class ChangeLog:
    def __init__(self) -> None:
        self._entries: list[dict[str, Any]] = []

    def add(self, kind: str, detail: str, count: int) -> None:
        if count:
            self._entries.append({"kind": kind, "detail": detail, "count": count})

    def as_list(self) -> list[dict[str, Any]]:
        return sorted(self._entries, key=lambda entry: KIND_ORDER.index(entry["kind"]))
