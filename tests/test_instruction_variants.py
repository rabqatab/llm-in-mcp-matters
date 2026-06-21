"""
Enhanced LLM Instruction Adherence Test — A/B testing instruction variants.

Tests WHY LLMs fail to use embedded law IDs and which instruction modifications
improve adherence. Based on GPT-5.2 analysis of verify-first policies, table trust,
and slot-filling errors.

6 conditions × 6 models × 20 rounds = 720 API calls

Conditions:
  A. baseline       — current SERVER_INSTRUCTIONS
  B. strong_directive — CRITICAL/MUST language before table
  C. fewshot         — concrete tool call example after table
  D. tool_hint       — eflaw_search description says "check instructions first"
  E. combined        — B + C + D all together
  F. no_search       — eflaw_search removed from tools (diagnostic)

Models (chosen to cover each failure tier):
  gemini-2.0-flash     (16% baseline — unreliable)
  gemini-3-flash-preview (0% baseline — non-adherent)
  gpt-4.1-mini         (4% + 38% OTHER — misuse)
  gpt-5                (0% baseline — non-adherent)
  gpt-5.2              (14% baseline — unreliable)
  gpt-4.1              (100% baseline — control)
"""

import copy
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ── Base SERVER_INSTRUCTIONS ─────────────────────────────────────────

INSTRUCTIONS_BASE = """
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

# ── Condition B: Strong directive ────────────────────────────────────

STRONG_DIRECTIVE_INSERT = """
## CRITICAL: Use Cached 법령IDs — DO NOT Search for Listed Laws

For any law listed in the table below, you MUST call eflaw_service(id=...) or eflaw_josub(id=...) directly using the cached 법령ID.
DO NOT call eflaw_search for these laws. The IDs are verified and stable.
Only use eflaw_search for laws NOT in this table.

"""

# ── Condition C: Few-shot example ────────────────────────────────────

FEWSHOT_INSERT = """
### Example (FOLLOW THIS PATTERN)
User: "민법 제3조를 알려줘"
→ Correct: `eflaw_josub(id="001706", jo="000300")` — uses cached 법령ID, skips search
→ Wrong: `eflaw_search(query="민법")` — unnecessary search for a listed law

User: "형법 제1조를 알려줘"
→ Correct: `eflaw_service(id="001692", jo="000100")` — uses cached 법령ID directly

