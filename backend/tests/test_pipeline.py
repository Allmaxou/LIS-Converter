from app.core.changes import KIND_ORDER
from app.core.config import load_config
from app.core.pipeline import format_text
from helpers import PREFIX, cfg_with


def test_prefix_variable_is_used_and_text_is_69_columns():
    result = format_text("a" * 69 + " b", "generic", "commentaire_70")
    assert result["lines"] == [PREFIX + "a" * 69, PREFIX + "b"]
    result = format_text("a" * 70, "generic", "commentaire_70")
    assert [len(line) for line in result["lines"]] == [70, 2] and result["warnings"]


def test_prefix_can_be_overridden_per_profile():
    cfg = cfg_with(custom={"label": "c", "prefix": "#"})
    assert format_text("ok", "generic", "custom", cfg)["text"] == "#ok"
    cfg = load_config()
    cfg["line_prefix"] = "@"
    assert format_text("ok", "generic", "commentaire_70", cfg)["text"] == "@ok"


def test_ascii_profile_translits_text_but_keeps_prefix():
    result = format_text("Créatinine ≤ 5 µmol/L à 37°C 😀", "generic", "commentaire_70")
    assert result["text"] == f"{PREFIX}Creatinine <= 5 umol/L a 37degC"
    assert result["warnings"]


def test_lis_saint_luc_profile():
    result = format_text("Créatinine ≤ 5 µmol/L à 37°C 20 €", "generic", "lis_saint_luc")
    assert result["text"] == f"{PREFIX}CRÉATININE <= 5 µMOL/L À 37°C 20 EUR"


def test_blocks_of_13_with_a_blank_line_between():
    result = format_text("\n".join(f"L{i}" for i in range(30)), "generic", "commentaire_70")
    lines = result["lines"]
    assert len(lines) == 32 and lines[13] == "" and lines[27] == ""
    assert all(line.startswith(PREFIX) for line in lines if line)
    exactly_13 = format_text("\n".join(f"L{i}" for i in range(13)), "generic", "commentaire_70")
    assert len(exactly_13["lines"]) == 13 and exactly_13["lines"][-1] != ""


def test_pad_and_max_lines_without_blocks():
    cfg = cfg_with(t13={"label": "t", "width": 13, "max_lines": 3, "pad": True, "prefix": ""})
    result = format_text("Resultat parfaitement normal pour ce patient de test", "generic", "t13", cfg)
    assert all(len(line) == 13 for line in result["lines"])
    assert any("maximum" in warning["message"] for warning in result["warnings"])


def test_lab_rules_are_applied():
    cfg = load_config()
    cfg["labs"]["x"] = {"label": "x", "default_profile": "commentaire_70", "stop_at": r"(?i)^\s*signature",
                        "drop_line_patterns": [r"^\s*Page"], "replacements": []}
    result = format_text("Hb 12\nPage 1/2\nSignature\nDr X", "x", "commentaire_70", cfg)
    assert result["text"] == f"{PREFIX}Hb 12"
    assert ("règle labo", "ligne supprimée : « Page 1/2 »") in {(c["kind"], c["detail"]) for c in result["changes"]}


def test_changes_report_is_sorted_and_complete():
    result = format_text("Créatinine ≤ 5 😀 é", "generic", "commentaire_70")
    details = {(c["kind"], c["detail"]): c["count"] for c in result["changes"]}
    assert details[("remplacé", "é → e")] == 2 and ("remplacé", "≤ → <=") in details
    assert any(kind == "supprimé" for kind, _ in details) and any(kind == "mise en page" for kind, _ in details)
    kinds = [c["kind"] for c in result["changes"]]
    assert kinds == sorted(kinds, key=KIND_ORDER.index)


def test_no_info_noise_in_warnings():
    result = format_text("\n".join(f"L{i}" for i in range(30)), "generic", "commentaire_70")
    assert result["warnings"] == []


def test_integrity_detects_a_cut_number():
    cfg = cfg_with(t10={"label": "t", "width": 10, "max_lines": 0, "prefix": ""})
    result = format_text("x 1234567890123456", "generic", "t10", cfg)
    assert result["integrity"]["missing"] == ["1234567890123456"] and len(result["integrity"]["extra"]) == 2
