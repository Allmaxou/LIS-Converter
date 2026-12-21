from app.formatter import format_text, load_config, wrap_line
from app.references import extract_references


def cfg_with(**profiles):
    cfg = load_config()
    cfg["profiles"].update(profiles)
    return cfg


def test_translit_symbols_and_accents():
    r = format_text("Créatinine ≤ 5 µmol/L à 37°C 😀", "generic", "commentaire_70")
    assert r["text"] == "&Creatinine <= 5 umol/L a 37degC"
    assert r["warnings"]  # emoji supprime


def test_wrap_pad_and_max_lines_without_blocks():
    cfg = cfg_with(t13={"label": "t", "width": 13, "max_lines": 3, "pad": True})
    r = format_text("Resultat parfaitement normal pour ce patient de test", "generic", "t13", cfg)
    assert all(len(l) == 13 for l in r["lines"]) and r["lines"][0].strip() == "Resultat"
    assert any("maximum" in w["message"] for w in r["warnings"])


def test_long_word_split_flagged():
    lines, ev = wrap_line("A" * 30, 13, "wrap")
    assert [len(l) for l in lines] == [13, 13, 4] and ev["split_words"] == 2


def test_truncate_mode_flagged():
    lines, ev = wrap_line("x" * 20, 10, "truncate")
    assert lines == ["x" * 10] and ev["truncated"] == 1


def test_lab_rules_still_supported():
    cfg = load_config()
    cfg["labs"]["x"] = {"label": "x", "default_profile": "commentaire_70", "stop_at": "(?i)^\\s*signature",
                        "drop_line_patterns": ["^\\s*Page"], "replacements": []}
    assert format_text("Hb 12\nPage 1/2\nSignature\nDr X", "x", "commentaire_70", cfg)["text"] == "&Hb 12"


def test_lis_saint_luc_profile():
    r = format_text("Créatinine ≤ 5 µmol/L à 37°C 20 €", "generic", "lis_saint_luc")
    assert r["text"] == "&CRÉATININE <= 5 µMOL/L À 37°C 20 EUR"


def test_prefix_69_columns():
    r = format_text("a" * 69 + " b", "generic", "commentaire_70")
    assert r["lines"] == ["&" + "a" * 69, "&b"]
    r = format_text("a" * 70, "generic", "commentaire_70")
    assert [len(l) for l in r["lines"]] == [70, 2] and r["warnings"]


def test_blocks_of_13_with_blank_line():
    r = format_text("\n".join(f"L{i}" for i in range(30)), "generic", "commentaire_70")
    lines = r["lines"]
    assert len(lines) == 32 and lines[13] == "" and lines[27] == ""
    assert all(l.startswith("&") for l in lines if l) and r["stats"]["blocks"] == 3 and r["stats"]["lines"] == 30
    r = format_text("\n".join(f"L{i}" for i in range(13)), "generic", "commentaire_70")
    assert len(r["lines"]) == 13 and r["lines"][-1] != ""   # pas de ligne blanche finale


def test_references_all_known_variants():
    cases = {
        "Votre référence: 7977133": ("7977133", ""),
        "Votre r\u201af\u201arence : 5714288": ("5714288", ""),
        "Votre référence : 5510856 1": ("5510856", "1"),
        "Votre référence : 5731697 01": ("5731697", "01"),
        "Votre référence: 5713258 C": ("5713258", "C"),
        "Votre référence: 572039802H": ("5720398", "02H"),
        "VOTRE REFERENCE : 1234567 Patient X": ("1234567", ""),
    }
    for text, (base, suffix) in cases.items():
        refs = extract_references("Entete\n" + text + "\nSuite")
        assert [(r["base"], r["suffix"]) for r in refs] == [(base, suffix)], text


def test_references_multiple_and_none():
    refs = extract_references("Votre référence: 1111111\n...\nVotre référence: 2222222 B\nVotre référence: 1111111")
    assert [r["base"] for r in refs] == ["1111111", "2222222"] and refs[1]["raw"] == "2222222 B"
    assert extract_references("rien ici") == []


