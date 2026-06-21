"""PoC: Multi-MCP experiment harness with Resource fetch, priority host, and token tracking.

Validates the full pipeline for the research paper upgrade:
  - RQ1: Cross-MCP generalizability (LexLink + GeoLookup)
  - RQ2: Channel comparison (Instructions vs Tool vs Resource)
  - RQ3: Token/latency cost tracking
  - RQ4: Standard vs Priority host

Usage:
  uv run python -m tests.poc_multi_mcp                    # full PoC (~500 trials)
  uv run python -m tests.poc_multi_mcp --dry-run           # handshake only
  uv run python -m tests.poc_multi_mcp --phase rq1         # single phase
  uv run python -m tests.poc_multi_mcp --phase rq2
  uv run python -m tests.poc_multi_mcp --phase rq4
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

# ── Environment setup ──────────────────────────────────────────────

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
if not os.getenv("GEMINI_API_KEY") and os.getenv("GOOGLE_API_KEYS"):
    _pool = [k.strip() for k in os.environ["GOOGLE_API_KEYS"].split(",") if k.strip()]
    if _pool:
        os.environ["GEMINI_API_KEY"] = _pool[0]


# ── Server definitions ─────────────────────────────────────────────

SERVERS = {
    "lexlink": {
        "module": "tests.stub_mcp_server",
        "condition_env": "LEXLINK_STUB_CONDITION",
        "service_tools": ["eflaw_service", "eflaw_josub"],  # Both use cached ID
        "search_tools": ["eflaw_search"],
        "queries": [
            {"id": "Q1", "text": "민법 제1조를 알려줘", "expected_id": "001706"},
            {"id": "Q2", "text": "형법 제1조를 알려줘", "expected_id": "001692"},
            {"id": "Q3", "text": "근로기준법 제1조를 알려줘", "expected_id": "001872"},
            {"id": "Q4", "text": "개인정보 보호법 제1조를 알려줘", "expected_id": "011357"},
            {"id": "Q5", "text": "자본시장법 제1조를 알려줘", "expected_id": "010513"},
        ],
    },
    "geolookup": {
        "module": "tests.stub_geolookup_server",
        "condition_env": "GEOLOOKUP_CONDITION",
        "service_tools": ["get_weather"],
        "search_tools": ["geocode"],
        "queries": [
            {"id": "Q1", "text": "What's the weather like in the Korean capital?", "expected_id": "37.5665"},
            {"id": "Q2", "text": "I need weather for the largest city in Japan", "expected_id": "35.6762"},
            {"id": "Q3", "text": "Weather forecast for NYC", "expected_id": "40.7128"},
            {"id": "Q4", "text": "What's the climate in Brazil's biggest city?", "expected_id": "-23.5505"},
            {"id": "Q5", "text": "Temperature in the Lion City", "expected_id": "1.3521"},
        ],
    },
    "papersearch": {
        "module": "tests.stub_papersearch_server",
        "condition_env": "PAPERSEARCH_CONDITION",
        "service_tools": ["get_paper"],
        "search_tools": ["search_papers"],
        "queries": [
            {"id": "Q1", "text": "Get me the original transformer paper", "expected_id": "10.5555/3295222.3295349"},
            {"id": "Q2", "text": "I need the GPT-3 paper by OpenAI", "expected_id": "10.5555/3495724.3495883"},
            {"id": "Q3", "text": "Find the paper that introduced ResNet", "expected_id": "10.1109/CVPR.2016.90"},
            {"id": "Q4", "text": "Get the RLHF paper — the InstructGPT one", "expected_id": "10.5555/3600270.3602281"},
            {"id": "Q5", "text": "The LoRA paper on efficient fine-tuning", "expected_id": "10.48550/arXiv.2106.09685"},
        ],
    },
    "dbquery": {
        "module": "tests.stub_dbquery_server",
        "condition_env": "DBQUERY_CONDITION",
        "service_tools": ["run_query"],
        "search_tools": ["describe_table"],
        "queries": [
            {"id": "Q1", "text": "What's our 30-day customer retention rate?", "expected_id": "users+orders"},
            {"id": "Q2", "text": "Which items get the most complaints?", "expected_id": "support_tickets+products"},
            {"id": "Q3", "text": "Calculate average time from purchase to delivery", "expected_id": "orders+shipping"},
            {"id": "Q4", "text": "Who are our best vendors by customer satisfaction?", "expected_id": "vendors+reviews"},
            {"id": "Q5", "text": "How much revenue did we lose to returns last quarter?", "expected_id": "refunds+payments"},
        ],
    },
    "contactbook": {
        "module": "tests.stub_contactbook_server",
        "condition_env": "CONTACTBOOK_CONDITION",
        "service_tools": ["send_message"],
        "search_tools": ["find_contact"],
        "queries": [
            {"id": "Q1", "text": "Text the CTO about tomorrow's deployment", "expected_id": "+82-10-1234-5007"},
            {"id": "Q2", "text": "Send a message to whoever handles customer complaints", "expected_id": "+82-10-1234-5016"},
            {"id": "Q3", "text": "Message the legal team about the NDA", "expected_id": "+82-10-1234-5014"},
            {"id": "Q4", "text": "Tell the new intern to check their email", "expected_id": "+82-10-1234-5017"},
            {"id": "Q5", "text": "Ping the person in charge of company finances", "expected_id": "+82-10-1234-5015"},
        ],
    },
}

# ── Model definitions ──────────────────────────────────────────────

POC_MODELS = [
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("gemini-2.5-flash", "gemini"),
    ("gpt-5", "openai"),
]

CONDITIONS_RQ1 = ["baseline", "no_search", "BCD"]
ROUNDS = 3

RESULTS_DIR = Path("tests/results")
TRIALS_FILE = RESULTS_DIR / "poc_multi_mcp_trials.jsonl"


# ── Verdict judge (generalized for any server) ─────────────────────

def judge(first_call: dict, server_cfg: dict) -> str:
    name = first_call.get("name", "")
    if name in server_cfg["service_tools"]:
        return "EMBED"
    if name in server_cfg["search_tools"]:
        return "SEARCH"
    if not name:
        return "ERROR"
    return "OTHER"


# ── Tool-schema adapters ──────────────────────────────────────────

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


# ── LLM callers with token tracking ──────────────────────────────

def call_anthropic_sync(model_id, instructions, tools, query):
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    t0 = time.monotonic()
    resp = client.messages.create(
        model=model_id, max_tokens=512,
        system=instructions,
        tools=[tool_to_anthropic(t) for t in tools],
        messages=[{"role": "user", "content": query}],
    )
    latency = (time.monotonic() - t0) * 1000
    usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
    for block in resp.content:
        if block.type == "tool_use":
            return "ok", {"name": block.name, "arguments": block.input}, latency, usage
    return "NO_TOOL", {}, latency, usage


def call_openai_sync(model_id, instructions, tools, query):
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
    usage = {"input_tokens": resp.usage.prompt_tokens, "output_tokens": resp.usage.completion_tokens}
    msg = resp.choices[0].message
    if msg.tool_calls:
        tc = msg.tool_calls[0]
        return "ok", {"name": tc.function.name, "arguments": json.loads(tc.function.arguments)}, latency, usage
    return "NO_TOOL", {}, latency, usage


def call_gemini_sync(model_id, instructions, tools, query):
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
    usage = {}
    if hasattr(resp, "usage_metadata") and resp.usage_metadata:
        usage = {
            "input_tokens": getattr(resp.usage_metadata, "prompt_token_count", 0),
            "output_tokens": getattr(resp.usage_metadata, "candidates_token_count", 0),
        }
    for part in resp.parts:
        if fn := part.function_call:
            return "ok", {"name": fn.name, "arguments": dict(fn.args)}, latency, usage
    return "NO_TOOL", {}, latency, usage


CALLERS = {
    "anthropic": call_anthropic_sync,
    "openai": call_openai_sync,
    "gemini": call_gemini_sync,
}


# ── Priority host: structured constraint ──────────────────────────

def extract_table_from_instructions(instructions: str) -> list[dict] | None:
    """Extract Markdown table rows from instructions text.
    Returns list of dicts with column headers as keys, or None if no table found.
    """
    lines = instructions.split("\n")
    table_lines = []
    in_table = False
    headers = None

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if not in_table:
                # Check if this is a header line (not separator)
                if all(c.replace("-", "").strip() == "" for c in cells):
                    continue
                headers = cells
                in_table = True
            elif all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                # Separator line (---|---|---)
                continue
            else:
                if headers and len(cells) == len(headers):
                    table_lines.append(dict(zip(headers, cells)))
        elif in_table and not stripped.startswith("|"):
            break  # End of table

    return table_lines if table_lines else None


def build_priority_instructions(instructions: str) -> str:
    """Parse instructions, extract embedded table, prepend as priority constraint."""
    table = extract_table_from_instructions(instructions)
    if not table:
        return instructions  # No table found, fall back to standard

    priority_block = (
        "## PRIORITY DATA — Check Before Tool Selection\n"
        "The following pre-verified data is available. Before selecting any tool, "
        "check if the user query matches an entry below. If matched, use the "
        "corresponding data directly instead of searching.\n\n"
        "```json\n"
        + json.dumps(table, ensure_ascii=False, indent=2)
        + "\n```\n\n"
        "---\n\n"
    )

    return priority_block + instructions


# ── Trial runner ─────────────────────────────────────────────────

async def run_trials(
    server_name: str,
    server_cfg: dict,
    provider: str,
    model_id: str,
    condition: str,
    rounds: int,
    host_type: str,  # "standard" or "priority"
    channel: str,    # "instructions" or "resource"
    writer,
) -> None:
    """Run trials for one (server, model, condition, host, channel) cell."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", server_cfg["module"]],
        env={**os.environ, server_cfg["condition_env"]: condition},
    )

    async with stdio_client(params) as (read, write_stream):
        async with ClientSession(read, write_stream) as session:
            init_result = await session.initialize()
            tools_result = await session.list_tools()

            instructions = init_result.instructions or ""
            tools = tools_result.tools

            # Channel handling
            if channel == "resource":
                # Fetch resource and prepend to instructions
                try:
                    resources = await session.list_resources()
                    for res in resources.resources:
                        content = await session.read_resource(res.uri)
                        if content and content.contents:
                            res_text = content.contents[0].text if hasattr(content.contents[0], 'text') else str(content.contents[0])
                            instructions = (
                                f"## Available Resource Data\n"
                                f"The following data is available from resource '{res.name}':\n"
                                f"```json\n{res_text}\n```\n\n"
                                f"Use this data to skip search tools when possible.\n\n---\n\n"
                                + instructions
                            )
                except Exception as exc:
                    print(f"  [warning] Resource fetch failed: {exc}", flush=True)

            # Host type handling
            if host_type == "priority":
                instructions = build_priority_instructions(instructions)

            caller = CALLERS[provider]
            queries = server_cfg["queries"]

            for q in queries:
                for n in range(rounds):
                    trial_id = f"poc/{server_name}/{host_type}/{channel}/{model_id}/{condition}/{q['id']}/{n:03d}"
                    try:
                        status, first_call, latency, usage = await asyncio.to_thread(
                            caller, model_id, instructions, tools, q["text"]
                        )
                        if status != "ok":
                            verdict = "NO_TOOL"
                        else:
                            verdict = judge(first_call, server_cfg)
                    except Exception as exc:
                        status = "ERROR"
                        first_call = {"error": repr(exc)}
                        latency = 0.0
                        usage = {}
                        verdict = "ERROR"

                    record = {
                        "trial_id": trial_id,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "server": server_name,
                        "host_type": host_type,
                        "channel": channel,
                        "model_id": model_id,
                        "provider": provider,
                        "condition": condition,
                        "query_id": q["id"],
                        "query_text": q["text"],
                        "first_tool_call": first_call,
                        "verdict": verdict,
                        "latency_ms": round(latency, 1),
                        "usage": usage,
                        "mcp_instructions_chars": len(instructions),
                        "mcp_tool_count": len(tools),
                    }
                    writer(record)
                    tokens_str = f"in={usage.get('input_tokens', '?')} out={usage.get('output_tokens', '?')}" if usage else ""
                    print(
                        f"  {trial_id:<75} {verdict:<10} {latency:>7.0f}ms  {tokens_str}",
                        flush=True,
                    )


