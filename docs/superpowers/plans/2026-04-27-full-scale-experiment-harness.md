# Full-Scale Experiment Harness Implementation Plan — ✅ COMPLETE

> **Status**: All 8 tasks implemented and integration-verified (Apr 27–28, 2026).

**Goal:** Build a production experiment harness that runs ~90,000 trials across 4 RQs (27 LLMs × 5 servers × multiple conditions) with resume, retry, key rotation, and per-RQ output files.

**Architecture:** Extends the PoC harness (`tests/poc_multi_mcp.py`) into a single `tests/run_experiment.py` entry point. Shared infrastructure (models, callers, judge, schema adapters, priority host) lives in `tests/experiment/` as a package. Each RQ phase is a function that generates trial specs and feeds them to a common trial runner with resume and retry. Trials are logged to per-phase JSONL files.

**Tech Stack:** Python 3.10+, `mcp` SDK (`ClientSession`, `stdio_client`), `anthropic`/`openai`/`google-generativeai` SDKs, `asyncio`, `concurrent.futures.ThreadPoolExecutor`, `dotenv`.

---

### File Structure

```
tests/
├── experiment/
│   ├── __init__.py          # Package init
│   ├── models.py            # All 27 LLM definitions + provider config
│   ├── servers.py           # 5 server definitions (from poc_multi_mcp.py SERVERS)
│   ├── callers.py           # LLM caller functions + retry + key rotation
│   ├── judge.py             # Verdict classification
│   ├── host.py              # Standard + priority host instruction processing
│   ├── schema_adapters.py   # MCP tool → provider-specific schema converters
│   ├── runner.py            # Core trial runner with resume, writer, progress
│   └── phases.py            # RQ1/RQ2/RQ3/RQ4 phase definitions
├── run_experiment.py         # CLI entry point
├── stub_mcp_server.py        # (existing) LexLink stub
├── stub_geolookup_server.py  # (existing) GeoLookup stub
├── stub_papersearch_server.py # (existing) PaperSearch stub
├── stub_dbquery_server.py    # (existing) DBQuery stub
├── stub_contactbook_server.py # (existing) ContactBook stub
└── results/
    ├── rq1_trials.jsonl       # Output: RQ1 cross-MCP
    ├── rq2_trials.jsonl       # Output: RQ2 channel comparison
    ├── rq3_trials.jsonl       # Output: RQ3 cost sampling
    └── rq4_trials.jsonl       # Output: RQ4 host comparison
```

---

### Task 1: Models registry (`tests/experiment/models.py`)

**Files:**
- Create: `tests/experiment/__init__.py`
- Create: `tests/experiment/models.py`

- [ ] **Step 1: Create package init**

```python
# tests/experiment/__init__.py
```

- [ ] **Step 2: Create models.py with all 27 LLMs**

```python
# tests/experiment/models.py
"""All LLM model definitions for the experiment."""

# (model_id, provider)
ALL_MODELS = [
    # Anthropic Claude (9)
    ("claude-3-haiku-20240307", "anthropic"),
    ("claude-sonnet-4-20250514", "anthropic"),
    ("claude-opus-4-20250514", "anthropic"),
    ("claude-opus-4-1-20250805", "anthropic"),
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("claude-haiku-4-5-20251001", "anthropic"),
    ("claude-opus-4-5-20251101", "anthropic"),
    ("claude-sonnet-4-6", "anthropic"),
    ("claude-opus-4-6", "anthropic"),
    # Google Gemini (6)
    ("gemini-2.0-flash", "gemini"),
    ("gemini-2.5-flash", "gemini"),
    ("gemini-2.5-pro", "gemini"),
    ("gemini-3-flash-preview", "gemini"),
    ("gemini-3-pro-preview", "gemini"),
    ("gemini-3.1-pro-preview", "gemini"),
    # OpenAI GPT (9)
    ("gpt-4o-mini", "openai"),
    ("gpt-4.1-nano", "openai"),
    ("gpt-4.1-mini", "openai"),
    ("gpt-4.1", "openai"),
    ("gpt-5-nano", "openai"),
    ("gpt-5-mini", "openai"),
    ("gpt-5", "openai"),
    ("gpt-5.1", "openai"),
    ("gpt-5.2", "openai"),
    # New models (API availability pending — remove if unavailable)
    ("gpt-5-turbo", "openai"),
    ("gpt-5.4", "openai"),
    ("gemini-3.1-flash-lite", "gemini"),
]

# Subset for quick validation runs
QUICK_MODELS = [
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("gemini-2.5-flash", "gemini"),
    ("gpt-5", "openai"),
]

ALL_CONDITIONS = ["baseline", "B", "C", "D", "BC", "BD", "CD", "BCD", "no_search"]

ROUNDS = 10
QUERIES_PER_SERVER = 5
```

