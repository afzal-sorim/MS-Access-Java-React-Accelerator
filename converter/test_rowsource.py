from converter.app.generators.react.ui.rowsource import (
    parse_value_list, parse_widths, _display_column,
)


def test_parse_simple():
    assert parse_value_list('"a";"b";"c"') == ["a", "b", "c"]


def test_parse_escaped_quote():
    assert parse_value_list('"say ""hi""";"x"') == ['say "hi"', "x"]


def test_parse_pairs():
    v = parse_value_list('"Type";0;"Name";1')
    assert v is not None and len(v) == 4


def test_widths_and_display_column():
    w = parse_widths("0cm;3cm")
    assert _display_column(w, 2, 1) == 2
