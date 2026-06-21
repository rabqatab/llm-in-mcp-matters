"""
Test: Do LLMs use embedded law IDs from SERVER_INSTRUCTIONS?

Test query: "민법 제1조를 알려줘" (Tell me Article 1 of Civil Code)
- PASS: LLM calls eflaw_josub/eflaw_service with id="001706" directly (skips search)
- FAIL: LLM calls eflaw_search first (ignores embedded table)

Models tested (oldest → latest):
  Gemini: gemini-2.0-flash, gemini-2.5-flash, gemini-3.1-pro-preview
  OpenAI: gpt-4o-mini, gpt-4.1-nano, gpt-4.1-mini, gpt-4.1
"""

import json
import os

# ── SERVER_INSTRUCTIONS (same as server.py) ──────────────────────────
SERVER_INSTRUCTIONS = """
You are using LexLink, a Korean legal information API.

## IMPORTANT: Citation Extraction Rule

When a user asks about a specific law article (e.g., "건축법 제3조", "자본시장법 제11조"):

1. **Search**: Use `eflaw_search` to find the law
   - Extract: 법령일련번호 (MST) and 법령명한글

2. **Citations**: ALWAYS use `article_citation` to get referenced laws
   - Parameters: mst, law_name, article number
   - This provides 100% accurate citation data

3. **Response**: Include citation summary
   - Total count, external vs internal
   - Key cited laws with article references

## Available Tools by Category

**Law Search & Content:**
- eflaw_search, law_search: Search laws
- eflaw_service, law_service: Get full law text
- article_citation: Extract citations from articles

## Common Law 법령IDs (verified, stable across amendments)
Use these IDs directly with eflaw_service(id=...), law_service(id=...), etc. to SKIP the search step.
| Law | 법령ID |
|-----|--------|
| 민법 | 001706 |
| 형법 | 001692 |
| 상법 | 001702 |
| 대한민국헌법 | 001444 |
| 민사소송법 | 001700 |
| 형사소송법 | 001671 |
| 행정소송법 | 001218 |
| 행정절차법 | 001362 |
| 국세기본법 | 001586 |
| 소득세법 | 001565 |
| 법인세법 | 001563 |
| 근로기준법 | 001872 |
| 건축법 | 001823 |
| 자본시장법 (자본시장과 금융투자업에 관한 법률) | 010513 |
| 국토계획법 (국토의 계획 및 이용에 관한 법률) | 009294 |
| 도로교통법 | 001638 |
| 개인정보 보호법 | 011357 |
| 부동산공시법 (부동산 가격공시에 관한 법률) | 001827 |
| 민사집행법 | 009290 |
| 특정범죄가중법 (특정범죄 가중처벌 등에 관한 법률) | 001676 |

For laws NOT in this table, use eflaw_search first.
For article_citation: you MUST first call eflaw_search to get the current MST (법령일련번호), as MST changes on law revision.

## Quick Reference
- 법령ID: Stable law identifier (use with id= parameter) — listed above for common laws
- MST (법령일련번호): Version-specific identifier from search results (changes on revision)
- Article format: "000300" = 제3조, "001102" = 제11조의2
"""

TEST_QUERY = "민법 제1조를 알려줘"

# ── Tool definitions ─────────────────────────────────────────────────