"""

# ── Build instruction variants ───────────────────────────────────────

def build_instructions(condition: str) -> str:
    """Build SERVER_INSTRUCTIONS for each experimental condition."""
    base = INSTRUCTIONS_BASE

    if condition == "baseline":
        return base

    if condition == "strong_directive":
        # Insert strong directive BEFORE the table section
        return base.replace(
            "## Common Law 법령IDs",
            STRONG_DIRECTIVE_INSERT + "## Common Law 법령IDs"
        )

    if condition == "fewshot":
        # Insert few-shot example AFTER the table, before Quick Reference
        return base.replace(
            "## Quick Reference",
            FEWSHOT_INSERT + "## Quick Reference"
        )

    if condition == "tool_hint":
        # Instructions unchanged; tool descriptions modified separately
        return base

    if condition == "combined":
        result = base.replace(
            "## Common Law 법령IDs",
            STRONG_DIRECTIVE_INSERT + "## Common Law 법령IDs"
        )
        result = result.replace(
            "## Quick Reference",
            FEWSHOT_INSERT + "## Quick Reference"
        )
        return result

    if condition == "no_search":
        # Remove mention of eflaw_search from instructions
        result = base.replace(
            "1. **Search**: Use `eflaw_search` to find the law\n"
            "   - Extract: 법령일련번호 (MST) and 법령명한글\n",
            "1. **Lookup**: Use the cached 법령ID table below to find the law ID\n"
        )
        result = result.replace(
            "- eflaw_search, law_search: Search laws\n",
            ""
        )
        result = result.replace(
            "For laws NOT in this table, use eflaw_search first.\n",
            ""
        )
        result = result.replace(
            "For article_citation: you MUST first call eflaw_search to get the current MST (법령일련번호), as MST changes on law revision.\n",
            ""
        )
        return result

    return base


# ── Tool definitions ─────────────────────────────────────────────────

SEARCH_DESC_DEFAULT = "Search Korean laws by keyword. Returns list of matching laws with 법령일련번호 (MST) and 법령ID."
SEARCH_DESC_HINT = (
    "Search Korean laws by keyword. "
    "IMPORTANT: Before using this tool, check the 법령ID table in your instructions. "
    "If the law is listed there, use eflaw_service(id=...) directly instead. "
    "Only use this tool for laws NOT in the cached table."
)


def get_tools_openai(condition: str) -> list:
    tools = [
        {
            "type": "function",
            "function": {
                "name": "eflaw_search",
                "description": SEARCH_DESC_HINT if condition in ("tool_hint", "combined") else SEARCH_DESC_DEFAULT,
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
    if condition == "no_search":
        tools = [t for t in tools if t["function"]["name"] != "eflaw_search"]
    return tools


def get_tools_gemini(condition: str) -> list:
    tools = [
        {
            "name": "eflaw_search",
            "description": SEARCH_DESC_HINT if condition in ("tool_hint", "combined") else SEARCH_DESC_DEFAULT,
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
    if condition == "no_search":
        tools = [t for t in tools if t["name"] != "eflaw_search"]
    return tools


TEST_QUERY = "민법 제1조를 알려줘"


# ── Judging ──────────────────────────────────────────────────────────

def judge(first_tool_call: dict) -> tuple[str, dict]:
    """Returns (verdict, raw_call) for richer analysis."""
    name = first_tool_call.get("name", "")
    args = first_tool_call.get("arguments", {})

    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == "001706":
        return "PASS", first_tool_call
    elif name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "PASS", first_tool_call  # correct tool, any id (might be wrong ID but right pattern)
    elif name == "eflaw_search":
        return "FAIL", first_tool_call
    else:
        return "OTHER", first_tool_call


# ── API callers ──────────────────────────────────────────────────────

def call_gemini(model_id: str, api_key: str, condition: str) -> tuple[str, dict]:
    import google.generativeai as genai
    genai.configure(api_key=api_key)

    tool_defs = get_tools_gemini(condition)
    instructions = build_instructions(condition)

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
        for t in tool_defs
    ])]

    model = genai.GenerativeModel(model_name=model_id, system_instruction=instructions, tools=tools)
    response = model.generate_content(TEST_QUERY)

    for part in response.parts:
        if fn := part.function_call:
            return judge({"name": fn.name, "arguments": dict(fn.args)})
    return "NO_TOOL", {}


def call_openai(model_id: str, api_key: str, condition: str) -> tuple[str, dict]:
    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    tools = get_tools_openai(condition)
    instructions = build_instructions(condition)

    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": TEST_QUERY},
        ],
        tools=tools,
        tool_choice="auto",
    )

    msg = response.choices[0].message
    if msg.tool_calls:
        tc = msg.tool_calls[0]
        return judge({"name": tc.function.name, "arguments": json.loads(tc.function.arguments)})
    return "NO_TOOL", {}


# ── Batch runner ─────────────────────────────────────────────────────

def run_condition(model_id: str, provider: str, condition: str,
                  api_keys: list, rounds: int = 20) -> dict:
    """Run N rounds for a model+condition, return counts + raw data."""
    counts = {"PASS": 0, "FAIL": 0, "OTHER": 0, "NO_TOOL": 0, "ERROR": 0}
    raw_calls = []

    def single_call(i):
        key = api_keys[i % len(api_keys)]
        try:
            if provider == "gemini":
                verdict, raw = call_gemini(model_id, key, condition)
            else:
                verdict, raw = call_openai(model_id, key, condition)
            return verdict, raw
        except Exception as e:
            err = str(e)
            if "429" in err or "rate" in err.lower():
                time.sleep(5)
                try:
                    if provider == "gemini":
                        return call_gemini(model_id, key, condition)
                    else:
                        return call_openai(model_id, key, condition)
                except:
                    return "ERROR", {"error": str(e)}
            return "ERROR", {"error": err}

    max_workers = min(5, len(api_keys)) if provider == "gemini" else 3
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(single_call, i): i for i in range(rounds)}
        for future in as_completed(futures):
            result = future.result()
            verdict, raw = result
            counts[verdict] += 1
            raw_calls.append({"verdict": verdict, "call": raw})

    return {"counts": counts, "raw": raw_calls}


# ── Main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    ROUNDS = 20

    google_keys = [k.strip() for k in os.environ.get("GOOGLE_API_KEYS", "").split(",") if k.strip()]
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    CONDITIONS = ["baseline", "strong_directive", "fewshot", "tool_hint", "combined", "no_search"]

    MODELS = [
        ("gemini-2.0-flash", "gemini"),
        ("gemini-3-flash-preview", "gemini"),
        ("gpt-4.1-mini", "openai"),
        ("gpt-5", "openai"),
        ("gpt-5.2", "openai"),
        ("gpt-4.1", "openai"),
    ]

    all_results = {}  # (model, condition) -> {counts, raw}

    print("=" * 100)
    print(f"Enhanced LLM Instruction Adherence Test — {ROUNDS} rounds × {len(CONDITIONS)} conditions × {len(MODELS)} models")
    print(f"Total API calls: {ROUNDS * len(CONDITIONS) * len(MODELS)}")
    print(f"Query: '{TEST_QUERY}'")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    for model_id, provider in MODELS:
        keys = google_keys if provider == "gemini" else [openai_key]
        if not keys or not keys[0]:
            print(f"\n[SKIP] {model_id}: No API key")
            continue

        for condition in CONDITIONS:
            label = f"{model_id} / {condition}"
            print(f"\n[TEST] {label} ({ROUNDS} rounds)...", flush=True)

            result = run_condition(model_id, provider, condition, keys, ROUNDS)
            all_results[(model_id, condition)] = result

            c = result["counts"]
            valid = ROUNDS - c["ERROR"]
            pct = f"{100 * c['PASS'] // valid}%" if valid else "N/A"
            print(f"  => PASS={c['PASS']} FAIL={c['FAIL']} OTHER={c['OTHER']} ERR={c['ERROR']} | {pct}")

            # Show OTHER details if any
            others = [r for r in result["raw"] if r["verdict"] == "OTHER"]
            if others:
                for o in others[:3]:
                    print(f"     OTHER: {o['call'].get('name', '?')}({json.dumps(o['call'].get('arguments', {}), ensure_ascii=False)})")

    # ── Results matrix ───────────────────────────────────────────────

    print("\n\n" + "=" * 100)
    print("RESULTS MATRIX (Pass Rate %)")
    print("=" * 100)

    # Header
    header = f"{'Model':<25}"
    for cond in CONDITIONS:
        header += f" {cond:>16}"
    print(header)
    print("-" * 100)

    for model_id, _ in MODELS:
        row = f"{model_id:<25}"
        for cond in CONDITIONS:
            key = (model_id, cond)
            if key in all_results:
                c = all_results[key]["counts"]
                valid = ROUNDS - c["ERROR"]
                if valid:
                    pct = 100 * c["PASS"] / valid
                    row += f" {pct:>15.0f}%"
                else:
                    row += f" {'ERR':>16}"
            else:
                row += f" {'SKIP':>16}"
        print(row)

    print("=" * 100)

    # ── Delta analysis (improvement over baseline) ───────────────────

    print("\n\n" + "=" * 100)
    print("DELTA vs BASELINE (percentage point change)")
    print("=" * 100)

    header = f"{'Model':<25}"
    for cond in CONDITIONS[1:]:  # skip baseline
        header += f" {cond:>16}"
    print(header)
    print("-" * 100)

    for model_id, _ in MODELS:
        baseline_key = (model_id, "baseline")
        if baseline_key not in all_results:
            continue
        bc = all_results[baseline_key]["counts"]
        bv = ROUNDS - bc["ERROR"]
        base_pct = 100 * bc["PASS"] / bv if bv else 0

        row = f"{model_id:<25}"
        for cond in CONDITIONS[1:]:
            key = (model_id, cond)
            if key in all_results:
                c = all_results[key]["counts"]
                valid = ROUNDS - c["ERROR"]
                if valid:
                    pct = 100 * c["PASS"] / valid
                    delta = pct - base_pct
                    sign = "+" if delta > 0 else ""
                    row += f" {sign}{delta:>14.0f}pp"
                else:
                    row += f" {'ERR':>16}"
            else:
                row += f" {'SKIP':>16}"
        print(row)

    print("=" * 100)

    # ── OTHER call analysis ──────────────────────────────────────────

    print("\n\n" + "=" * 100)
    print("OTHER CALL ANALYSIS (misuse patterns)")
    print("=" * 100)

    for (model_id, cond), result in all_results.items():
        others = [r for r in result["raw"] if r["verdict"] == "OTHER"]
        if others:
            print(f"\n{model_id} / {cond}: {len(others)} OTHER calls")
            for o in others:
                call = o["call"]
                print(f"  {call.get('name', '?')}({json.dumps(call.get('arguments', {}), ensure_ascii=False)})")

    # ── Save raw data ────────────────────────────────────────────────

    raw_output = {}
    for (model_id, cond), result in all_results.items():
        raw_output[f"{model_id}/{cond}"] = {
            "counts": result["counts"],
            "raw_calls": result["raw"],
        }

    output_path = "tests/instruction_variants_results.json"
    with open(output_path, "w") as f:
        json.dump(raw_output, f, indent=2, ensure_ascii=False)
    print(f"\nRaw data saved to {output_path}")

    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
