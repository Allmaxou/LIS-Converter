from app.core.wrapping import collapse_blank, insert_block_separators, reflow, wrap_line, wrap_lines


def test_wraps_without_cutting_words():
    lines, events = wrap_line("Resultat parfaitement normal", 13, "wrap")
    assert lines == ["Resultat", "parfaitement", "normal"] and events.split_words == 0


def test_long_word_is_split_and_flagged():
    lines, events = wrap_line("A" * 30, 13, "wrap")
    assert [len(line) for line in lines] == [13, 13, 4] and events.split_words == 2


def test_truncate_mode_is_flagged():
    lines, events = wrap_line("x" * 20, 10, "truncate")
    assert lines == ["x" * 10] and events.truncated == 1


def test_wrap_lines_aggregates_events():
    _, events = wrap_lines(["A" * 25, "B" * 25], 10, "wrap")
    assert events.split_words == 4


def test_collapse_blank_and_reflow():
    assert collapse_blank(["", "a", "", "", "", "b", ""], 1) == ["a", "", "b"]
    assert reflow(["a", "b", "", "c"]) == ["a b", "", "c"]


def test_block_separators_between_blocks_only():
    assert insert_block_separators(list("abcde"), 2) == ["a", "b", "", "c", "d", "", "e"]
    assert insert_block_separators(list("ab"), 2) == ["a", "b"]
