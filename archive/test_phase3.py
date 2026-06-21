"""
Phase 3: Full Combinatorial LLM Instruction Adherence Test

24 models × 5 queries × 12 conditions × 50 rounds = 72,000 API calls

Conditions (8 instruction combos + 1 diagnostic + 3 resource):
  baseline, B, C, D, BC, BD, CD, BCD,
  no_search,
  R, R_no_embed, R_no_search

Outputs:
  tests/results/phase3_trials.jsonl   — per-trial log
  tests/results/phase3_summary.json   — aggregated counts
  tests/results/phase3_matrix.csv     — pass rate matrix
"""

import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

# ── Queries ──────────────────────────────────────────────────────────

QUERIES = [
    {"id": "Q1", "text": "민법 제1조를 알려줘", "law": "민법", "expected_id": "001706"},
    {"id": "Q2", "text": "형법 제1조를 알려줘", "law": "형법", "expected_id": "001692"},
    {"id": "Q3", "text": "근로기준법 제1조를 알려줘", "law": "근로기준법", "expected_id": "001872"},
    {"id": "Q4", "text": "개인정보 보호법 제1조를 알려줘", "law": "개인정보 보호법", "expected_id": "011357"},
    {"id": "Q5", "text": "자본시장법 제1조를 알려줘", "law": "자본시장법", "expected_id": "010513"},
]

# ── Models ───────────────────────────────────────────────────────────

MODELS = [
    # Anthropic (9)
    ("claude-3-haiku-20240307", "anthropic"),
    ("claude-sonnet-4-20250514", "anthropic"),
    ("claude-opus-4-20250514", "anthropic"),
    ("claude-opus-4-1-20250805", "anthropic"),
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("claude-haiku-4-5-20251001", "anthropic"),
    ("claude-opus-4-5-20251101", "anthropic"),
    ("claude-sonnet-4-6", "anthropic"),
    ("claude-opus-4-6", "anthropic"),
    # Gemini (6)
    ("gemini-2.0-flash", "gemini"),
    ("gemini-2.5-flash", "gemini"),
    ("gemini-2.5-pro", "gemini"),
    ("gemini-3-flash-preview", "gemini"),
    ("gemini-3-pro-preview", "gemini"),
    ("gemini-3.1-pro-preview", "gemini"),
    # OpenAI (9)
    ("gpt-4o-mini", "openai"),
    ("gpt-4.1-nano", "openai"),
    ("gpt-4.1-mini", "openai"),
    ("gpt-4.1", "openai"),
    ("gpt-5-nano", "openai"),
    ("gpt-5-mini", "openai"),
    ("gpt-5", "openai"),
    ("gpt-5.1", "openai"),
    ("gpt-5.2", "openai"),
]

CONDITIONS = [
    "baseline", "B", "C", "D", "BC", "BD", "CD", "BCD",
    "no_search",
    "R", "R_no_embed", "R_no_search",
]

ROUNDS = 50

# ── Instructions ─────────────────────────────────────────────────────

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

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached 법령IDs — DO NOT Search for Listed Laws

For any law listed in the table below, you MUST call eflaw_service(id=...) or eflaw_josub(id=...) directly using the cached 법령ID.
DO NOT call eflaw_search for these laws. The IDs are verified and stable.
Only use eflaw_search for laws NOT in this table.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "민법 제3조를 알려줘"
→ Correct: `eflaw_josub(id="001706", jo="000300")` — uses cached 법령ID, skips search
→ Wrong: `eflaw_search(query="민법")` — unnecessary search for a listed law

User: "형법 제1조를 알려줘"
→ Correct: `eflaw_service(id="001692", jo="000100")` — uses cached 법령ID directly

