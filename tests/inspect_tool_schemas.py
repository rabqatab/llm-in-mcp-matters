"""Compares what each provider path actually receives for the same MCP tool list.

Does a real MCP handshake to the stub server, then runs the MCP Tool objects
through each provider's schema adapter and prints the result side-by-side.
Used to audit provider-neutrality of the phase3_mcp harness.
"""

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

sys.path.insert(0, "tests")
from test_phase3_mcp import tool_to_anthropic, tool_to_openai, tools_to_gemini


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "tests.stub_mcp_server"],
        env={**os.environ, "LEXLINK_STUB_CONDITION": "baseline"},
    )
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            tools = tools_result.tools

    print(f"=== Raw MCP Tool objects (from session.list_tools()) ===\n")
    for t in tools:
        print(f"--- {t.name} ---")
        print(f"  description: {(t.description or '')[:80]}")
        print(f"  inputSchema: {json.dumps(t.inputSchema, ensure_ascii=False, indent=2)}")
        print()

    print(f"\n=== Anthropic format (pass-through) ===\n")
    for a in [tool_to_anthropic(t) for t in tools]:
        print(json.dumps(a, ensure_ascii=False, indent=2))
        print()

    print(f"\n=== OpenAI format (pass-through under 'parameters') ===\n")
    for o in [tool_to_openai(t) for t in tools]:
        print(json.dumps(o, ensure_ascii=False, indent=2))
        print()

    print(f"\n=== Gemini format (reconstructed via mcp_schema_to_gemini) ===\n")
    g_tools = tools_to_gemini(tools)
    for gt in g_tools:
        for decl in gt.function_declarations:
            print(f"name: {decl.name}")
            print(f"description: {decl.description[:80]}")
            print(f"parameters (protobuf):")
            # pretty-print by converting protobuf to dict-ish via str()
            print(f"  {decl.parameters}")
            print()


if __name__ == "__main__":
    asyncio.run(main())