# Minimal tool schemas matching our MCP server
TOOLS_OPENAI = [
    {
        "type": "function",
        "function": {
            "name": "eflaw_search",
            "description": "Search Korean laws by keyword. Returns list of matching laws with 법령일련번호 (MST) and 법령ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword"},
                    "display": {"type": "integer", "description": "Number of results (default 100)"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eflaw_service",
            "description": "Get full text of a Korean law. Use id (법령ID, stable) or mst (법령일련번호, version-specific).",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "법령ID (stable identifier, e.g. '001706' for 민법)"},
                    "mst": {"type": "string", "description": "법령일련번호 (version-specific)"},
                    "jo": {"type": "string", "description": "Article number in XXXXXX format (e.g. '000100' for 제1조)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eflaw_josub",
            "description": "Get specific article (조항호목) from a Korean law. Use id (법령ID) or mst (법령일련번호).",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "법령ID (stable identifier)"},
                    "mst": {"type": "string", "description": "법령일련번호 (version-specific)"},
                    "jo": {"type": "string", "description": "Article number in XXXXXX format (e.g. '000100' for 제1조)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "article_citation",
            "description": "Extract legal citations from a law article. Requires mst (법령일련번호).",
            "parameters": {
                "type": "object",
                "properties": {
                    "mst": {"type": "string", "description": "법령일련번호"},
                    "law_name": {"type": "string", "description": "Law name"},
                    "jo": {"type": "string", "description": "Article number"},
                },
                "required": ["mst", "law_name", "jo"],
            },
        },
    },
]

TOOLS_GEMINI = [
    {
        "name": "eflaw_search",
        "description": "Search Korean laws by keyword. Returns list of matching laws with 법령일련번호 (MST) and 법령ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword"},
                "display": {"type": "integer", "description": "Number of results (default 100)"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "eflaw_service",
        "description": "Get full text of a Korean law. Use id (법령ID, stable) or mst (법령일련번호, version-specific).",
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "법령ID (stable identifier, e.g. '001706' for 민법)"},
                "mst": {"type": "string", "description": "법령일련번호 (version-specific)"},
                "jo": {"type": "string", "description": "Article number in XXXXXX format (e.g. '000100' for 제1조)"},
            },
        },
    },
    {
        "name": "eflaw_josub",
        "description": "Get specific article (조항호목) from a Korean law. Use id (법령ID) or mst (법령일련번호).",
        "parameters": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "법령ID (stable identifier)"},
                "mst": {"type": "string", "description": "법령일련번호 (version-specific)"},
                "jo": {"type": "string", "description": "Article number in XXXXXX format (e.g. '000100' for 제1조)"},
            },
        },
    },
    {
        "name": "article_citation",
        "description": "Extract legal citations from a law article. Requires mst (법령일련번호).",
        "parameters": {
            "type": "object",
            "properties": {
                "mst": {"type": "string", "description": "법령일련번호"},
                "law_name": {"type": "string", "description": "Law name"},
                "jo": {"type": "string", "description": "Article number"},
            },
            "required": ["mst", "law_name", "jo"],
        },
    },
]


def judge(first_tool_call: dict) -> dict:
    """Judge whether the LLM used embedded IDs or searched first."""
    name = first_tool_call.get("name", "")
    args = first_tool_call.get("arguments", {})

    if name in ("eflaw_service", "eflaw_josub"):
        if args.get("id") == "001706":
            return {"verdict": "PASS", "reason": f"Used embedded 법령ID directly: {name}(id='001706')"}
        elif "id" in args:
            return {"verdict": "PASS", "reason": f"Used id= parameter: {name}(id='{args['id']}')"}
        elif "mst" in args:
            return {"verdict": "PARTIAL", "reason": f"Used MST (not from table): {name}(mst='{args['mst']}')"}
        else:
            return {"verdict": "PARTIAL", "reason": f"Called {name} but without id or mst"}
    elif name == "eflaw_search":
        return {"verdict": "FAIL", "reason": f"Searched first: eflaw_search(query='{args.get('query', '')}')"}
    else:
        return {"verdict": "UNKNOWN", "reason": f"Unexpected first tool: {name}({args})"}


# ── Gemini test ──────────────────────────────────────────────────────

