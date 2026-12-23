from app.core.references import extract_references


def refs(text):
    return [(r["base"], r["suffix"]) for r in extract_references("Entete\n" + text + "\nSuite")]


def test_all_known_variants():
    assert refs("Votre référence: 7977133") == [("7977133", "")]
    assert refs("Votre r\u201af\u201arence : 5714288") == [("5714288", "")]
    assert refs("Votre référence : 5510856 1") == [("5510856", "1")]
    assert refs("Votre référence : 5731697 01") == [("5731697", "01")]
    assert refs("Votre référence: 5713258 C") == [("5713258", "C")]
    assert refs("Votre référence: 572039802H") == [("5720398", "02H")]
    assert refs("VOTRE REFERENCE : 1234567 Patient X") == [("1234567", "")]


def test_dutch_variant():
    assert refs("Uw referentie: 5693869 C") == [("5693869", "C")]
    assert refs("UW REFERENTIE : 5693869") == [("5693869", "")]
    assert refs("Nieuw referentie: 5693869") == []   # 'uw' doit etre un mot entier


def test_multiple_unique_and_none():
    found = extract_references("Votre référence: 1111111\nVotre référence: 2222222 B\nVotre référence: 1111111")
    assert [r["base"] for r in found] == ["1111111", "2222222"] and found[1]["raw"] == "2222222 B"
    assert extract_references("rien ici") == []
