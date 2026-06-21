"""Dry-run check for the stub MCP server — no LLM calls.

Spawns src/servers/stub_mcp_server.py via stdio, performs the real MCP initialize
handshake, reads back the server's `instructions` field and `tools/list`
response, and prints both. If this works, the proper-MCP-host harness will
work; if it doesn't, we fix it here before spending API credits.
"""

import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def probe(condition: str) -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.servers.stub_mcp_server"],
        env={**os.environ, "LEXLINK_STUB_CONDITION": condition},
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init_result = await session.initialize()
            tools_result = await session.list_tools()

            print(f"\n=== condition={condition} ===")
            print(f"protocol: {init_result.protocolVersion}")
            print(f"serverInfo: {init_result.serverInfo}")
            print(
                f"instructions: {len(init_result.instructions or '')} chars, "
                f"starts with: {(init_result.instructions or '')[:80]!r}"
            )
            print(f"tools ({len(tools_result.tools)}):")
            for t in tools_result.tools:
                desc_head = (t.description or "")[:70].replace("\n", " ")
                print(f"  - {t.name}: {desc_head}")


async def main() -> None:
    for cond in ["baseline", "no_search", "BCD", "R_no_embed", "R_no_search"]:
        await probe(cond)


if __name__ == "__main__":
    asyncio.run(main())