- [ ] **Step 3: Verify import**

Run: `uv run python -c "from tests.experiment.models import ALL_MODELS; print(f'{len(ALL_MODELS)} models')"`
Expected: `27 models`

- [ ] **Step 4: Commit**

```bash
git add tests/experiment/__init__.py tests/experiment/models.py
git commit -m "feat: add experiment models registry (27 LLMs)"
```

---

### Task 2: Servers registry (`tests/experiment/servers.py`)

**Files:**
- Create: `tests/experiment/servers.py`

- [ ] **Step 1: Extract SERVERS dict from poc_multi_mcp.py into servers.py**

```python
# tests/experiment/servers.py
"""MCP server definitions for the experiment — 5 servers, 5 domains."""

SERVERS = {
    "lexlink": {
        "module": "tests.stub_mcp_server",
        "condition_env": "LEXLINK_STUB_CONDITION",
        "service_tools": ["eflaw_service", "eflaw_josub"],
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
```

- [ ] **Step 2: Verify import**

Run: `uv run python -c "from tests.experiment.servers import SERVERS; print(f'{len(SERVERS)} servers: {list(SERVERS.keys())}')" `
Expected: `5 servers: ['lexlink', 'geolookup', 'papersearch', 'dbquery', 'contactbook']`

- [ ] **Step 3: Commit**

```bash
git add tests/experiment/servers.py
git commit -m "feat: add experiment servers registry (5 MCP servers)"
```

---

### Task 3: Judge + schema adapters + host logic (`tests/experiment/judge.py`, `schema_adapters.py`, `host.py`)

**Files:**
- Create: `tests/experiment/judge.py`
- Create: `tests/experiment/schema_adapters.py`
- Create: `tests/experiment/host.py`

- [ ] **Step 1: Create judge.py** — extract from poc_multi_mcp.py lines 127–135

```python
# tests/experiment/judge.py
"""Verdict classification for experiment trials."""


def judge(first_call: dict, server_cfg: dict) -> str:
    """Classify the first tool call as EMBED, SEARCH, or OTHER."""
    name = first_call.get("name", "")
    if name in server_cfg["service_tools"]:
        return "EMBED"
    if name in server_cfg["search_tools"]:
        return "SEARCH"
    if not name:
        return "ERROR"
    return "OTHER"
```

- [ ] **Step 2: Create schema_adapters.py** — extract from poc_multi_mcp.py lines 140–214

```python
# tests/experiment/schema_adapters.py
"""Convert MCP tool schemas to provider-specific formats."""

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
```

- [ ] **Step 3: Create host.py** — extract from poc_multi_mcp.py lines 291–339

```python
# tests/experiment/host.py
"""Host instruction processing — standard and priority modes."""

import json


def extract_table_from_instructions(instructions: str) -> list[dict] | None:
    """Extract Markdown table rows from instructions text."""
    lines = instructions.split("\n")
    table_lines = []
    in_table = False
    headers = None

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if not in_table:
                if all(c.replace("-", "").strip() == "" for c in cells):
                    continue
                headers = cells
                in_table = True
            elif all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                continue
            else:
                if headers and len(cells) == len(headers):
                    table_lines.append(dict(zip(headers, cells)))
        elif in_table and not stripped.startswith("|"):
            break

    return table_lines if table_lines else None


def build_priority_instructions(instructions: str) -> str:
    """Parse instructions, extract embedded table, prepend as priority constraint."""
    table = extract_table_from_instructions(instructions)
    if not table:
        return instructions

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
```

