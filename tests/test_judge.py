"""Unit tests for the trial verdict classifier (src/experiment/judge.py).

`judge` decides whether the LLM's first tool call took the 1-step embedded path
(EMBED) or the 2-step search path (SEARCH) — the measurement that hit ratio φ is
built on. A regression here silently corrupts every downstream result, so the
classification boundaries are pinned here. Pure function, no network.
"""

from src.experiment.judge import judge

CFG = {
    "service_tools": ["eflaw_service", "eflaw_josub"],
    "search_tools": ["eflaw_search"],
}


def test_service_tool_is_embed():
    assert judge({"name": "eflaw_service"}, CFG) == "EMBED"


def test_second_service_tool_is_embed():
    # Both service tools use the cached ID -> both count as the 1-step path.
    assert judge({"name": "eflaw_josub"}, CFG) == "EMBED"


def test_search_tool_is_search():
    assert judge({"name": "eflaw_search"}, CFG) == "SEARCH"


def test_unknown_tool_is_other():
    assert judge({"name": "some_other_tool"}, CFG) == "OTHER"


def test_missing_name_is_error():
    assert judge({}, CFG) == "ERROR"


def test_empty_name_is_error():
    assert judge({"name": ""}, CFG) == "ERROR"
