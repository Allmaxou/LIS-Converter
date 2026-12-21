from app.core.numbers import compare_numbers, number_tokens


def test_tokens_cover_decimals_dates_and_ranges():
    assert number_tokens("Hb 12,5 g/dL le 08/12/2026 (N: 12-16)") == ["12,5", "08", "12", "2026", "12", "16"]


def test_compare_reports_missing_and_extra():
    assert compare_numbers(["1", "2"], ["2", "1"])["ok"] is True
    result = compare_numbers(["12,5", "140"], ["12,5", "41", "7"])
    assert result["missing"] == ["140"] and result["extra"] == ["41", "7"] and not result["ok"]
