"""Outils communs aux tests."""
from app.core.config import load_config

PREFIX = load_config()["line_prefix"]     # variable unique : les tests ne dependent pas de sa valeur


def cfg_with(**profiles):
    cfg = load_config()
    cfg["profiles"].update(profiles)
    return cfg
