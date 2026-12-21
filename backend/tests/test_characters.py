from app.core.characters import normalize_chars
from app.core.config import get_profile, load_config

CFG = load_config()
ASCII = get_profile(CFG, "commentaire_70")
LATIN1 = get_profile(CFG, "lis_saint_luc")


def norm(text, profile=ASCII):
    return normalize_chars(text, profile, CFG)


def test_accents_symbols_and_emoji():
    text, report = norm("Créatinine ≤ 5 µmol/L à 37°C 😀")
    assert text == "Creatinine <= 5 umol/L a 37degC "   # l'espace avant l'emoji est retiré plus tard (rstrip)
    assert report.dropped == ["😀"]


def test_superscripts_and_fractions_never_merge_with_digits():
    text, _ = norm("10³/µL 5½ 2 m² ½ dose")
    assert text == "10^3/uL 5 1/2 2 m^2 1/2 dose"


def test_latin1_keeps_accents_and_kept_symbols_but_translits_others():
    text, report = norm("Créatinine ≤ 5 µmol/L 20 €", LATIN1)
    assert text == "CRÉATININE <= 5 µMOL/L 20 EUR"
    assert report.uppercased > 0


def test_invisible_tabs_and_control_characters_are_counted():
    text, report = norm("a\tb\u200b\x07c")
    assert text == "a    bc" and (report.tabs, report.invisible) == (1, 2)