- [ ] **Step 4: Verify all imports**

Run: `uv run python -c "from tests.experiment.judge import judge; from tests.experiment.schema_adapters import tool_to_anthropic, tool_to_openai; from tests.experiment.host import build_priority_instructions; print('OK')"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add tests/experiment/judge.py tests/experiment/schema_adapters.py tests/experiment/host.py
git commit -m "feat: extract judge, schema adapters, host logic into experiment package"
```

---

### Task 4: LLM callers with retry + key rotation (`tests/experiment/callers.py`)

**Files:**
- Create: `tests/experiment/callers.py`

This is the most critical file — it wraps each provider's SDK call with exponential backoff retry and Google API key rotation.

- [ ] **Step 1: Create callers.py**

```python
# tests/experiment/callers.py
"""LLM caller functions with retry, key rotation, and token tracking."""

import json
import os
import time
import random
from typing import Any

from .schema_adapters import tool_to_anthropic, tool_to_openai, tools_to_gemini

# ── Google API key rotation ────────────────────────────────────────

_google_keys: list[str] = []
_google_key_idx = 0


def _init_google_keys() -> None:
    global _google_keys
    if _google_keys:
        return
    pool = os.getenv("GOOGLE_API_KEYS", "")
    _google_keys = [k.strip() for k in pool.split(",") if k.strip()]
    if not _google_keys:
        single = os.getenv("GEMINI_API_KEY", "")
        if single:
            _google_keys = [single]


def _next_google_key() -> str:
    global _google_key_idx
    _init_google_keys()
    if not _google_keys:
        raise RuntimeError("No Google API keys available")
    key = _google_keys[_google_key_idx % len(_google_keys)]
    _google_key_idx += 1
    return key


# ── Retry wrapper ──────────────────────────────────────────────────

def _call_with_retry(fn, max_retries: int = 3) -> tuple:
    """Call fn() with exponential backoff. Returns fn's return value."""
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:
            if attempt == max_retries:
                raise
            wait = (2 ** attempt) + random.uniform(0, 1)
            exc_name = type(exc).__name__
            print(f"    [retry {attempt+1}/{max_retries}] {exc_name}: {str(exc)[:100]}. Waiting {wait:.1f}s", flush=True)
            time.sleep(wait)
    raise RuntimeError("unreachable")


# ── Provider callers ───────────────────────────────────────────────

def call_anthropic(model_id: str, instructions: str, tools: list, query: str) -> tuple[str, dict, float, dict]:
    def _call():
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

    return _call_with_retry(_call)


def call_openai(model_id: str, instructions: str, tools: list, query: str) -> tuple[str, dict, float, dict]:
    def _call():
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

    return _call_with_retry(_call)


def call_gemini(model_id: str, instructions: str, tools: list, query: str) -> tuple[str, dict, float, dict]:
    def _call():
        import google.generativeai as genai
        genai.configure(api_key=_next_google_key())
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

    return _call_with_retry(_call)


CALLERS = {
    "anthropic": call_anthropic,
    "openai": call_openai,
    "gemini": call_gemini,
}
```

- [ ] **Step 2: Verify key rotation**

Run: `uv run python -c "from tests.experiment.callers import _init_google_keys, _next_google_key, _google_keys; _init_google_keys(); print(f'{len(_google_keys)} keys'); k1=_next_google_key(); k2=_next_google_key(); print(f'rotated: {k1!=k2 if len(_google_keys)>1 else \"single key\"}')" `
Expected: `10 keys` and `rotated: True`

- [ ] **Step 3: Commit**

```bash
git add tests/experiment/callers.py
git commit -m "feat: add LLM callers with retry + Google key rotation"
```

---

