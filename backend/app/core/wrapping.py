"""Decoupage en lignes de largeur fixe, lignes vides, recollage et blocs."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WrapEvents:
    truncated: int = 0     # lignes tronquees (texte perdu)
    split_words: int = 0   # mots plus longs que la largeur, coupes de force

    def merge(self, other: "WrapEvents") -> None:
        self.truncated += other.truncated
        self.split_words += other.split_words


def wrap_line(line: str, width: int, overflow: str) -> tuple[list[str], WrapEvents]:
    events = WrapEvents()
    line = line.rstrip()
    if len(line) <= width:
        return [line], events
    if overflow == "truncate":
        events.truncated = 1
        return [line[:width]], events

    lead = line[: len(line) - len(line.lstrip(" "))]
    indent = lead if len(lead) < width // 2 else ""
    room = width - len(indent)
    out: list[str] = []
    current = ""
    for word in line.strip(" ").split(" "):
        candidate = word if current == "" else f"{current} {word}"
        if len(candidate) <= room:
            current = candidate
            continue
        if current.strip():
            out.append(indent + current.rstrip())
        current = ""
        if word == "":
            continue
        while len(word) > room:   # mot plus long que la largeur : coupe forcee, signalee
            out.append(indent + word[:room])
            word = word[room:]
            events.split_words += 1
        current = word
    if current.strip():
        out.append(indent + current.rstrip())
    return out or [""], events


def wrap_lines(lines: list[str], width: int, overflow: str) -> tuple[list[str], WrapEvents]:
    wrapped: list[str] = []
    events = WrapEvents()
    for line in lines:
        parts, line_events = wrap_line(line, width, overflow)
        wrapped.extend(parts)
        events.merge(line_events)
    return wrapped, events


def reflow(lines: list[str]) -> list[str]:
    """Recolle les lignes d'un meme paragraphe (separes par des lignes vides)."""
    out: list[str] = []
    paragraph: list[str] = []
    for line in lines + [""]:
        if line.strip():
            paragraph.append(line.strip())
        else:
            if paragraph:
                out.append(" ".join(paragraph))
                paragraph = []
            out.append("")
    return out[:-1]


def collapse_blank(lines: list[str], max_blank: int) -> list[str]:
    out: list[str] = []
    blanks = 0
    for line in lines:
        if line.strip() == "":
            blanks += 1
            if blanks <= max_blank:
                out.append("")
        else:
            blanks = 0
            out.append(line)
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return out


def insert_block_separators(lines: list[str], block_size: int) -> list[str]:
    """Une ligne blanche entre deux blocs de `block_size` lignes (pas apres le dernier)."""
    out: list[str] = []
    for index, line in enumerate(lines):
        if index and index % block_size == 0:
            out.append("")
        out.append(line)
    return out
