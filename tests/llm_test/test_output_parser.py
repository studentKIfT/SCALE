
from __future__ import annotations

from src.llm_services.generation_llm.output_parser import SpiceOutputParser


def test_parse_empty_returns_empty_list() -> None:
    p = SpiceOutputParser()
    assert p.parse_spice_lines("") == []
    assert p.parse_spice_lines("   \n\t") == []


def test_parse_valid_json_keeps_lines_and_normalizes_end() -> None:
    p = SpiceOutputParser()
    raw = '{"spiceCode":["* divider","R1 N1 N2 1k",".end"]}'
    lines = p.parse_spice_lines(raw)

    assert lines == ["* divider", "R1 N1 N2 1k", ".end"]


def test_parse_json_adds_end_if_missing() -> None:
    p = SpiceOutputParser()
    raw = '{"spiceCode":["* rc","R1 IN OUT 1k"]}'
    lines = p.parse_spice_lines(raw)

    assert lines[-1] == ".end"
    assert "R1 IN OUT 1k" in lines


def test_parse_extracts_json_substring_from_wrapped_text() -> None:
    p = SpiceOutputParser()
    raw = "Here is your result:\n{ \"spiceCode\": [\"* test\", \"V1 N1 0 DC 5\"] }\nThanks!"
    lines = p.parse_spice_lines(raw)

    assert lines[0] == "* test"
    assert lines[1] == "V1 N1 0 DC 5"
    assert lines[-1] == ".end"


def test_parse_fallback_plain_lines_and_strips_commas() -> None:
    p = SpiceOutputParser()
    raw = "* demo,\nR1 N1 0 1k,\n"
    lines = p.parse_spice_lines(raw)

    assert lines[0] == "* demo"
    assert lines[1] == "R1 N1 0 1k"
    assert lines[-1] == ".end"
