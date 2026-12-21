"""Identification de l'expediteur (laboratoire sous-traitant) a partir du texte.

1. Table des laboratoires `labs.csv` (cdev;laboratoire;email) : on cherche les adresses email du texte,
   d'abord l'adresse EXACTE, a defaut le meme DOMAINE (plusieurs labos partagent parfois une adresse :
   on renvoie alors toutes les possibilites, jamais un choix arbitraire).
2. Indices libres (rules_config.json > "senders" > "list") : noms, adresses postales...
   Patterns sans accents (la recherche ignore casse et accents).
- "senders.ignore" : lignes ecartees AVANT toute recherche (notre propre etablissement).
Rien n'est devine : sans indice reconnu, on renvoie seulement les adresses email vues.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from pathlib import Path
from typing import Any

from .formatter import load_config

LABS_PATH = Path(__file__).with_name("labs.csv")
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")


def _plain(s: str) -> str:
    """Retire les accents sans changer la longueur (les positions restent celles de l'original)."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in s)


def load_labs(path: Path | None = None) -> list[dict[str, str]]:
    """Lit labs.csv (separateur ; ou tabulation ou virgule, UTF-8 avec ou sans BOM).
    Colonnes : cdev, laboratoire (ou nom), email (ou 'adresse e-mail') ; plusieurs emails par cellule possibles."""
    path = path or LABS_PATH
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8-sig")
    head = text.split("\n", 1)[0]
    delim = "\t" if "\t" in head else ";" if ";" in head else ","
    labs: list[dict[str, str]] = []
    for row in csv.DictReader(io.StringIO(text), delimiter=delim):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k and isinstance(v, str)}
        cdev = r.get("cdev", "")
        name = r.get("laboratoire") or r.get("nom") or ""
        for e in re.split(r"[,\s|]+", r.get("email") or r.get("adresse e-mail") or ""):
            if cdev and "@" in e:
                labs.append({"cdev": cdev, "name": name, "email": e.lower()})
    return labs


def _domain(email: str) -> str:
    return email.rsplit("@", 1)[1]


def _same_domain(found: str, table: str) -> bool:
    if "." not in table:               # adresse du tableau tronquee (ex. "...@chu-brugman") : comparaison par prefixe
        return found.startswith(table)
    return found == table or found.endswith("." + table)


def match_labs(emails: list[str], labs: list[dict[str, str]]) -> list[dict[str, str]]:
    out: dict[tuple[str, str], dict[str, str]] = {}
    for e in emails:
        el = e.lower()
        exact = [l for l in labs if l["email"] == el]
        cands = exact or [l for l in labs if _same_domain(_domain(el), _domain(l["email"]))]
        for l in cands:
            out.setdefault((l["cdev"], l["name"]), {**l, "match": "email" if exact else "domaine", "via": e})
    return list(out.values())


def identify_sender(text: str, cfg: dict[str, Any] | None = None,
                    labs: list[dict[str, str]] | None = None) -> dict[str, Any]:
    conf = (cfg or load_config()).get("senders", {})
    labs = load_labs() if labs is None else labs
    ignore = [re.compile(p, re.IGNORECASE) for p in conf.get("ignore", [])]
    senders = [(s, [re.compile(p, re.IGNORECASE) for p in s["patterns"]]) for s in conf.get("list", [])]
    hints: dict[str, list[str]] = {s["id"]: [] for s, _ in senders}
    emails: list[str] = []
    ignored = 0

    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        plain = _plain(line)
        if any(rx.search(plain) for rx in ignore):
            ignored += 1
            continue
        for s, rxs in senders:
            for rx in rxs:
                for m in rx.finditer(plain):
                    h = line[m.start():m.end()].strip()
                    if h and h not in hints[s["id"]]:
                        hints[s["id"]].append(h)
        for e in _EMAIL.findall(line):
            if e not in emails:
                emails.append(e)

    found = [{"id": s["id"], "label": s["label"], "hints": hints[s["id"]][:3]} for s, _ in senders if hints[s["id"]]]
    return {"labs": match_labs(emails, labs), "found": found, "emails": emails[:5], "ignored_lines": ignored}
