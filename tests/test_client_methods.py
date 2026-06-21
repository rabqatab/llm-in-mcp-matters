"""
Test: MCP Client Method Usage Divergence

Connects to the LexLink MCP server as 11 simulated client types,
each calling only the MCP method subset observed in production logs.
The baseline client exercises ALL 7 MCP method types to validate
that resources/read and prompts/get actually work.

Usage:
    uv run python tests/test_client_methods.py
"""

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import Implementation

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SERVER_URL = "https://lexlink-ko-mcp.ngrok.io/mcp"
SESSIONS_PER_CLIENT = 50
RESULTS_DIR = Path(__file__).parent / "results"
OUTPUT_FILE = RESULTS_DIR / "client_methods_raw.jsonl"

# ---------------------------------------------------------------------------
# Client profiles: method subsets matching production behavior
# ---------------------------------------------------------------------------
# Trackable MCP methods:
#   initialize, tools/list, resources/list, prompts/list,
#   resources/read, prompts/get, tools/call

CLIENT_PROFILES = {
    "PlayMCP": {
        "version": "2025.0.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "Kakao PlayMCP — never discovers resources/prompts",
    },
    "Anthropic": {
        "version": "2025.1.0",
        "methods": ["initialize", "tools/list", "resources/list", "prompts/list", "tools/call"],
        "description": "Anthropic API — discovers but never consumes resources/prompts",
    },
    "Claude-User": {
        "version": "1.0.0",
        "methods": ["initialize", "tools/list", "resources/list", "prompts/list", "tools/call"],
        "description": "Claude desktop — discovers but never consumes resources/prompts",
    },
    "openai-mcp": {
        "version": "0.1.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "OpenAI MCP bridge — tools only",
    },
    "cursor-vscode": {
        "version": "0.45.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "Cursor IDE — tools only",
    },
    "windsurf": {
        "version": "1.0.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "Windsurf IDE — tools only",
    },
    "zed-editor": {
        "version": "0.170.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "Zed editor — tools only",
    },
    "cline": {
        "version": "3.0.0",
        "methods": ["initialize", "tools/list", "list_resources", "tools/call"],
        "description": "Cline — discovers resources but not prompts",
    },
    "continue-dev": {
        "version": "0.9.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "Continue.dev — tools only",
    },
    "copilot-mcp": {
        "version": "0.1.0",
        "methods": ["initialize", "tools/list", "tools/call"],
        "description": "GitHub Copilot MCP — tools only",
    },
    "mcp-baseline-full": {
        "version": "1.0.0",
        "methods": [
            "initialize", "tools/list", "resources/list", "prompts/list",
            "resources/read", "prompts/get", "tools/call",
        ],
        "description": "Baseline — calls ALL 7 MCP method types",
    },
}