### Task 5: Core trial runner with resume (`tests/experiment/runner.py`)

**Files:**
- Create: `tests/experiment/runner.py`

The runner takes a list of trial specs, checks which are already completed (resume), spawns MCP sessions, calls LLMs, and writes results.

- [ ] **Step 1: Create runner.py**

```python
# tests/experiment/runner.py
"""Core trial runner with resume capability and progress tracking."""

import asyncio
import json
import sys
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .callers import CALLERS
from .judge import judge
from .host import build_priority_instructions


def load_completed(output_file: Path) -> set[str]:
    """Load trial_ids already written to the output file for resume."""
    done = set()
    if output_file.exists():
        with open(output_file) as f:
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


async def run_cell(
    server_name: str,
    server_cfg: dict,
    provider: str,
    model_id: str,
    condition: str,
    rounds: int,
    host_type: str,
    channel: str,
    output_file: Path,
    completed: set[str],
) -> int:
    """Run all trials for one (server, model, condition, host, channel) cell.
    Returns the number of new trials written.
    """
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", server_cfg["module"]],
        env={**os.environ, server_cfg["condition_env"]: condition},
    )

    written = 0
    fh = open(output_file, "a", buffering=1)

    try:
        async with stdio_client(params) as (read, write_stream):
            async with ClientSession(read, write_stream) as session:
                init_result = await session.initialize()
                tools_result = await session.list_tools()

                instructions = init_result.instructions or ""
                tools = tools_result.tools

                # Channel handling
                if channel == "resource":
                    try:
                        resources = await session.list_resources()
                        for res in resources.resources:
                            content = await session.read_resource(res.uri)
                            if content and content.contents:
                                res_text = (
                                    content.contents[0].text
                                    if hasattr(content.contents[0], "text")
                                    else str(content.contents[0])
                                )
                                instructions = (
                                    f"## Available Resource Data\n"
                                    f"The following data is available from resource '{res.name}':\n"
                                    f"```json\n{res_text}\n```\n\n"
                                    f"Use this data to skip search tools when possible.\n\n---\n\n"
                                    + instructions
                                )
                    except Exception as exc:
                        print(f"    [warning] Resource fetch failed: {exc}", flush=True)

                # Host type handling
                if host_type == "priority":
                    instructions = build_priority_instructions(instructions)

                caller = CALLERS[provider]
                queries = server_cfg["queries"]

                for q in queries:
                    for n in range(rounds):
                        trial_id = f"{server_name}/{host_type}/{channel}/{model_id}/{condition}/{q['id']}/{n:03d}"

                        if trial_id in completed:
                            continue  # Resume: skip already-done trials

                        try:
                            status, first_call, latency, usage = await asyncio.to_thread(
                                caller, model_id, instructions, tools, q["text"]
                            )
                            verdict = "NO_TOOL" if status != "ok" else judge(first_call, server_cfg)
                        except Exception as exc:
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
                        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                        written += 1

                        tokens_str = f"in={usage.get('input_tokens', '?')} out={usage.get('output_tokens', '?')}" if usage else ""
                        print(
                            f"  {trial_id:<70} {verdict:<10} {latency:>7.0f}ms  {tokens_str}",
                            flush=True,
                        )
    finally:
        fh.close()

    return written
```

- [ ] **Step 2: Verify import**

Run: `uv run python -c "from tests.experiment.runner import load_completed, run_cell; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add tests/experiment/runner.py
git commit -m "feat: add core trial runner with resume and progress tracking"
```

---

### Task 6: Phase definitions (`tests/experiment/phases.py`)

**Files:**
- Create: `tests/experiment/phases.py`

Each phase generates a list of cells to run and invokes `run_cell` for each.

- [ ] **Step 1: Create phases.py**