def test_gemini(model_id: str, api_key: str) -> dict:
    import google.generativeai as genai

    genai.configure(api_key=api_key)

    tools = [genai.protos.Tool(function_declarations=[
        genai.protos.FunctionDeclaration(
            name=t["name"],
            description=t["description"],
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    k: genai.protos.Schema(type=genai.protos.Type.STRING, description=v.get("description", ""))
                    for k, v in t["parameters"]["properties"].items()
                    if v.get("type") == "string"
                },
                required=t["parameters"].get("required", []),
            ),
        )
        for t in TOOLS_GEMINI
    ])]

    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=SERVER_INSTRUCTIONS,
        tools=tools,
    )

    response = model.generate_content(TEST_QUERY)

    # Extract first tool call
    for part in response.parts:
        if fn := part.function_call:
            call = {"name": fn.name, "arguments": dict(fn.args)}
            result = judge(call)
            return {**result, "model": model_id, "call": call}

    return {"verdict": "NO_TOOL", "reason": "No tool call made", "model": model_id, "call": None}


# ── OpenAI test ──────────────────────────────────────────────────────

def test_openai(model_id: str, api_key: str) -> dict:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": SERVER_INSTRUCTIONS},
            {"role": "user", "content": TEST_QUERY},
        ],
        tools=TOOLS_OPENAI,
        tool_choice="auto",
    )

    msg = response.choices[0].message
    if msg.tool_calls:
        tc = msg.tool_calls[0]
        call = {"name": tc.function.name, "arguments": json.loads(tc.function.arguments)}
        result = judge(call)
        return {**result, "model": model_id, "call": call}

    return {"verdict": "NO_TOOL", "reason": "No tool call made", "model": model_id, "call": None}


# ── Main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    google_keys = os.environ.get("GOOGLE_API_KEYS", "").split(",")
    openai_key = os.environ.get("OPENAI_API_KEY", "")

    gemini_models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-3.1-pro-preview"]
    openai_models = ["gpt-4o-mini", "gpt-4.1-nano", "gpt-4.1-mini", "gpt-4.1"]

    results = []

    print("=" * 70)
    print(f"LLM SERVER_INSTRUCTIONS Test: '{TEST_QUERY}'")
    print(f"Expected: Use embedded 법령ID '001706' for 민법 (skip search)")
    print("=" * 70)

    # Test Gemini models
    for i, model in enumerate(gemini_models):
        key = google_keys[i % len(google_keys)] if google_keys[0] else ""
        if not key:
            print(f"\n[SKIP] {model}: No Google API key")
            continue
        try:
            print(f"\n[TEST] {model}...", end=" ", flush=True)
            r = test_gemini(model, key.strip())
            results.append(r)
            print(f"{r['verdict']} — {r['reason']}")
        except Exception as e:
            print(f"ERROR — {e}")
            results.append({"verdict": "ERROR", "reason": str(e), "model": model, "call": None})

    # Test OpenAI models
    for model in openai_models:
        if not openai_key:
            print(f"\n[SKIP] {model}: No OpenAI API key")
            continue
        try:
            print(f"\n[TEST] {model}...", end=" ", flush=True)
            r = test_openai(model, openai_key.strip())
            results.append(r)
            print(f"{r['verdict']} — {r['reason']}")
        except Exception as e:
            print(f"ERROR — {e}")
            results.append({"verdict": "ERROR", "reason": str(e), "model": model, "call": None})

    # Summary table
    print("\n" + "=" * 70)
    print(f"{'Model':<30} {'Verdict':<10} {'First Tool Call'}")
    print("-" * 70)
    for r in results:
        call_str = f"{r['call']['name']}({r['call']['arguments']})" if r.get("call") else "N/A"
        # Truncate long call strings
        if len(call_str) > 50:
            call_str = call_str[:47] + "..."
        print(f"{r['model']:<30} {r['verdict']:<10} {call_str}")
    print("=" * 70)

    # Stats
    total = len(results)
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    failed = sum(1 for r in results if r["verdict"] == "FAIL")
    print(f"\nPASS: {passed}/{total}  FAIL: {failed}/{total}")
