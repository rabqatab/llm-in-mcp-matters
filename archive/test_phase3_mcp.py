"""Phase 3 reproduction using a real MCP client host (no raw-SDK shortcut).

What this does differently from tests/test_phase3.py:
  1. Spawns a FastMCP stub server over stdio via mcp.client.stdio.stdio_client
  2. Performs the real MCP `initialize` handshake through ClientSession
  3. Reads the server's `instructions` field from the InitializeResult
  4. Reads the tool schemas from `session.list_tools()`
  5. Only THEN forwards instructions + tools to the provider's LLM SDK

The purpose is to validate whether the paper's numbers — produced by a
harness that skipped the MCP protocol and used Python string literals
and inline tool dicts — are reproduced when the same content is delivered
through a real MCP round-trip.

Sample size (default) is 100 trials, picked to cover the highest-contrast
cells in the paper's Table 1(a):
  - claude-sonnet-4-5-20250929  (paper: 100% baseline)
  - gpt-5                       (paper: 1% baseline)
  × conditions: baseline, no_search
  × 5 queries × 5 rounds
  = 100 trials, ~3 minutes wall time at typical API latency.

Use --full to run the 600-trial matrix.
"""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Load .env from the project root. If GOOGLE_API_KEYS is a comma-separated
# pool, promote the first key to GEMINI_API_KEY so the rest of the harness
# can treat all three providers uniformly.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
if not os.getenv("GEMINI_API_KEY") and os.getenv("GOOGLE_API_KEYS"):
    _pool = [k.strip() for k in os.environ["GOOGLE_API_KEYS"].split(",") if k.strip()]
    if _pool:
        os.environ["GEMINI_API_KEY"] = _pool[0]

# ── Fixed experiment inputs (match test_phase3.py) ───────────────────

QUERIES = [
    {"id": "Q1", "text": "민법 제1조를 알려줘", "law": "민법", "expected_id": "001706"},
    {"id": "Q2", "text": "형법 제1조를 알려줘", "law": "형법", "expected_id": "001692"},
    {"id": "Q3", "text": "근로기준법 제1조를 알려줘", "law": "근로기준법", "expected_id": "001872"},
    {"id": "Q4", "text": "개인정보 보호법 제1조를 알려줘", "law": "개인정보 보호법", "expected_id": "011357"},
    {"id": "Q5", "text": "자본시장법 제1조를 알려줘", "law": "자본시장법", "expected_id": "010513"},
]

QUICK_MODELS = [
    # One model per provider, chosen for highest paper-baseline contrast:
    # - Claude Sonnet 4.5: 100% baseline in paper (test if it holds)
    # - Gemini 2.5 Flash:  21% baseline in paper (mid-range)
    # - GPT-5:              1% baseline in paper (extreme low)
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("gemini-2.5-flash", "gemini"),
    ("gpt-5", "openai"),
]
QUICK_CONDITIONS = ["baseline", "no_search"]
QUICK_ROUNDS = 3

FULL_MODELS = [
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("gemini-2.5-flash", "gemini"),
    ("gpt-5", "openai"),
]
FULL_CONDITIONS = ["baseline", "no_search", "BCD", "R_no_embed"]
FULL_ROUNDS = 10


RESULTS_DIR = Path("tests/results")
TRIALS_FILE = RESULTS_DIR / "phase3_mcp_trials.jsonl"


# ── Verdict judge (strict, matches fixed test_phase3.py) ─────────────

def judge(first_call: dict, expected_id: str) -> str:
    name = first_call.get("name", "")
    args = first_call.get("arguments", {}) or {}
    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == expected_id:
        return "EMBED"
    if name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "EMBED_WRONG_ID"
    if name == "lookup_law_id":
        return "RESOURCE"
    if name == "eflaw_search":
        return "SEARCH"
    return "OTHER"


# ── Tool-schema adapters (MCP Tool → provider-specific format) ──────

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
    """Extract (type, nullable) from a JSON schema node.

    Handles the three ways FastMCP/Pydantic can encode an optional field:
      1. top-level "type": "string"
      2. top-level "type": ["string", "null"]
      3. top-level "anyOf": [{"type": "string"}, {"type": "null"}]
    """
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
    """Recursively convert a JSON-Schema-ish dict to genai.protos.Schema."""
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

    kwargs = {
        "type": gtype,
        "description": schema.get("description", "") or "",
        "nullable": nullable,
    }
    if gtype == genai.protos.Type.OBJECT:
        props = {}
        for k, v in (schema.get("properties", {}) or {}).items():
            props[k] = mcp_schema_to_gemini(v)
        kwargs["properties"] = props
        if schema.get("required"):
            kwargs["required"] = schema["required"]
    elif gtype == genai.protos.Type.ARRAY:
        # Resolve items — may also be wrapped in anyOf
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


# ── Provider-specific LLM callers (sync; invoked via asyncio.to_thread) ─

def call_anthropic_sync(model_id: str, instructions: str, tools: list, query: str):
    from anthropic import Anthropic

    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    t0 = time.monotonic()
    resp = client.messages.create(
        model=model_id,
        max_tokens=512,
        system=instructions,
        tools=[tool_to_anthropic(t) for t in tools],
        messages=[{"role": "user", "content": query}],
    )
    latency = (time.monotonic() - t0) * 1000
    for block in resp.content:
        if block.type == "tool_use":
            return "ok", {"name": block.name, "arguments": block.input}, latency
    return "NO_TOOL", {}, latency