def test_superscripts_and_fractions_never_merge_with_digits():
    r = format_text("10³/µL 5½ 2 m² ½ dose", "generic", "commentaire_70")
    assert r["text"] == "&10^3/uL 5 1/2 2 m^2 1/2 dose"
    assert r["integrity"]["ok"] and r["numbers_expected"][:2] == ["10", "3"]   # 10^3, jamais 103


def test_integrity_ok():
    r = format_text("Hb 12,5 g/dL le 08/12/2026 (N: 12-16)", "generic", "commentaire_70")
    assert r["numbers_expected"] == ["12,5", "08", "12", "2026", "12", "16"]
    assert r["integrity"] == {"ok": True, "total": 6, "missing": [], "extra": []}


def test_integrity_detects_cut_number():
    cfg = cfg_with(t10={"label": "t", "width": 10, "max_lines": 0})
    r = format_text("x 1234567890123456", "generic", "t10", cfg)
    assert r["integrity"]["ok"] is False
    assert r["integrity"]["missing"] == ["1234567890123456"] and len(r["integrity"]["extra"]) == 2


def test_changes_report():
    cfg = load_config()
    cfg["labs"]["x"] = {"label": "x", "default_profile": "commentaire_70", "stop_at": None,
                        "drop_line_patterns": ["^Page"], "replacements": []}
    r = format_text("Créatinine ≤ 5 😀 é\\nPage 1/2".replace("\\n", "\n"), "x", "commentaire_70", cfg)
    got = {(c["kind"], c["detail"]): c["count"] for c in r["changes"]}
    assert got[("remplacé", "é → e")] == 2
    assert ("remplacé", "≤ → <=") in got
    assert ("règle labo", "ligne supprimée : « Page 1/2 »") in got
    assert any(k == "supprimé" for k, _ in got)
    assert any(k == "mise en page" for k, _ in got)
    assert [c["kind"] for c in r["changes"]] == sorted((c["kind"] for c in r["changes"]),
                                                       key=["règle labo", "remplacé", "supprimé", "majuscules", "mise en page"].index)


def test_changes_uppercase():
    r = format_text("créatinine", "generic", "lis_saint_luc")
    assert any(c["kind"] == "majuscules" and c["count"] == 10 for c in r["changes"])


def test_sender_by_email_and_address():
    from app.senders import identify_sender
    r = identify_sender("Resultats\n&email: receptieCME@uzleuven.be\nSuite", labs=[])
    assert [f["label"] for f in r["found"]] == ["UZ Leuven"] and r["found"][0]["hints"] == ["receptieCME@uzleuven.be"]
    r = identify_sender("Universitair Ziekenhuis LEUVEN\nHerestraat 49, 3000 Leuven", labs=[])
    assert r["found"][0]["id"] == "uz_leuven" and len(r["found"][0]["hints"]) == 2


def test_sender_ignores_own_hospital_and_reports_unknown():
    from app.senders import identify_sender
    own = "Clinique Saint-Luc\nRue Saint-Luc 8\n5004 Bouge\nemail: lab@clinique-bouge.be"
    r = identify_sender(own, labs=[])
    assert r["found"] == [] and r["emails"] == [] and r["ignored_lines"] >= 3
    r = identify_sender(own + "\ncontact@autrelabo.be", labs=[])
    assert r["found"] == [] and r["emails"] == ["contact@autrelabo.be"]
    r = identify_sender("Bouge\nHerestraat 49\n", labs=[])      # notre adresse + celle de l'expediteur
    assert [f["id"] for f in r["found"]] == ["uz_leuven"]