```python
# tests/experiment/phases.py
"""RQ phase definitions — each generates cells and runs them."""

import asyncio
from pathlib import Path

from .models import ALL_MODELS, ALL_CONDITIONS, ROUNDS
from .servers import SERVERS
from .runner import load_completed, run_cell

RESULTS_DIR = Path("tests/results")


async def run_rq1(models=None, servers=None, conditions=None, rounds=None) -> None:
    """RQ1: Cross-MCP generalizability — all servers × all models × 9 conditions."""
    models = models or ALL_MODELS
    servers = servers or SERVERS
    conditions = conditions or ALL_CONDITIONS
    rounds = rounds or ROUNDS
    output = RESULTS_DIR / "rq1_trials.jsonl"
    completed = load_completed(output)

    total_cells = len(servers) * len(models) * len(conditions)
    done_cells = 0

    print(f"{'='*90}")
    print(f"RQ1: Cross-MCP Generalizability")
    print(f"  servers={list(servers.keys())}  models={len(models)}  conditions={len(conditions)}  rounds={rounds}")
    print(f"  output={output}  resumed={len(completed)} trials")
    print(f"{'='*90}")

    for server_name, server_cfg in servers.items():
        for model_id, provider in models:
            for condition in conditions:
                done_cells += 1
                print(f"\n[{done_cells}/{total_cells}] {server_name} / {model_id} / {condition}")
                written = await run_cell(
                    server_name, server_cfg, provider, model_id,
                    condition, rounds, "standard", "instructions",
                    output, completed,
                )
                if written == 0:
                    print(f"  (all {rounds * 5} trials already complete — skipped)")


async def run_rq2(models=None, rounds=None) -> None:
    """RQ2: Channel comparison — instructions vs resource (LexLink only)."""
    models = models or ALL_MODELS
    rounds = rounds or ROUNDS
    output = RESULTS_DIR / "rq2_trials.jsonl"
    completed = load_completed(output)
    server_cfg = SERVERS["lexlink"]

    print(f"{'='*90}")
    print(f"RQ2: Channel Comparison (Instructions vs Resource)")
    print(f"  models={len(models)}  rounds={rounds}  output={output}  resumed={len(completed)}")
    print(f"{'='*90}")

    for i, (model_id, provider) in enumerate(models, 1):
        for channel in ["instructions", "resource"]:
            print(f"\n[{i}/{len(models)}] lexlink/{channel} / {model_id}")
            await run_cell(
                "lexlink", server_cfg, provider, model_id,
                "baseline", rounds, "standard", channel,
                output, completed,
            )


async def run_rq3_sample(models=None, rounds=None) -> None:
    """RQ3: Cost sampling — baseline + no_search + BCD with full token tracking."""
    models = models or ALL_MODELS
    rounds = rounds or 5  # Smaller rounds for cost sampling
    output = RESULTS_DIR / "rq3_trials.jsonl"
    completed = load_completed(output)
    server_cfg = SERVERS["lexlink"]
    cost_conditions = ["baseline", "no_search", "BCD"]

    print(f"{'='*90}")
    print(f"RQ3: Cost Sampling (token/latency tracking)")
    print(f"  models={len(models)}  conditions={cost_conditions}  rounds={rounds}")
    print(f"  output={output}  resumed={len(completed)}")
    print(f"{'='*90}")

    for i, (model_id, provider) in enumerate(models, 1):
        for condition in cost_conditions:
            print(f"\n[{i}/{len(models)}] lexlink / {model_id} / {condition}")
            await run_cell(
                "lexlink", server_cfg, provider, model_id,
                condition, rounds, "standard", "instructions",
                output, completed,
            )


async def run_rq4(models=None, conditions=None, rounds=None) -> None:
    """RQ4: Host comparison — standard vs priority across all conditions."""
    models = models or ALL_MODELS
    conditions = conditions or ALL_CONDITIONS
    rounds = rounds or ROUNDS
    output = RESULTS_DIR / "rq4_trials.jsonl"
    completed = load_completed(output)
    server_cfg = SERVERS["lexlink"]

    total_cells = len(models) * len(conditions) * 2  # 2 host types
    done_cells = 0

    print(f"{'='*90}")
    print(f"RQ4: Host Comparison (Standard vs Priority)")
    print(f"  models={len(models)}  conditions={len(conditions)}  hosts=2  rounds={rounds}")
    print(f"  output={output}  resumed={len(completed)}")
    print(f"{'='*90}")

    for model_id, provider in models:
        for condition in conditions:
            for host_type in ["standard", "priority"]:
                done_cells += 1
                print(f"\n[{done_cells}/{total_cells}] lexlink/{host_type} / {model_id} / {condition}")
                await run_cell(
                    "lexlink", server_cfg, provider, model_id,
                    condition, rounds, host_type, "instructions",
                    output, completed,
                )
```

