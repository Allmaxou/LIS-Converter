"""Chargement des regles (rules_config.json) et resolution des gabarits / laboratoires."""
from __future__ import annotations

import json
from typing import Any

from ..settings import CONFIG_PATH

Config = dict[str, Any]
Profile = dict[str, Any]


def load_config() -> Config:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def get_profile(cfg: Config, profile_id: str) -> Profile:
    """Gabarit = valeurs par defaut + surcharges du profil. Le prefixe de colonne 1 vient
    de la variable unique `line_prefix`, sauf si le profil definit son propre `prefix`."""
    raw = cfg["profiles"].get(profile_id)
    if raw is None:
        raise KeyError(f"Gabarit inconnu : {profile_id}")
    profile = {**cfg["profile_defaults"], **raw}
    profile.setdefault("prefix", cfg.get("line_prefix", ""))
    return profile


def get_lab(cfg: Config, lab_id: str) -> dict[str, Any]:
    if lab_id not in cfg["labs"]:
        raise KeyError(f"Laboratoire inconnu : {lab_id}")
    return cfg["labs"][lab_id]
