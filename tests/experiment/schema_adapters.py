"""Tool schema adapters for Anthropic, OpenAI, and Gemini."""

from typing import Any


def tool_to_anthropic(t: Any) -> dict:
    return {
        "name": t.name,
        "description": t.description or "",
        "input_schema": t.inputSchema,
    }


def tool_to_openai(t: Any) -> dict:
    return {
        "type": "function",
        "function": {
            "name": t.name,
            "description": t.description or "",
            "parameters": t.inputSchema,
        },
    }


def _resolve_schema_type(schema: dict) -> tuple[str, bool]:
    if "type" in schema:
        stype = schema["type"]
        if isinstance(stype, list):
            nullable = "null" in stype
            real = next((s for s in stype if s != "null"), "string")
            return real, nullable
        return stype, False
    if "anyOf" in schema:
        branches = schema["anyOf"]
        nullable = any(b.get("type") == "null" for b in branches)
        non_null = [b for b in branches if b.get("type") != "null"]
        if non_null and "type" in non_null[0]:
            return non_null[0]["type"], nullable
    return "string", False


def mcp_schema_to_gemini(schema: dict):
    import google.generativeai as genai
    type_map = {
        "string": genai.protos.Type.STRING,
        "integer": genai.protos.Type.INTEGER,
        "number": genai.protos.Type.NUMBER,
        "boolean": genai.protos.Type.BOOLEAN,
        "object": genai.protos.Type.OBJECT,
        "array": genai.protos.Type.ARRAY,
    }
    stype, nullable = _resolve_schema_type(schema)
    gtype = type_map.get(stype, genai.protos.Type.STRING)
    kwargs = {"type": gtype, "description": schema.get("description", "") or "", "nullable": nullable}
    if gtype == genai.protos.Type.OBJECT:
        props = {}
        for k, v in (schema.get("properties", {}) or {}).items():
            props[k] = mcp_schema_to_gemini(v)
        kwargs["properties"] = props
        if schema.get("required"):
            kwargs["required"] = schema["required"]
    elif gtype == genai.protos.Type.ARRAY:
        items = schema.get("items")
        if items:
            kwargs["items"] = mcp_schema_to_gemini(items)
    return genai.protos.Schema(**kwargs)


def tools_to_gemini(tools: list):
    import google.generativeai as genai
    decls = []
    for t in tools:
        decls.append(
            genai.protos.FunctionDeclaration(
                name=t.name,
                description=t.description or "",
                parameters=mcp_schema_to_gemini(t.inputSchema),
            )
        )
    return [genai.protos.Tool(function_declarations=decls)]
