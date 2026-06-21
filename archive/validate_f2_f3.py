"""Targeted MCP-route validation runs for Findings 2 and 3.

Runs a minimal cell-picked subset that maps 1:1 to the paper's narrative hooks:

  Phase A (Finding 2: provider-level divergence in R_no_embed)
    - claude-sonnet-4-5 R_no_embed      (paper: E=0, S=0, R=100 → lookup-dominant)
    - gemini-2.5-flash  R_no_embed      (paper: E=0, S=71, R=27 → search-dominant)
    - gpt-5             R_no_embed      (paper: E=0, S=86, R=14 → search-dominant)

  Phase B (Finding 3: GPT-5.2 factorial backfire + recovery)
    - gpt-5.2 baseline                  (paper: 5%)
    - gpt-5.2 B                         (paper: 0%  — the backfire)
    - gpt-5.2 BC                        (paper: 100% — the recovery)
    - gpt-5.2 BCD                       (paper: 77% — the recipe)

  Phase C (Finding 3: BCD recipe holds on other models)
    - gemini-2.5-flash BCD              (paper: 57%)
    - gpt-5            BCD              (paper: 100%)

Output: appended to tests/results/phase3_mcp_trials.jsonl with trial_ids
prefixed `mcp_f2f3/...` so later analysis can isolate this run.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, "tests")
from test_phase3_mcp import run_condition, TRIALS_FILE, RESULTS_DIR  # noqa: E402


TRIAL_SPEC = [
    # (provider, model_id, condition, rounds)
    # Phase A — Finding 2 three-provider R_no_embed divergence
    ("anthropic", "claude-sonnet-4-5-20250929", "R_no_embed", 3),
    ("gemini",    "gemini-2.5-flash",           "R_no_embed", 3),
    ("openai",    "gpt-5",                      "R_no_embed", 3),

    # Phase B — Finding 3 backfire arc on gpt-5.2
    ("openai",    "gpt-5.2",                    "baseline",   3),
    ("openai",    "gpt-5.2",                    "B",          3),
    ("openai",    "gpt-5.2",                    "BC",         3),
    ("openai",    "gpt-5.2",                    "BCD",        3),

    # Phase C — Finding 3 BCD recipe spot-check
    ("gemini",    "gemini-2.5-flash",           "BCD",        3),
    ("openai",    "gpt-5",                      "BCD",        3),
]


async def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fh = open(TRIALS_FILE, "a", buffering=1)

    def writer(record: dict) -> None:
        # Tag this run so analysis can isolate it from earlier cells
        record = {**record, "phase": "f2_f3"}
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    total_cells = len(TRIAL_SPEC)
    trials_per_cell = 5 * 3  # 5 queries × 3 rounds
    print(f"=== F2/F3 targeted validation ===")
    print(f"cells:  {total_cells}")
    print(f"trials: {total_cells * trials_per_cell}")
    print()

    try:
        for i, (provider, model_id, condition, rounds) in enumerate(TRIAL_SPEC, 1):
            print(f"[{i}/{total_cells}] {provider} / {model_id} / {condition}")
            await run_condition(provider, model_id, condition, rounds, writer)
            print()
    finally:
        fh.close()

    print(f"Done. Trials appended to {TRIALS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