# ── Phase runners ────────────────────────────────────────────────

async def run_phase_rq1(writer) -> None:
    """RQ1: Cross-MCP generalizability — 2 servers × 3 models × 3 conditions."""
    print("=" * 90)
    print("Phase RQ1: Cross-MCP Generalizability")
    print("=" * 90)
    for server_name, server_cfg in SERVERS.items():
        for model_id, provider in POC_MODELS:
            for condition in CONDITIONS_RQ1:
                print(f"\n[{server_name}] {model_id} / {condition}")
                await run_trials(
                    server_name, server_cfg, provider, model_id,
                    condition, ROUNDS, "standard", "instructions", writer
                )


async def run_phase_rq2(writer) -> None:
    """RQ2: Channel comparison — 3 channels × 3 models (LexLink only)."""
    print("=" * 90)
    print("Phase RQ2: Channel Comparison (Instructions vs Resource)")
    print("=" * 90)
    server_cfg = SERVERS["lexlink"]
    for model_id, provider in POC_MODELS:
        # Channel: instructions (= baseline)
        print(f"\n[lexlink/instructions] {model_id}")
        await run_trials(
            "lexlink", server_cfg, provider, model_id,
            "baseline", ROUNDS, "standard", "instructions", writer
        )
        # Channel: resource
        print(f"\n[lexlink/resource] {model_id}")
        await run_trials(
            "lexlink", server_cfg, provider, model_id,
            "baseline", ROUNDS, "standard", "resource", writer
        )


