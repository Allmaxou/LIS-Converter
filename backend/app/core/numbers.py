"""Controle d'integrite : les nombres du texte source doivent se retrouver dans la sortie."""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

_NUMBER = re.compile(r"[0-9]+(?:[.,][0-9]+)*")   # a garder identique a NUMBER_PATTERN (frontend/js/numbers.js)


def number_tokens(text: str) -> list[str]:
    return _NUMBER.findall(text)


def compare_numbers(expected: list[str], actual: list[str]) -> dict[str, Any]:
    expected_count, actual_count = Counter(expected), Counter(actual)
    missing = sorted((expected_count - actual_count).elements())
    extra = sorted((actual_count - expected_count).elements())
    return {"ok": not missing and not extra, "total": len(expected), "missing": missing, "extra": extra}
