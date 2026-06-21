"""CLI entry point for the MCP instruction-identity experiment (RQ1–RQ4).

Usage examples::

    uv run python -m tests.run_experiment --phase rq1
    uv run python -m tests.run_experiment --phase rq1 --quick --rounds 1
    uv run python -m tests.run_experiment --dry-run
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ---------------------------------------------------------------------------
# Environment setup
# ---------------------------------------------------------------------------

def _setup_env() -> None:
    """Load .env from project root and resolve GEMINI_API_KEY from pool."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(env_path)

    if not os.getenv("GEMINI_API_KEY") and os.getenv("GOOGLE_API_KEYS"):
        pool = [k.strip() for k in os.environ["GOOGLE_API_KEYS"].split(",") if k.strip()]
        if pool:
            os.environ["GEMINI_API_KEY"] = pool[0]


# ---------------------------------------------------------------------------
# Dry-run probe
# ---------------------------------------------------------------------------

_DRY_RUN_CONDITIONS = ["baseline", "no_search", "BCD"]


async def _probe_server(server_name: str, server_cfg: dict, condition: str) -> None:
    """Spawn one server under *condition*, handshake, and print a summary line."""
    env = {**os.environ, server_cfg["condition_env"]: condition}
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", server_cfg["module"]],
        env=env,
    )

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init_result = await session.initialize()
            instructions: str = init_result.instructions or ""

            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]

            try:
                resources_result = await session.list_resources()
                resource_names = [str(r.uri) for r in resources_result.resources]
            except Exception:
                resource_names = []

    instr_len = len(instructions)
    tools_str = ", ".join(tool_names) if tool_names else "(none)"
    res_str = ", ".join(resource_names) if resource_names else "(none)"

    print(
        f"  server={server_name:<12}  condition={condition:<10}  "
        f"instr={instr_len:>6}chars  "
        f"tools=[{tools_str}]  resources=[{res_str}]"
    )


async def _dry_run() -> None:
    """Probe all servers × 3 conditions without making any LLM API calls."""
    from tests.experiment.servers import SERVERS

    print("[dry-run] Probing servers…")
    total = len(SERVERS) * len(_DRY_RUN_CONDITIONS)
    n = 0

    for server_name, server_cfg in SERVERS.items():
        for condition in _DRY_RUN_CONDITIONS:
            n += 1
            print(f"[{n}/{total}] ", end="", flush=True)
            await _probe_server(server_name, server_cfg, condition)

    print()
    print("[dry-run] All servers OK.")


# ---------------------------------------------------------------------------
# Key validation
# ---------------------------------------------------------------------------

_REQUIRED_KEYS = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"]


def _check_api_keys() -> None:
    """Exit with an error message if any required API key is missing."""
    missing = [k for k in _REQUIRED_KEYS if not os.getenv(k)]
    if missing:
        print(f"ERROR: Missing required API key(s): {', '.join(missing)}", file=sys.stderr)
        print(
            "Set them in the project .env file or as environment variables.",
            file=sys.stderr,
        )
        sys.exit(1)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    parser = argparse.ArgumentParser(
        prog="tests.run_experiment",
        description="Run MCP instruction-identity experiment (RQ1–RQ4).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--phase",
        choices=["rq1", "rq2", "rq3", "rq4", "all"],
        default="all",
        help="Which research question to run (default: all).",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Use QUICK_MODELS (3 models) instead of ALL_MODELS.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        dest="dry_run",
        help="Verify server handshakes only; no API calls.",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=None,
        metavar="N",
        help="Override rounds per cell (default: use phase default).",
    )

    args = parser.parse_args()

    # 1. Load environment
    _setup_env()

    # 2. Dry-run: probe only, then exit
    if args.dry_run:
        await _dry_run()
        return

    # 3. Validate API keys
    _check_api_keys()

    # 4. Ensure results directory exists
    results_dir = Path(__file__).resolve().parent / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    # 5. Import phase runners and model list
    from tests.experiment.phases import run_rq1, run_rq2, run_rq3_sample, run_rq4
    from tests.experiment.models import QUICK_MODELS

    models = QUICK_MODELS if args.quick else None
    rounds = args.rounds  # None means "use phase default"

    # 6. Build phase dispatch table
    phases = {
        "rq1": lambda: run_rq1(models=models, rounds=rounds),
        "rq2": lambda: run_rq2(models=models, rounds=rounds),
        "rq3": lambda: run_rq3_sample(models=models, rounds=rounds),
        "rq4": lambda: run_rq4(models=models, rounds=rounds),
    }

    # 7. Run selected phase(s)
    if args.phase == "all":
        for name in ["rq1", "rq2", "rq3", "rq4"]:
            await phases[name]()
    else:
        await phases[args.phase]()

    print("Experiment complete.")


if __name__ == "__main__":
    asyncio.run(main())