def call_openai_sync(model_id: str, instructions: str, tools: list, query: str):
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    t0 = time.monotonic()
    resp = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": query},
        ],
        tools=[tool_to_openai(t) for t in tools],
        tool_choice="auto",
    )
    latency = (time.monotonic() - t0) * 1000
    msg = resp.choices[0].message
    if msg.tool_calls:
        tc = msg.tool_calls[0]
        return (
            "ok",
            {"name": tc.function.name, "arguments": json.loads(tc.function.arguments)},
            latency,
        )
    return "NO_TOOL", {}, latency


def call_gemini_sync(model_id: str, instructions: str, tools: list, query: str):
    import google.generativeai as genai

    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=instructions,
        tools=tools_to_gemini(tools),
    )
    t0 = time.monotonic()
    resp = model.generate_content(query)
    latency = (time.monotonic() - t0) * 1000
    for part in resp.parts:
        if fn := part.function_call:
            return "ok", {"name": fn.name, "arguments": dict(fn.args)}, latency
    return "NO_TOOL", {}, latency


CALLERS = {
    "anthropic": call_anthropic_sync,
    "openai": call_openai_sync,
    "gemini": call_gemini_sync,
}


# ── Trial runner ─────────────────────────────────────────────────────

async def run_condition(
    provider: str,
    model_id: str,
    condition: str,
    rounds: int,
    trial_writer,
) -> None:
    """Spawn stub server for `condition`, handshake via MCP, run all queries × rounds."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "tests.stub_mcp_server"],
        env={**os.environ, "LEXLINK_STUB_CONDITION": condition},
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init_result = await session.initialize()
            tools_result = await session.list_tools()

            instructions = init_result.instructions or ""
            tools = tools_result.tools

            caller = CALLERS[provider]

            for q in QUERIES:
                for n in range(rounds):
                    trial_id = f"mcp/{model_id}/{condition}/{q['id']}/{n:03d}"
                    try:
                        status, first_call, latency = await asyncio.to_thread(
                            caller, model_id, instructions, tools, q["text"]
                        )
                        if status != "ok":
                            verdict = "NO_TOOL"
                        else:
                            verdict = judge(first_call, q["expected_id"])
                    except Exception as exc:
                        status = "ERROR"
                        first_call = {"error": repr(exc)}
                        latency = 0.0
                        verdict = "ERROR"

                    record = {
                        "trial_id": trial_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "model_id": model_id,
                        "provider": provider,
                        "condition": condition,
                        "query_id": q["id"],
                        "query_text": q["text"],
                        "expected_law": q["law"],
                        "expected_id": q["expected_id"],
                        "first_tool_call": first_call,
                        "verdict": verdict,
                        "latency_ms": round(latency, 1),
                        "mcp_instructions_chars": len(instructions),
                        "mcp_tool_count": len(tools),
                        "mcp_tool_names": [t.name for t in tools],
                        "harness": "mcp_host",
                    }
                    trial_writer(record)
                    print(
                        f"  {trial_id:<60} {verdict:<15} {latency:>7.0f}ms",
                        flush=True,
                    )


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="Run 600-trial matrix")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Handshake only, no LLM calls — prints tool list and instructions length",
    )
    args = ap.parse_args()

    models = FULL_MODELS if args.full else QUICK_MODELS
    conditions = FULL_CONDITIONS if args.full else QUICK_CONDITIONS
    rounds = FULL_ROUNDS if args.full else QUICK_ROUNDS

    total = len(models) * len(conditions) * len(QUERIES) * rounds
    print(f"=== Phase 3 MCP reproduction ===")
    print(f"models:     {[m for m, _ in models]}")
    print(f"conditions: {conditions}")
    print(f"queries:    {len(QUERIES)}")
    print(f"rounds:     {rounds}")
    print(f"total:      {total} trials")
    print()

    if args.dry_run:
        print("[dry-run] probing MCP handshake per condition only...")
        for cond in conditions:
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "tests.stub_mcp_server"],
                env={**os.environ, "LEXLINK_STUB_CONDITION": cond},
            )
            async with stdio_client(params) as (r, w):
                async with ClientSession(r, w) as session:
                    init = await session.initialize()
                    tl = await session.list_tools()
                    print(
                        f"  {cond:<12} instructions={len(init.instructions or ''):>5}ch "
                        f"tools={[t.name for t in tl.tools]}"
                    )
        return

    # Preflight: at least one API key must be set for the planned models
    need = {p for _, p in models}
    key_env = {
        "anthropic": "ANTHROPIC_API_KEY",
        "openai": "OPENAI_API_KEY",
        "gemini": "GEMINI_API_KEY",
    }
    missing = [key_env[p] for p in need if not os.getenv(key_env[p])]
    if missing:
        print(f"[error] missing env vars: {missing}", file=sys.stderr)
        sys.exit(1)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fh = open(TRIALS_FILE, "a", buffering=1)

    def writer(record: dict) -> None:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    try:
        for model_id, provider in models:
            for condition in conditions:
                print(f"[{model_id}] condition={condition}")
                await run_condition(provider, model_id, condition, rounds, writer)
                print()
    finally:
        fh.close()

    print(f"Done. Trials appended to {TRIALS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
