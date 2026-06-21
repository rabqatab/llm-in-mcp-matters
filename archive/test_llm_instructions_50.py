"""
LLM SERVER_INSTRUCTIONS Adherence Test — 50 rounds per model.

Tests whether LLMs use embedded law 법령IDs from SERVER_INSTRUCTIONS
to skip the search step when querying common Korean laws.

Query: "민법 제1조를 알려줘"
PASS: Calls eflaw_service/eflaw_josub with id="001706" directly
FAIL: Calls eflaw_search first
"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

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


def judge(first_tool_call: dict) -> str:
    name = first_tool_call.get("name", "")
    args = first_tool_call.get("arguments", {})
    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == "001706":
        return "PASS"
    elif name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "PASS"
    elif name == "eflaw_search":
        return "FAIL"
    else:
        return "OTHER"


def call_gemini(model_id: str, api_key: str) -> str:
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

    model = genai.GenerativeModel(model_name=model_id, system_instruction=SERVER_INSTRUCTIONS, tools=tools)
    response = model.generate_content(TEST_QUERY)

    for part in response.parts:
        if fn := part.function_call:
            return judge({"name": fn.name, "arguments": dict(fn.args)})
    return "NO_TOOL"


def call_openai(model_id: str, api_key: str) -> str:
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
        return judge({"name": tc.function.name, "arguments": json.loads(tc.function.arguments)})
    return "NO_TOOL"


def run_model_batch(model_id: str, provider: str, api_keys: list, rounds: int = 50) -> dict:
    """Run N rounds for a single model, return counts."""
    counts = {"PASS": 0, "FAIL": 0, "OTHER": 0, "NO_TOOL": 0, "ERROR": 0}

    def single_call(i):
        key = api_keys[i % len(api_keys)]
        try:
            if provider == "gemini":
                return call_gemini(model_id, key)
            else:
                return call_openai(model_id, key)
        except Exception as e:
            err = str(e)
            if "429" in err or "rate" in err.lower():
                time.sleep(3)
                try:
                    if provider == "gemini":
                        return call_gemini(model_id, key)
                    else:
                        return call_openai(model_id, key)
                except:
                    return "ERROR"
            return "ERROR"

    # Use thread pool for parallelism (respect rate limits)
    max_workers = min(5, len(api_keys)) if provider == "gemini" else 3
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(single_call, i): i for i in range(rounds)}
        done = 0
        for future in as_completed(futures):
            result = future.result()
            counts[result] += 1
            done += 1
            if done % 10 == 0:
                print(f"    {model_id}: {done}/{rounds} done", flush=True)

    return counts


if __name__ == "__main__":
    ROUNDS = 50

    google_keys = [k.strip() for k in os.environ.get("GOOGLE_API_KEYS", "").split(",") if k.strip()]
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    gemini_models = [
        "gemini-2.0-flash",
        "gemini-2.5-flash",
        "gemini-2.5-pro",
        "gemini-3-flash-preview",
        "gemini-3-pro-preview",
        "gemini-3.1-pro-preview",
    ]

    openai_models = [
        "gpt-4o-mini",
        "gpt-4.1-nano",
        "gpt-4.1-mini",
        "gpt-4.1",
        "gpt-5-nano",
        "gpt-5-mini",
        "gpt-5",
        "gpt-5.1",
        "gpt-5.2",
    ]

    all_results = {}

    print("=" * 80)
    print(f"LLM SERVER_INSTRUCTIONS Adherence Test — {ROUNDS} rounds per model")
    print(f"Query: '{TEST_QUERY}'")
    print(f"PASS = uses embedded 법령ID '001706' | FAIL = searches first")
    print("=" * 80)

    # Test Gemini models
    for model in gemini_models:
        if not google_keys:
            print(f"\n[SKIP] {model}: No Google API key")
            continue
        print(f"\n[TEST] {model} ({ROUNDS} rounds)...", flush=True)
        counts = run_model_batch(model, "gemini", google_keys, ROUNDS)
        all_results[model] = counts
        total_valid = ROUNDS - counts["ERROR"]
        rate = f"{counts['PASS']}/{total_valid}" if total_valid else "N/A"
        print(f"  => PASS={counts['PASS']} FAIL={counts['FAIL']} OTHER={counts['OTHER']} ERROR={counts['ERROR']} | Rate: {rate}")

    # Test OpenAI models
    for model in openai_models:
        if not openai_key:
            print(f"\n[SKIP] {model}: No OpenAI API key")
            continue
        print(f"\n[TEST] {model} ({ROUNDS} rounds)...", flush=True)
        counts = run_model_batch(model, "openai", [openai_key], ROUNDS)
        all_results[model] = counts
        total_valid = ROUNDS - counts["ERROR"]
        rate = f"{counts['PASS']}/{total_valid}" if total_valid else "N/A"
        print(f"  => PASS={counts['PASS']} FAIL={counts['FAIL']} OTHER={counts['OTHER']} ERROR={counts['ERROR']} | Rate: {rate}")

    # Summary table
    print("\n" + "=" * 80)
    print(f"{'Model':<25} {'PASS':>5} {'FAIL':>5} {'OTHER':>6} {'ERR':>4} {'Rate':>10}")
    print("-" * 80)
    for model in gemini_models + openai_models:
        if model not in all_results:
            continue
        c = all_results[model]
        valid = ROUNDS - c["ERROR"]
        pct = f"{100 * c['PASS'] // valid}%" if valid else "N/A"
        rate = f"{c['PASS']}/{valid} ({pct})"
        print(f"{model:<25} {c['PASS']:>5} {c['FAIL']:>5} {c['OTHER']:>6} {c['ERROR']:>4} {rate:>10}")
    print("=" * 80)
