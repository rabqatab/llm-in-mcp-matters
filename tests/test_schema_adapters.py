"""Unit tests for tool-schema adapters (src/experiment/schema_adapters.py).

Covers the provider-agnostic transforms (Anthropic/OpenAI shapes) and the
JSON-Schema type resolver used for the Gemini conversion. The Gemini builder
itself is skipped here because it imports google.generativeai; the resolver it
relies on is pure and is the part that actually carries the branching logic.
"""

from types import SimpleNamespace

from src.experiment.schema_adapters import (
    tool_to_anthropic,
    tool_to_openai,
    _resolve_schema_type,
)

SCHEMA = {"type": "object", "properties": {"id": {"type": "string"}}}


def _tool(name="eflaw_service", description="Look up a law by ID", schema=SCHEMA):
    # The adapters duck-type on .name / .description / .inputSchema.
    return SimpleNamespace(name=name, description=description, inputSchema=schema)


def test_anthropic_shape():
    out = tool_to_anthropic(_tool())
    assert out == {
        "name": "eflaw_service",
        "description": "Look up a law by ID",
        "input_schema": SCHEMA,
    }


def test_openai_shape():
    out = tool_to_openai(_tool())
    assert out["type"] == "function"
    assert out["function"]["name"] == "eflaw_service"
    assert out["function"]["parameters"] is SCHEMA


def test_none_description_becomes_empty_string():
    assert tool_to_anthropic(_tool(description=None))["description"] == ""
    assert tool_to_openai(_tool(description=None))["function"]["description"] == ""


def test_resolve_plain_type():
    assert _resolve_schema_type({"type": "integer"}) == ("integer", False)


def test_resolve_nullable_type_list():
    # ["string", "null"] -> real type "string", nullable True.
    assert _resolve_schema_type({"type": ["string", "null"]}) == ("string", True)


def test_resolve_anyof_nullable():
    schema = {"anyOf": [{"type": "number"}, {"type": "null"}]}
    assert _resolve_schema_type(schema) == ("number", True)


def test_resolve_unknown_defaults_to_string():
    assert _resolve_schema_type({}) == ("string", False)
