
from __future__ import annotations

from src.llm_services.generation_llm.prompt_builder import PromptBuilder


def test_build_instructions_contains_json_contract() -> None:
    pb = PromptBuilder()
    s = pb.build_instructions()

    assert "SPICE netlist generator" in s
    assert '"spiceCode"' in s
    assert "Return STRICT JSON only" in s
    assert s.count("{") >= 1


def test_build_user_input_without_context() -> None:
    pb = PromptBuilder()
    out = pb.build_user_input(task="  Build a voltage divider  \n", context=None)

    assert out.startswith("Task:\nBuild a voltage divider")
    assert "Relevant context" not in out


def test_build_user_input_with_context_filters_and_bullets() -> None:
    pb = PromptBuilder()
    out = pb.build_user_input(
        task="Create an RC low-pass",
        context=["  Use 1k resistor ", "", "   ", None, "Capacitor 10uF"],  # type: ignore[list-item]
    )

    assert "Relevant context:" in out
    assert "- Use 1k resistor" in out
    assert "- Capacitor 10uF" in out
    assert "\n- \n" not in out  # no empty bullet lines