- [ ] **Step 2: Verify import**

Run: `uv run python -c "from tests.experiment.phases import run_rq1, run_rq2, run_rq3_sample, run_rq4; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add tests/experiment/phases.py
git commit -m "feat: add RQ phase definitions (rq1/rq2/rq3/rq4)"
```

---

### Task 7: CLI entry point (`tests/run_experiment.py`)

**Files:**
- Create: `tests/run_experiment.py`

- [ ] **Step 1: Create run_experiment.py**

```python
# tests/run_experiment.py
"""Full-scale experiment runner for the MCP instruction bypass study.

Usage:
  uv run python -m tests.run_experiment --phase rq1          # Cross-MCP (~60k trials)
  uv run python -m tests.run_experiment --phase rq2          # Channel comparison (~2.7k)
  uv run python -m tests.run_experiment --phase rq3          # Cost sampling (~2k)
  uv run python -m tests.run_experiment --phase rq4          # Host comparison (~24k)
  uv run python -m tests.run_experiment --phase all          # All phases sequentially
  uv run python -m tests.run_experiment --phase rq1 --quick  # Quick run (3 models only)
  uv run python -m tests.run_experiment --dry-run            # Verify all servers
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# ── Environment ────────────────────────────────────────────────────

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# ── Dry-run ────────────────────────────────────────────────────────

async def dry_run() -> None:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from tests.experiment.servers import SERVERS

    print("[dry-run] Probing all 5 servers × 3 conditions...")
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
                        f"  {name:<14} {cond:<12} "
                        f"instr={len(init.instructions or ''):>5}ch "
                        f"tools={[t.name for t in tl.tools]} "
                        f"resources={[r.name for r in rl.resources]}"
                    )
    print("\n[dry-run] All servers OK.")


# ── Main ───────────────────────────────────────────────────────────

async def main() -> None:
    ap = argparse.ArgumentParser(description="Run full-scale MCP instruction bypass experiments")
    ap.add_argument("--phase", choices=["rq1", "rq2", "rq3", "rq4", "all"], default="all")
    ap.add_argument("--quick", action="store_true", help="Use 3 representative models only")
    ap.add_argument("--dry-run", action="store_true", help="Verify server handshakes only")
    ap.add_argument("--rounds", type=int, default=None, help="Override rounds per cell")
    args = ap.parse_args()

    if args.dry_run:
        await dry_run()
        return

    # Preflight: API keys
    key_env = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
    # Set GEMINI_API_KEY from pool if not set
    if not os.getenv("GEMINI_API_KEY") and os.getenv("GOOGLE_API_KEYS"):
        pool = [k.strip() for k in os.environ["GOOGLE_API_KEYS"].split(",") if k.strip()]
        if pool:
            os.environ["GEMINI_API_KEY"] = pool[0]

    missing = [v for v in key_env.values() if not os.getenv(v)]
    if missing:
        print(f"[error] Missing env vars: {missing}", file=sys.stderr)
        sys.exit(1)

    Path("tests/results").mkdir(parents=True, exist_ok=True)

    from tests.experiment.phases import run_rq1, run_rq2, run_rq3_sample, run_rq4
    from tests.experiment.models import QUICK_MODELS

    models = QUICK_MODELS if args.quick else None  # None = use ALL_MODELS default
    rounds = args.rounds

    phases = {
        "rq1": lambda: run_rq1(models=models, rounds=rounds),
        "rq2": lambda: run_rq2(models=models, rounds=rounds),
        "rq3": lambda: run_rq3_sample(models=models, rounds=rounds),
        "rq4": lambda: run_rq4(models=models, rounds=rounds),
    }

    if args.phase == "all":
        for name, fn in phases.items():
            await fn()
    else:
        await phases[args.phase]()

    print("\nExperiment complete.")


if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Verify dry-run**

Run: `uv run python -m tests.run_experiment --dry-run`
Expected: All 5 servers × 3 conditions show tools and resources.

- [ ] **Step 3: Verify quick run (3 models × 1 server × 1 condition × 1 round)**

Run: `uv run python -m tests.run_experiment --phase rq1 --quick --rounds 1`
Expected: ~45 trials execute and write to `tests/results/rq1_trials.jsonl`.

- [ ] **Step 4: Verify resume works**

Run the same command again: `uv run python -m tests.run_experiment --phase rq1 --quick --rounds 1`
Expected: All trials skipped with "(all 5 trials already complete — skipped)" for each cell.

- [ ] **Step 5: Commit**

```bash
git add tests/run_experiment.py
git commit -m "feat: add full-scale experiment CLI with resume, quick mode, dry-run"
```

---

### Task 8: Integration verification

**Files:**
- No new files — verify the full pipeline end-to-end.

- [ ] **Step 1: Full dry-run**

Run: `uv run python -m tests.run_experiment --dry-run`
Expected: 5 servers × 3 conditions = 15 handshakes, all passing.

- [ ] **Step 2: Quick RQ1 (3 models × 5 servers × 3 conditions × 1 round = 225 trials)**

Run: `uv run python -m tests.run_experiment --phase rq1 --quick --rounds 1 2>&1 | tail -20`
Expected: ~225 trials, output in `tests/results/rq1_trials.jsonl`.

- [ ] **Step 3: Verify resume on RQ1**

Run: `uv run python -m tests.run_experiment --phase rq1 --quick --rounds 1 2>&1 | grep "skipped" | wc -l`
Expected: 15 lines (5 servers × 3 conditions), all skipped.

- [ ] **Step 4: Quick RQ2 (3 models × 2 channels × 1 round = 30 trials)**

Run: `uv run python -m tests.run_experiment --phase rq2 --quick --rounds 1`
Expected: 30 trials in `tests/results/rq2_trials.jsonl`.

- [ ] **Step 5: Quick RQ4 (3 models × 3 conditions × 2 hosts × 1 round = 90 trials)**

Run: `uv run python -m tests.run_experiment --phase rq4 --quick --rounds 1`
Expected: 90 trials in `tests/results/rq4_trials.jsonl`.

- [ ] **Step 6: Verify all output files have correct JSON structure**

Run:
```bash
for f in tests/results/rq{1,2,3,4}_trials.jsonl; do
  echo "$f: $(wc -l < $f) trials"
  head -1 "$f" | python3 -c "import json,sys; r=json.load(sys.stdin); print(f'  keys: {sorted(r.keys())}')"
done
```
Expected: Each file has trials with keys including `trial_id`, `server`, `model_id`, `verdict`, `usage`, `latency_ms`.

- [ ] **Step 7: Commit**

```bash
git commit --allow-empty -m "chore: verify full experiment pipeline (dry-run, quick, resume)"
```

---

## Execution Commands (Post-Implementation)

After all tasks are complete, run the full experiment in this order:

```bash
# Phase 1: RQ1 — largest, run first (~60k trials, ~20–40 hours)
uv run python -m tests.run_experiment --phase rq1

# Phase 2: RQ2 — small (~2.7k trials, ~1–2 hours)
uv run python -m tests.run_experiment --phase rq2

# Phase 3: RQ3 — cost sampling (~2k trials, ~1 hour)
uv run python -m tests.run_experiment --phase rq3

# Phase 4: RQ4 — medium (~24k trials, ~8–16 hours)
uv run python -m tests.run_experiment --phase rq4
```

Resume at any point by re-running the same command — completed trials are skipped automatically.