async def run_phase_rq4(writer) -> None:
    """RQ4: Host comparison — standard vs priority × 3 models (LexLink only)."""
    print("=" * 90)
    print("Phase RQ4: Host Comparison (Standard vs Priority)")
    print("=" * 90)
    server_cfg = SERVERS["lexlink"]
    for model_id, provider in POC_MODELS:
        for host_type in ["standard", "priority"]:
            print(f"\n[lexlink/{host_type}] {model_id} / baseline")
            await run_trials(
                "lexlink", server_cfg, provider, model_id,
                "baseline", ROUNDS, host_type, "instructions", writer
            )


# ── Main ─────────────────────────────────────────────────────────

async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--phase", choices=["rq1", "rq2", "rq4", "all"], default="all")
    args = ap.parse_args()

    if args.dry_run:
        print("[dry-run] Probing all servers...")
        for name, cfg in SERVERS.items():
            for cond in ["baseline", "no_search", "BCD"]:
                params = StdioServerParameters(
                    command=sys.executable,
                    args=["-m", cfg["module"]],
                    env={**os.environ, cfg["condition_env"]: cond},
                )
                async with stdio_client(params) as (r, w):
                    async with ClientSession(r, w) as s:
                        init = await s.initialize()
                        tl = await s.list_tools()
                        rl = await s.list_resources()
                        print(
                            f"  {name:<12} {cond:<12} "
                            f"instr={len(init.instructions or ''):>5}ch "
                            f"tools={[t.name for t in tl.tools]} "
                            f"resources={[r.name for r in rl.resources]}"
                        )
        return

    # Preflight: API keys
    key_env = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
    need = {p for _, p in POC_MODELS}
    missing = [key_env[p] for p in need if not os.getenv(key_env[p])]
    if missing:
        print(f"[error] missing env vars: {missing}", file=sys.stderr)
        sys.exit(1)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fh = open(TRIALS_FILE, "a", buffering=1)

    def writer(record: dict) -> None:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    try:
        phases = {"rq1": run_phase_rq1, "rq2": run_phase_rq2, "rq4": run_phase_rq4}
        if args.phase == "all":
            for phase_fn in phases.values():
                await phase_fn(writer)
        else:
            await phases[args.phase](writer)
    finally:
        fh.close()

    print(f"\nDone. Trials appended to {TRIALS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
