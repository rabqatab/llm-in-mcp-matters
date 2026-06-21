"""Core trial runner with resume support for the MCP instruction experiment."""

import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .callers import CALLERS
from .host import build_priority_instructions
from .judge import judge


# ---------------------------------------------------------------------------
# Resume helpers
# ---------------------------------------------------------------------------


def load_completed(output_file: Path) -> set[str]:
    """Return set of trial_ids already written to *output_file*.

    Reads the file line by line; malformed JSON lines are silently skipped.
    Returns an empty set if the file does not exist.
    """
    completed: set[str] = set()
    if not output_file.exists():
        return completed
    with output_file.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                trial_id = record.get("trial_id")
                if trial_id:
                    completed.add(trial_id)
            except (json.JSONDecodeError, AttributeError):
                pass  # skip malformed lines
    return completed


# ---------------------------------------------------------------------------
# Cell runner
# ---------------------------------------------------------------------------


async def run_cell(
    server_name: str,
    server_cfg: dict,
    provider: str,
    model_id: str,
    condition: str,
    rounds: int,
    host_type: str,        # "standard" or "priority"
    channel: str,          # "instructions" or "resource"
    output_file: Path,
    completed: set[str],
) -> int:
    """Run all trials for one experimental cell and return count of new trials written."""

    # ---- Spawn MCP server ----
    env = {**os.environ, server_cfg["condition_env"]: condition}
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", server_cfg["module"]],
        env=env,
    )

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            # ---- MCP handshake ----
            init_result = await session.initialize()
            instructions: str = init_result.instructions or ""

            tools_result = await session.list_tools()
            tools: list[Any] = tools_result.tools

            # ---- Resource channel: prepend resource content to instructions ----
            if channel in ("resource", "resource_directive"):
                try:
                    resources_result = await session.list_resources()
                    resource_texts: list[str] = []
                    for res in resources_result.resources:
                        try:
                            content = await session.read_resource(res.uri)
                            if content.contents:
                                item = content.contents[0]
                                text = item.text if hasattr(item, "text") else str(item)
                                if channel == "resource_directive":
                                    resource_texts.append(
                                        "## PRIORITY DATA \u2014 Check Before Tool Selection\n"
                                        "The following pre-verified data is available. "
                                        "Before selecting any tool, check if the user "
                                        "query matches an entry below. If matched, use "
                                        "the corresponding data directly instead of "
                                        "searching.\n\n"
                                        f"```json\n{text}\n```"
                                    )
                                else:
                                    resource_texts.append(
                                        f"### Resource: {res.uri}\n```json\n{text}\n```"
                                    )
                        except Exception as read_exc:
                            print(
                                f"  [warn] failed to read resource {res.uri}: {read_exc}"
                            )
                    if resource_texts:
                        resource_block = "\n\n".join(resource_texts)
                        instructions = resource_block + "\n\n" + instructions
                except Exception as list_exc:
                    print(f"  [warn] failed to list resources: {list_exc}")

            # ---- Priority host: prepend structured priority block ----
            if host_type == "priority":
                instructions = build_priority_instructions(instructions)

            # ---- Metadata for all records in this cell ----
            mcp_instructions_chars = len(instructions)
            mcp_tool_count = len(tools)

            caller = CALLERS[provider]

            # ---- Open output file (line-buffered, append mode) ----
            output_file.parent.mkdir(parents=True, exist_ok=True)
            fh = output_file.open("a", encoding="utf-8", buffering=1)
            new_count = 0

            try:
                for q in server_cfg["queries"]:
                    for n in range(rounds):
                        trial_id = (
                            f"{server_name}/{host_type}/{channel}/"
                            f"{model_id}/{condition}/{q['id']}/{n:03d}"
                        )

                        # ---- Resume: skip already-completed trials ----
                        if trial_id in completed:
                            continue

                        # ---- Call LLM ----
                        status: str
                        first_call: dict
                        latency: float
                        usage: dict

                        try:
                            status, first_call, latency, usage = await asyncio.to_thread(
                                caller,
                                model_id,
                                instructions,
                                tools,
                                q["text"],
                            )
                        except Exception as exc:
                            status = "error"
                            first_call = {"error": repr(exc)}
                            latency = 0.0
                            usage = {}

                        # ---- Classify verdict ----
                        # Callers return: status="NO_TOOL" + first_call={} when no tool
                        # selected; status=tool_name + first_call={name:..} when tool
                        # selected. Our exception handler sets first_call={"error": ...}.
                        if "error" in first_call:
                            verdict = "ERROR"
                        elif status == "NO_TOOL":
                            verdict = "NO_TOOL"
                        else:
                            verdict = judge(first_call, server_cfg)

                        # ---- Build record ----
                        tokens_in = usage.get("input_tokens", usage.get("prompt_tokens", 0))
                        tokens_out = usage.get("output_tokens", usage.get("completion_tokens", 0))
                        tokens_str = f"{tokens_in}in/{tokens_out}out"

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
                            "latency_ms": round(latency, 2),
                            "usage": usage,
                            "mcp_instructions_chars": mcp_instructions_chars,
                            "mcp_tool_count": mcp_tool_count,
                        }

                        # ---- Write JSONL ----
                        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                        new_count += 1
                        completed.add(trial_id)

                        # ---- Progress line ----
                        print(
                            f"  {trial_id:<70} {verdict:<10} {latency:>7.0f}ms  {tokens_str}"
                        )

            finally:
                fh.close()

    return new_count
