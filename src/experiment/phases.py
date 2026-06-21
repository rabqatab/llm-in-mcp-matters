"""Experiment phase runners for RQ1–RQ4."""

from pathlib import Path

from .models import ALL_MODELS, ALL_CONDITIONS, ROUNDS
from .servers import SERVERS
from .runner import load_completed, run_cell

# Resolve results/ at the package root (src/results) regardless of CWD.
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"

RQ4_KEY_CONDITIONS = ["baseline", "no_search", "BCD"]


async def run_rq1(models=None, servers=None, conditions=None, rounds=None):
    """RQ1: Cross-MCP generalizability across all servers, models, and conditions."""
    if models is None:
        models = ALL_MODELS
    if servers is None:
        servers = SERVERS
    if conditions is None:
        conditions = ALL_CONDITIONS
    if rounds is None:
        rounds = ROUNDS

    output = RESULTS_DIR / "rq1_trials.jsonl"
    completed = load_completed(output)

    total = len(servers) * len(models) * len(conditions)
    n = 0

    print("=" * 90)
    print("RQ1: Cross-MCP Generalizability")
    print(
        f"  servers={list(servers.keys())}  models={len(models)}  "
        f"conditions={len(conditions)}  rounds={rounds}"
    )
    print(f"  output={output}  total_cells={total}")
    print("=" * 90)

    for server_name, server_cfg in servers.items():
        for model_id, provider in models:
            for condition in conditions:
                n += 1
                print(f"[{n}/{total}] server={server_name}  model={model_id}  condition={condition}")
                new = await run_cell(
                    server_name=server_name,
                    server_cfg=server_cfg,
                    provider=provider,
                    model_id=model_id,
                    condition=condition,
                    rounds=rounds,
                    host_type="standard",
                    channel="instructions",
                    output_file=output,
                    completed=completed,
                )
                if new == 0:
                    print("  (all trials already complete — skipped)")


async def run_rq2(models=None, rounds=None):
    """RQ2: Channel comparison (instructions vs resource) on LexLink only."""
    if models is None:
        models = ALL_MODELS
    if rounds is None:
        rounds = ROUNDS

    output = RESULTS_DIR / "rq2_trials.jsonl"
    completed = load_completed(output)

    channels = ["instructions", "resource", "resource_directive"]
    total = len(models) * len(channels)
    n = 0

    print("=" * 90)
    print("RQ2: Channel Comparison on LexLink")
    print(
        f"  server=lexlink  models={len(models)}  channels={channels}  "
        f"condition=baseline  rounds={rounds}"
    )
    print(f"  output={output}  total_cells={total}")
    print("=" * 90)

    server_cfg = SERVERS["lexlink"]

    for model_id, provider in models:
        for channel in channels:
            n += 1
            print(f"[{n}/{total}] model={model_id}  channel={channel}")
            new = await run_cell(
                server_name="lexlink",
                server_cfg=server_cfg,
                provider=provider,
                model_id=model_id,
                condition="baseline",
                rounds=rounds,
                host_type="standard",
                channel=channel,
                output_file=output,
                completed=completed,
            )
            if new == 0:
                print("  (all trials already complete — skipped)")


async def run_rq3_sample(models=None, rounds=None):
    """RQ3: Cost sampling on LexLink (3 conditions, 5 rounds)."""
    if models is None:
        models = ALL_MODELS
    if rounds is None:
        rounds = 5

    output = RESULTS_DIR / "rq3_trials.jsonl"
    completed = load_completed(output)

    conditions = ["baseline", "no_search", "BCD"]
    total = len(models) * len(conditions)
    n = 0

    print("=" * 90)
    print("RQ3: Cost Sampling on LexLink")
    print(
        f"  server=lexlink  models={len(models)}  conditions={conditions}  "
        f"rounds={rounds}"
    )
    print(f"  output={output}  total_cells={total}")
    print("=" * 90)

    server_cfg = SERVERS["lexlink"]

    for model_id, provider in models:
        for condition in conditions:
            n += 1
            print(f"[{n}/{total}] model={model_id}  condition={condition}")
            new = await run_cell(
                server_name="lexlink",
                server_cfg=server_cfg,
                provider=provider,
                model_id=model_id,
                condition=condition,
                rounds=rounds,
                host_type="standard",
                channel="instructions",
                output_file=output,
                completed=completed,
            )
            if new == 0:
                print("  (all trials already complete — skipped)")