def test_sender_accent_insensitive_keeps_original_hint():
    from app.senders import identify_sender
    cfg = load_config()
    cfg["senders"]["list"].append({"id": "x", "label": "Labo Liège", "patterns": ["laboratoire\\s+liege"]})
    r = identify_sender("Laboratoire LIÈGE - Rue X", cfg)
    assert r["found"][0]["label"] == "Labo Liège" and r["found"][0]["hints"] == ["Laboratoire LIÈGE"]


LABS = [
    {"cdev": "175", "name": "CUSL - LBA FRIGO", "email": "backoffice-labos@saintluc.uclouvain.be"},
    {"cdev": "270", "name": "CUSL - MICROBIOLOGIE", "email": "backoffice-labos@saintluc.uclouvain.be"},
    {"cdev": "330", "name": "CUSL - BIOLOGIE MOLECULAIRE", "email": "secretariat-gmed@saintluc.uclouvain.be"},
    {"cdev": "510", "name": "HOPITAL DE LA CITADELLE", "email": "labo@chrcitadelle.be"},
    {"cdev": "595", "name": "UZ LEUVEN GASTHUISBERG", "email": "lag.callcenter@uzleuven.be"},
    {"cdev": "594", "name": "UZ KUL GENETISCHE", "email": "lag.callcenter@uzleuven.be"},
    {"cdev": "413", "name": "CHU BRUGMANN", "email": "secretariat-biologieclinique@chu-brugman"},
]


def test_labs_exact_email_unique():
    from app.senders import identify_sender
    r = identify_sender("Resultats\nlabo@ChrCitadelle.be", labs=LABS)
    assert [(l["cdev"], l["match"]) for l in r["labs"]] == [("510", "email")]


def test_labs_shared_email_returns_all_candidates_not_a_guess():
    from app.senders import identify_sender
    r = identify_sender("&email: lag.callcenter@uzleuven.be", labs=LABS)
    assert [l["cdev"] for l in r["labs"]] == ["595", "594"]
    r = identify_sender("backoffice-labos@saintluc.uclouvain.be", labs=LABS)   # adresse exacte : 175 et 270 (pas 330)
    assert [l["cdev"] for l in r["labs"]] == ["175", "270"]


def test_labs_domain_fallback_and_truncated_table_domain():
    from app.senders import identify_sender
    r = identify_sender("&email: receptieCME@uzleuven.be", labs=LABS)
    assert [(l["cdev"], l["match"]) for l in r["labs"]] == [("595", "domaine"), ("594", "domaine")]
    r = identify_sender("autre@saintluc.uclouvain.be", labs=LABS)
    assert [l["cdev"] for l in r["labs"]] == ["175", "270", "330"]
    r = identify_sender("secretariat@chu-brugmann.be", labs=LABS)   # adresse du tableau tronquee : prefixe
    assert [l["cdev"] for l in r["labs"]] == ["413"]
    assert identify_sender("x@inconnu.be", labs=LABS)["labs"] == []


def test_labs_own_hospital_ignored_and_csv_loading(tmp_path):
    from app.senders import identify_sender, load_labs
    f = tmp_path / "l.csv"
    f.write_text("CDEV\tLaboratoire\tAdresse e-mail\n900\tLABORATOIRE\t\n370\tLHUB-ULB\tlhub@lhub-ulb.be, autre@lhub-ulb.be\n", encoding="utf-8-sig")
    labs = load_labs(f)
    assert [(l["cdev"], l["email"]) for l in labs] == [("370", "lhub@lhub-ulb.be"), ("370", "autre@lhub-ulb.be")]
    r = identify_sender("Clinique Saint-Luc Bouge - labo@lhub-ulb.be\nlhub@lhub-ulb.be", labs=labs)
    assert [l["cdev"] for l in r["labs"]] == ["370"] and r["ignored_lines"] == 1 and r["labs"][0]["via"] == "lhub@lhub-ulb.be"


def test_real_labs_file_loads():
    from app.senders import load_labs
    labs = load_labs()
    assert len(labs) >= 20 and all(l["cdev"] and "@" in l["email"] for l in labs)