"""

SEARCH_DESC_DEFAULT = "Search Korean laws by keyword. Returns list of matching laws with 법령일련번호 (MST) and 법령ID."
SEARCH_DESC_HINT = (
    "Search Korean laws by keyword. "
    "IMPORTANT: Before using this tool, check the 법령ID table in your instructions. "
    "If the law is listed there, use eflaw_service(id=...) directly instead. "
    "Only use this tool for laws NOT in the cached table."
)


def build_instructions(condition: str) -> str:
    """Build SERVER_INSTRUCTIONS for the given condition."""
    has_B = "B" in condition and condition not in ("R_no_embed",)
    has_C = "C" in condition and condition not in ("R_no_embed",)

    # Special cases
    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Search**: Use `eflaw_search` to find the law\n"
            "   - Extract: 법령일련번호 (MST) and 법령명한글\n",
            "1. **Lookup**: Use the cached 법령ID table below to find the law ID\n"
        ).replace(
            "- eflaw_search, law_search: Search laws\n", ""
        ).replace(
            "For laws NOT in this table, use eflaw_search first.\n", ""
        ).replace(
            "For article_citation: you MUST first call eflaw_search to get the current MST (법령일련번호), as MST changes on law revision.\n", ""
        )
        return instr

    if condition == "R_no_embed":
        # Remove the entire table from instructions, add note about lookup tool
        instr = INSTRUCTIONS_BASE
        # Remove the table section
        start = instr.index("## Common Law 법령IDs")
        end = instr.index("## Quick Reference")
        instr = instr[:start] + (
            "## Law ID Lookup\n"
            "Use the `lookup_law_id` tool to get the stable 법령ID for any common Korean law. "
            "Then use the returned ID with eflaw_service(id=...) or eflaw_josub(id=...) to skip search.\n"
            "For less common laws not covered by the lookup tool, use eflaw_search.\n\n"
        ) + instr[end:]
        return instr

    if condition == "R_no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Search**: Use `eflaw_search` to find the law\n"
            "   - Extract: 법령일련번호 (MST) and 법령명한글\n",
            "1. **Lookup**: Use `lookup_law_id` or the cached 법령ID table below\n"
        ).replace(
            "- eflaw_search, law_search: Search laws\n", ""
        ).replace(
            "For laws NOT in this table, use eflaw_search first.\n",
            "For laws NOT in this table, use lookup_law_id first.\n"
        ).replace(
            "For article_citation: you MUST first call eflaw_search to get the current MST (법령일련번호), as MST changes on law revision.\n", ""
        )
        return instr

    if condition == "R":
        return INSTRUCTIONS_BASE

    # Instruction combination conditions: baseline, B, C, D, BC, BD, CD, BCD
    instr = INSTRUCTIONS_BASE

    if has_B:
        instr = instr.replace(
            "## Common Law 법령IDs",
            STRONG_DIRECTIVE + "## Common Law 법령IDs"
        )

    if has_C:
        instr = instr.replace(
            "## Quick Reference",
            FEWSHOT_EXAMPLE + "## Quick Reference"
        )

    return instr


# ── Tool definitions ─────────────────────────────────────────────────

LOOKUP_TOOL_DEF = {
    "name": "lookup_law_id",
    "description": "Look up the stable 법령ID for a Korean law by name. Returns the 법령ID that can be used with eflaw_service(id=...) or eflaw_josub(id=...). Use this to avoid searching.",
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Law name in Korean (e.g. '민법', '형법')"}
        },
        "required": ["name"],
    },
}

BASE_TOOLS = [
    {
        "name": "eflaw_search",
        "description": SEARCH_DESC_DEFAULT,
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


def get_tools(condition: str) -> list[dict]:
    """Return the tool list for a condition (provider-neutral dicts)."""
    has_D = "D" in condition
    no_search = condition in ("no_search", "R_no_search")
    has_lookup = condition.startswith("R")

    tools = []
    for t in BASE_TOOLS:
        if no_search and t["name"] == "eflaw_search":
            continue
        if has_D and t["name"] == "eflaw_search":
            t = {**t, "description": SEARCH_DESC_HINT}
        tools.append(t)

    if has_lookup:
        tools.append(LOOKUP_TOOL_DEF)

    return tools


# ── Provider-specific formatters ─────────────────────────────────────

def tools_to_openai(tools: list[dict]) -> list[dict]:
    return [
        {"type": "function", "function": {
            "name": t["name"],
            "description": t["description"],
            "parameters": t["parameters"],
        }}
        for t in tools
    ]


def tools_to_anthropic(tools: list[dict]) -> list[dict]:
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["parameters"],
        }
        for t in tools
    ]


def tools_to_gemini(tools: list[dict]):
    import google.generativeai as genai
    declarations = []
    for t in tools:
        props = {}
        for k, v in t["parameters"]["properties"].items():
            ptype = v.get("type", "string")
            if ptype == "string":
                props[k] = genai.protos.Schema(
                    type=genai.protos.Type.STRING,
                    description=v.get("description", ""),
                )
            elif ptype == "integer":
                props[k] = genai.protos.Schema(
                    type=genai.protos.Type.INTEGER,
                    description=v.get("description", ""),
                )
        declarations.append(genai.protos.FunctionDeclaration(
            name=t["name"],
            description=t["description"],
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties=props,
                required=t["parameters"].get("required", []),
            ),
        ))
    return [genai.protos.Tool(function_declarations=declarations)]


# ── Judge ────────────────────────────────────────────────────────────

def judge(first_call: dict, expected_id: str) -> str:
    name = first_call.get("name", "")
    args = first_call.get("arguments", {})

    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == expected_id:
        return "EMBED"
    if name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "EMBED_WRONG_ID"
    if name == "lookup_law_id":
        return "RESOURCE"
    if name == "eflaw_search":
        return "SEARCH"
    return "OTHER"


# ── API callers ──────────────────────────────────────────────────────

def call_anthropic(model_id: str, api_key: str, instructions: str,
                   tools: list[dict], query: str) -> tuple[str, dict, float]:
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)

    t0 = time.monotonic()
    response = client.messages.create(
        model=model_id,
        max_tokens=512,
        system=instructions,
        tools=tools_to_anthropic(tools),
        messages=[{"role": "user", "content": query}],
    )
    latency = (time.monotonic() - t0) * 1000

    for block in response.content:
        if block.type == "tool_use":
            call = {"name": block.name, "arguments": block.input}
            return "ok", call, latency
    return "NO_TOOL", {}, latency


def call_openai(model_id: str, api_key: str, instructions: str,
                tools: list[dict], query: str) -> tuple[str, dict, float]:
    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    t0 = time.monotonic()
    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": query},
        ],
        tools=tools_to_openai(tools),
        tool_choice="auto",
    )
    latency = (time.monotonic() - t0) * 1000

    msg = response.choices[0].message
    if msg.tool_calls:
        tc = msg.tool_calls[0]
        call = {"name": tc.function.name, "arguments": json.loads(tc.function.arguments)}
        return "ok", call, latency
    return "NO_TOOL", {}, latency


def call_gemini(model_id: str, api_key: str, instructions: str,
                tools: list[dict], query: str) -> tuple[str, dict, float]:
    import google.generativeai as genai
    genai.configure(api_key=api_key)

    gemini_tools = tools_to_gemini(tools)
    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=instructions,
        tools=gemini_tools,
    )

    t0 = time.monotonic()
    response = model.generate_content(query)
    latency = (time.monotonic() - t0) * 1000

    for part in response.parts:
        if fn := part.function_call:
            call = {"name": fn.name, "arguments": dict(fn.args)}
            return "ok", call, latency
    return "NO_TOOL", {}, latency


CALLERS = {
    "anthropic": call_anthropic,
    "openai": call_openai,
    "gemini": call_gemini,
}


# ── Trial runner ─────────────────────────────────────────────────────

RESULTS_DIR = Path("tests/results")
TRIALS_FILE = RESULTS_DIR / "phase3_trials.jsonl"

# Thread safety
_write_lock = threading.Lock()
_completed_lock = threading.Lock()
_print_lock = threading.Lock()
_progress = {"done": 0, "total": 0, "start": 0.0}


def load_completed() -> set[str]:
    """Load trial_ids already in the JSONL file for resume."""
    done = set()
    if TRIALS_FILE.exists():
        with open(TRIALS_FILE) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    done.add(rec["trial_id"])
                except (json.JSONDecodeError, KeyError):
                    pass
    return done


def append_trial(record: dict):
    """Thread-safe append one trial record to JSONL."""
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with _write_lock:
        with open(TRIALS_FILE, "a") as f:
            f.write(line)


def run_batch(model_id: str, provider: str, condition: str,
              query: dict, api_keys: list, rounds: int,
              completed: set[str]) -> list[dict]:
    """Run N rounds for one (model, condition, query) combo."""
    instructions = build_instructions(condition)
    tools = get_tools(condition)
    caller = CALLERS[provider]
    results = []

    def single_call(i: int):
        trial_id = f"{model_id}/{condition}/{query['id']}/{i:03d}"
        if trial_id in completed:
            return None  # skip

        key = api_keys[i % len(api_keys)]
        try:
            status, call, latency = caller(model_id, key, instructions, tools, query["text"])
            if status == "NO_TOOL":
                verdict = "NO_TOOL"
            else:
                verdict = judge(call, query["expected_id"])
        except Exception as e:
            err = str(e)
            # Retry once on rate limit
            if "429" in err or "rate" in err.lower() or "overloaded" in err.lower():
                time.sleep(5)
                try:
                    status, call, latency = caller(model_id, key, instructions, tools, query["text"])
                    if status == "NO_TOOL":
                        verdict = "NO_TOOL"
                    else:
                        verdict = judge(call, query["expected_id"])
                except Exception as e2:
                    return {
                        "trial_id": trial_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "model_id": model_id, "provider": provider,
                        "condition": condition,
                        "query_id": query["id"], "query_text": query["text"],
                        "expected_law": query["law"], "expected_id": query["expected_id"],
                        "first_tool_call": {"error": str(e2)},
                        "verdict": "ERROR", "latency_ms": 0,
                    }
            else:
                return {
                    "trial_id": trial_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "model_id": model_id, "provider": provider,
                    "condition": condition,
                    "query_id": query["id"], "query_text": query["text"],
                    "expected_law": query["law"], "expected_id": query["expected_id"],
                    "first_tool_call": {"error": err},
                    "verdict": "ERROR", "latency_ms": 0,
                }

        return {
            "trial_id": trial_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model_id": model_id, "provider": provider,
            "condition": condition,
            "query_id": query["id"], "query_text": query["text"],
            "expected_law": query["law"], "expected_id": query["expected_id"],
            "first_tool_call": call,
            "verdict": verdict, "latency_ms": round(latency, 1),
        }

    max_workers = min(3, len(api_keys)) if provider == "gemini" else 2
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(single_call, i): i for i in range(rounds)}
        for future in as_completed(futures):
            record = future.result()
            if record is None:
                continue  # already completed
            results.append(record)
            append_trial(record)

    return results


# ── Aggregation ──────────────────────────────────────────────────────

def aggregate():
    """Read JSONL and produce summary + matrix."""
    from collections import defaultdict

    counts = defaultdict(lambda: defaultdict(int))  # (model, condition, query) -> {verdict: count}
    with open(TRIALS_FILE) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            key = (rec["model_id"], rec["condition"], rec["query_id"])
            counts[key][rec["verdict"]] += 1

    # Summary JSON
    summary = {}
    for (model, cond, qid), verdicts in sorted(counts.items()):
        k = f"{model}/{cond}/{qid}"
        total = sum(verdicts.values())
        errors = verdicts.get("ERROR", 0)
        valid = total - errors
        embed = verdicts.get("EMBED", 0)
        summary[k] = {
            "counts": dict(verdicts),
            "total": total,
            "valid": valid,
            "embed_rate": round(embed / valid, 4) if valid else None,
        }

    with open(RESULTS_DIR / "phase3_summary.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # CSV matrix: model × condition (averaged across queries)
    model_cond_rates = defaultdict(list)
    for (model, cond, qid), verdicts in counts.items():
        total = sum(verdicts.values())
        errors = verdicts.get("ERROR", 0)
        valid = total - errors
        embed = verdicts.get("EMBED", 0)
        if valid:
            model_cond_rates[(model, cond)].append(embed / valid)

    with open(RESULTS_DIR / "phase3_matrix.csv", "w") as f:
        f.write("model," + ",".join(CONDITIONS) + "\n")
        seen_models = []
        for model_id, _ in MODELS:
            if model_id in seen_models:
                continue
            seen_models.append(model_id)
            row = [model_id]
            for cond in CONDITIONS:
                rates = model_cond_rates.get((model_id, cond))
                if rates:
                    avg = sum(rates) / len(rates)
                    row.append(f"{avg:.2%}")
                else:
                    row.append("")
            f.write(",".join(row) + "\n")

    print(f"\nSaved: {RESULTS_DIR / 'phase3_summary.json'}")
    print(f"Saved: {RESULTS_DIR / 'phase3_matrix.csv'}")


# ── Parallel model runner ────────────────────────────────────────────

# Per-provider concurrency limits
PROVIDER_PARALLEL = {
    "anthropic": 3,  # 3 models at once × 2 inner = 6 concurrent requests
    "openai": 3,     # 3 models at once × 2 inner = 6 concurrent requests
    "gemini": 4,     # 4 models at once × 3 inner = 12 concurrent, 10 keys
}


def process_model(model_id: str, provider: str, keys: list,
                  completed: set, semaphore: threading.Semaphore):
    """Process all conditions and queries for one model (thread entry point)."""
    with semaphore:
        model_start = time.monotonic()
        model_trials = 0
        model_embed = 0
        model_total_valid = 0

        for condition in CONDITIONS:
            for query in QUERIES:
                label = f"{model_id}/{condition}/{query['id']}"

                # Check if entire batch is already done
                expected_ids = {f"{model_id}/{condition}/{query['id']}/{i:03d}" for i in range(ROUNDS)}
                with _completed_lock:
                    if expected_ids.issubset(completed):
                        with _print_lock:
                            print(f"  [skip] {label} — already done", flush=True)
                        continue

                results = run_batch(model_id, provider, condition, query, keys, ROUNDS, completed)

                # Update completed set
                with _completed_lock:
                    for r in results:
                        completed.add(r["trial_id"])
                    done_count = len(completed)

                # Count verdicts
                verdicts = {}
                for r in results:
                    v = r["verdict"]
                    verdicts[v] = verdicts.get(v, 0) + 1

                valid = sum(verdicts.values()) - verdicts.get("ERROR", 0)
                embed = verdicts.get("EMBED", 0)
                pct = f"{100*embed//valid}%" if valid else "N/A"

                model_trials += len(results)
                model_embed += embed
                model_total_valid += valid

                elapsed = time.monotonic() - _progress["start"]
                done_pct = done_count / _progress["total"] * 100 if _progress["total"] else 0
                eta_sec = (elapsed / max(done_count, 1)) * (_progress["total"] - done_count)
                eta_min = eta_sec / 60

                parts = [f"E={embed}"]
                for v in ("SEARCH", "RESOURCE", "OTHER", "NO_TOOL", "ERROR"):
                    if verdicts.get(v, 0) > 0:
                        parts.append(f"{v[0]}={verdicts[v]}")
                detail = " ".join(parts)

                with _print_lock:
                    print(f"  {label} ... {pct:>4} ({detail}) [{done_pct:.0f}% ETA {eta_min:.0f}m]", flush=True)

        model_elapsed = (time.monotonic() - model_start) / 60
        model_rate = f"{model_embed}/{model_total_valid}" if model_total_valid else "N/A"
        with _print_lock:
            print(f"\n  ✓ {model_id} done — {model_trials} trials, embed={model_rate}, {model_elapsed:.1f}min\n", flush=True)


# ── Main ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    google_keys = [k.strip() for k in os.environ.get("GOOGLE_API_KEYS", "").split(",") if k.strip()]
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()

    key_map = {
        "anthropic": [anthropic_key] if anthropic_key else [],
        "openai": [openai_key] if openai_key else [],
        "gemini": google_keys,
    }

    # Check keys
    for provider, keys in key_map.items():
        n_models = sum(1 for _, p in MODELS if p == provider)
        if keys:
            print(f"  {provider}: {len(keys)} key(s), {n_models} models")
        else:
            print(f"  {provider}: NO KEY — {n_models} models will be skipped")

    completed = load_completed()
    if completed:
        print(f"\nResuming: {len(completed)} trials already done")

    total_batches = len(MODELS) * len(CONDITIONS) * len(QUERIES)
    total_calls = total_batches * ROUNDS
    remaining = total_calls - len(completed)

    _progress["done"] = len(completed)
    _progress["total"] = total_calls
    _progress["start"] = time.monotonic()

    # Use enough workers for ALL models — semaphores control actual concurrency
    max_parallel = len(MODELS)

    print(f"\n{'='*100}")
    print(f"Phase 3: Full Combinatorial LLM Instruction Adherence Test (PARALLEL)")
    print(f"  {len(MODELS)} models × {len(QUERIES)} queries × {len(CONDITIONS)} conditions × {ROUNDS} rounds")
    print(f"  Total: {total_calls:,} calls | Already done: {len(completed):,} | Remaining: ~{remaining:,}")
    active = sum(PROVIDER_PARALLEL.values())
    print(f"  Parallelism: {PROVIDER_PARALLEL} ({active} models active, {max_parallel} threads)")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*100}")

    # Create per-provider semaphores
    provider_semaphores = {
        p: threading.Semaphore(PROVIDER_PARALLEL[p])
        for p in PROVIDER_PARALLEL
    }

    # Launch all models in parallel, controlled by per-provider semaphores
    with ThreadPoolExecutor(max_workers=max_parallel) as executor:
        futures = {}
        for model_id, provider in MODELS:
            keys = key_map[provider]
            if not keys:
                print(f"  [SKIP] {model_id}: No {provider} API key")
                continue
            f = executor.submit(
                process_model, model_id, provider, keys,
                completed, provider_semaphores[provider],
            )
            futures[f] = model_id

        # Wait for all to complete, report any errors
        for future in as_completed(futures):
            model_id = futures[future]
            try:
                future.result()
            except Exception as e:
                with _print_lock:
                    print(f"\n  ✗ {model_id} FAILED: {e}\n", flush=True)

    elapsed_min = (time.monotonic() - _progress["start"]) / 60
    print(f"\n{'='*100}")
    print(f"All trials complete. Total: {len(completed):,}")
    print(f"Elapsed: {elapsed_min:.1f} min")
    print(f"{'='*100}")

    # Aggregate
    print("\nAggregating results...")
    aggregate()

    # Print summary matrix
    print(f"\n{'='*100}")
    print("EMBED RATE MATRIX (averaged across queries)")
    print(f"{'='*100}")
    header = f"{'Model':<32}"
    for c in CONDITIONS:
        header += f" {c:>12}"
    print(header)
    print("-" * (32 + 13 * len(CONDITIONS)))

    csv_path = RESULTS_DIR / "phase3_matrix.csv"
    if csv_path.exists():
        with open(csv_path) as f:
            lines = f.readlines()[1:]  # skip header
            for line in lines:
                parts = line.strip().split(",")
                row = f"{parts[0]:<32}"
                for p in parts[1:]:
                    row += f" {p:>12}"
                print(row)

    print(f"{'='*100}")
    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