# ---------------------------------------------------------------------------
# Session runner
# ---------------------------------------------------------------------------
async def run_session(client_name: str, profile: dict, session_index: int) -> dict:
    """Run a single MCP session as a simulated client type."""
    record = {
        "client": client_name,
        "version": profile["version"],
        "session_index": session_index,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "methods_called": [],
        "methods_results": {},
        "errors": [],
    }

    start = time.monotonic()
    methods = profile["methods"]

    try:
        async with streamablehttp_client(url=SERVER_URL, timeout=30) as (
            read_stream,
            write_stream,
            get_session_id,
        ):
            async with ClientSession(
                read_stream,
                write_stream,
                client_info=Implementation(name=client_name, version=profile["version"]),
            ) as session:

                # ---- initialize (required first) ----
                if "initialize" in methods:
                    init = await session.initialize()
                    record["methods_called"].append("initialize")
                    caps = init.capabilities
                    record["methods_results"]["initialize"] = {
                        "server_name": init.serverInfo.name if init.serverInfo else None,
                        "protocol_version": init.protocolVersion,
                        "capabilities": {
                            "tools": caps.tools is not None if caps else False,
                            "resources": caps.resources is not None if caps else False,
                            "prompts": caps.prompts is not None if caps else False,
                        },
                    }

                # ---- tools/list ----
                if "tools/list" in methods:
                    tools = await session.list_tools()
                    record["methods_called"].append("tools/list")
                    record["methods_results"]["tools/list"] = {
                        "count": len(tools.tools),
                        "tool_names": [t.name for t in tools.tools],
                    }

                # ---- resources/list ----
                if "resources/list" in methods or "list_resources" in methods:
                    resources = await session.list_resources()
                    record["methods_called"].append("resources/list")
                    record["methods_results"]["resources/list"] = {
                        "count": len(resources.resources),
                        "resource_uris": [str(r.uri) for r in resources.resources],
                    }

                # ---- prompts/list ----
                if "prompts/list" in methods:
                    prompts = await session.list_prompts()
                    record["methods_called"].append("prompts/list")
                    record["methods_results"]["prompts/list"] = {
                        "count": len(prompts.prompts),
                        "prompt_names": [p.name for p in prompts.prompts],
                    }

                # ---- resources/read ----
                if "resources/read" in methods:
                    try:
                        res = await session.read_resource(
                            "lexlink://laws/frequently-used"
                        )
                        record["methods_called"].append("resources/read")
                        contents = res.contents
                        preview = None
                        if contents and hasattr(contents[0], "text"):
                            preview = str(contents[0].text)[:300]
                        record["methods_results"]["resources/read"] = {
                            "uri": "lexlink://laws/frequently-used",
                            "content_count": len(contents),
                            "content_preview": preview,
                        }
                    except Exception as e:
                        record["methods_called"].append("resources/read")
                        record["methods_results"]["resources/read"] = {"error": str(e)}
                        record["errors"].append({"method": "resources/read", "error": str(e)})

                # ---- prompts/get ----
                if "prompts/get" in methods:
                    try:
                        prompt = await session.get_prompt(
                            "search-korean-law",
                            arguments={"law_name": "민법"},
                        )
                        record["methods_called"].append("prompts/get")
                        record["methods_results"]["prompts/get"] = {
                            "prompt_name": "search-korean-law",
                            "message_count": len(prompt.messages),
                            "description": prompt.description,
                        }
                    except Exception as e:
                        record["methods_called"].append("prompts/get")
                        record["methods_results"]["prompts/get"] = {"error": str(e)}
                        record["errors"].append({"method": "prompts/get", "error": str(e)})

                # ---- tools/call ----
                if "tools/call" in methods:
                    try:
                        result = await session.call_tool(
                            "eflaw_search",
                            arguments={"query": "민법"},
                        )
                        record["methods_called"].append("tools/call")
                        record["methods_results"]["tools/call"] = {
                            "tool_name": "eflaw_search",
                            "is_error": bool(result.isError) if result.isError else False,
                            "content_count": len(result.content),
                        }
                    except Exception as e:
                        record["methods_called"].append("tools/call")
                        record["methods_results"]["tools/call"] = {"error": str(e)}
                        record["errors"].append({"method": "tools/call", "error": str(e)})

                record["session_id"] = get_session_id()

    except Exception as e:
        record["errors"].append({"method": "connection", "error": str(e)})

    record["duration_ms"] = round((time.monotonic() - start) * 1000, 2)
    return record


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
async def main():
    total = len(CLIENT_PROFILES) * SESSIONS_PER_CLIENT
    print("=" * 70)
    print("MCP Client Method Usage Divergence Test")
    print(f"Server:   {SERVER_URL}")
    print(f"Clients:  {len(CLIENT_PROFILES)} types × {SESSIONS_PER_CLIENT} sessions = {total} total")
    print("=" * 70)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    all_results: list[dict] = []

    for client_name, profile in CLIENT_PROFILES.items():
        print(f"\n{'─' * 70}")
        print(f"  {client_name} — {profile['description']}")
        print(f"  Methods: {profile['methods']}")
        print(f"{'─' * 70}")

        for i in range(SESSIONS_PER_CLIENT):
            tag = f"[{i+1}/{SESSIONS_PER_CLIENT}]"
            print(f"  {tag} {client_name}...", end="", flush=True)

            result = await run_session(client_name, profile, i + 1)
            all_results.append(result)

            errors = result["errors"]
            status = "OK" if not errors else f"ERR({len(errors)})"
            ms = result["duration_ms"]
            called = result["methods_called"]
            print(f" {status} {ms:.0f}ms  methods={called}")

            # Brief pause to avoid overwhelming the server
            await asyncio.sleep(0.5)

    # ---- Write results ----
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for r in all_results:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")

    # ---- Summary ----
    print(f"\n{'=' * 70}")
    print(f"Results saved to: {OUTPUT_FILE}")
    print(f"Total sessions: {len(all_results)}")
    errors_total = sum(1 for r in all_results if r["errors"])
    print(f"Sessions with errors: {errors_total}")

    print(f"\n{'─' * 70}")
    print("Per-client summary:")
    for client_name in CLIENT_PROFILES:
        cr = [r for r in all_results if r["client"] == client_name]
        errs = sum(1 for r in cr if r["errors"])
        methods_seen = set()
        for r in cr:
            methods_seen.update(r["methods_called"])
        print(f"  {client_name:22s}  {len(cr)} sessions  "
              f"{errs} errors  methods={sorted(methods_seen)}")

    # ---- Validate baseline ----
    baseline = [r for r in all_results if r["client"] == "mcp-baseline-full"]
    expected = {"initialize", "tools/list", "resources/list", "prompts/list",
                "resources/read", "prompts/get", "tools/call"}
    all_ok = True
    for r in baseline:
        missing = expected - set(r["methods_called"])
        if missing:
            print(f"\n  WARNING: baseline session {r['session_index']} missing: {missing}")
            all_ok = False
        if r["errors"]:
            print(f"\n  WARNING: baseline session {r['session_index']} errors: {r['errors']}")
            all_ok = False
    if all_ok and baseline:
        print(f"\n  ✓ Baseline client: all {len(baseline)} sessions called all 7 method types")


if __name__ == "__main__":
    asyncio.run(main())