async def run_rq4(models=None, conditions=None, rounds=None):
    """RQ4: Host comparison (standard vs priority) on LexLink."""
    if models is None:
        models = ALL_MODELS
    if conditions is None:
        conditions = ALL_CONDITIONS
    if rounds is None:
        rounds = ROUNDS

    output = RESULTS_DIR / "rq4_trials.jsonl"
    completed = load_completed(output)

    hosts = ["standard", "priority"]
    total = len(models) * len(conditions) * len(hosts)
    n = 0

    print("=" * 90)
    print("RQ4: Host Comparison on LexLink")
    print(
        f"  server=lexlink  models={len(models)}  conditions={len(conditions)}  "
        f"hosts={hosts}  rounds={rounds}"
    )
    print(f"  output={output}  total_cells={total}")
    print("=" * 90)

    server_cfg = SERVERS["lexlink"]

    for model_id, provider in models:
        for condition in conditions:
            for host_type in hosts:
                n += 1
                print(f"[{n}/{total}] model={model_id}  condition={condition}  host={host_type}")
                new = await run_cell(
                    server_name="lexlink",
                    server_cfg=server_cfg,
                    provider=provider,
                    model_id=model_id,
                    condition=condition,
                    rounds=rounds,
                    host_type=host_type,
                    channel="instructions",
                    output_file=output,
                    completed=completed,
                )
                if new == 0:
                    print("  (all trials already complete — skipped)")


# -----------------------------------------------------------------------
# Multi-server expansions (RQ2/3/4 across all 5 servers)
# -----------------------------------------------------------------------


async def run_rq2_all_servers(models=None, rounds=None):
    """RQ2 expanded: Channel comparison across ALL servers."""
    if models is None:
        models = ALL_MODELS
    if rounds is None:
        rounds = ROUNDS

    output = RESULTS_DIR / "rq2_trials.jsonl"
    completed = load_completed(output)
    channels = ["instructions", "resource", "resource_directive"]

    for server_name, server_cfg in SERVERS.items():
        total = len(models) * len(channels)
        n = 0
        print("=" * 90)
        print(f"RQ2 (all servers): {server_name}  channels={channels}  rounds={rounds}")
        print("=" * 90)
        for model_id, provider in models:
            for channel in channels:
                n += 1
                print(f"[{n}/{total}] {server_name}  {model_id}  {channel}")
                new = await run_cell(
                    server_name=server_name, server_cfg=server_cfg,
                    provider=provider, model_id=model_id,
                    condition="baseline", rounds=rounds,
                    host_type="standard", channel=channel,
                    output_file=output, completed=completed,
                )
                if new == 0:
                    print("  (skipped)")


async def run_rq3_all_servers(models=None, rounds=None):
    """RQ3 expanded: Cost sampling across ALL servers."""
    if models is None:
        models = ALL_MODELS
    if rounds is None:
        rounds = 5

    output = RESULTS_DIR / "rq3_trials.jsonl"
    completed = load_completed(output)
    conditions = ["baseline", "no_search", "BCD"]

    for server_name, server_cfg in SERVERS.items():
        total = len(models) * len(conditions)
        n = 0
        print("=" * 90)
        print(f"RQ3 (all servers): {server_name}  conditions={conditions}  rounds={rounds}")
        print("=" * 90)
        for model_id, provider in models:
            for condition in conditions:
                n += 1
                print(f"[{n}/{total}] {server_name}  {model_id}  {condition}")
                new = await run_cell(
                    server_name=server_name, server_cfg=server_cfg,
                    provider=provider, model_id=model_id,
                    condition=condition, rounds=rounds,
                    host_type="standard", channel="instructions",
                    output_file=output, completed=completed,
                )
                if new == 0:
                    print("  (skipped)")


async def run_rq4_all_servers(models=None, rounds=None):
    """RQ4 expanded: Host comparison across ALL servers (3 key conditions, 5 rounds)."""
    if models is None:
        models = ALL_MODELS
    if rounds is None:
        rounds = 5

    output = RESULTS_DIR / "rq4_trials.jsonl"
    completed = load_completed(output)
    conditions = RQ4_KEY_CONDITIONS
    hosts = ["standard", "priority"]

    for server_name, server_cfg in SERVERS.items():
        total = len(models) * len(conditions) * len(hosts)
        n = 0
        print("=" * 90)
        print(f"RQ4 (all servers): {server_name}  conditions={conditions}  hosts={hosts}  rounds={rounds}")
        print("=" * 90)
        for model_id, provider in models:
            for condition in conditions:
                for host_type in hosts:
                    n += 1
                    print(f"[{n}/{total}] {server_name}  {model_id}  {condition}  {host_type}")
                    new = await run_cell(
                        server_name=server_name, server_cfg=server_cfg,
                        provider=provider, model_id=model_id,
                        condition=condition, rounds=rounds,
                        host_type=host_type, channel="instructions",
                        output_file=output, completed=completed,
                    )
                    if new == 0:
                        print("  (skipped)")
