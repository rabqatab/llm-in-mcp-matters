"""Compute latency savings from EMBED vs SEARCH decisions, per model.

What we have:
  - first-turn LLM latency (latency_ms) per trial
  - verdict classification

What we compute:
  1. Per-model average first-turn latency for EMBED vs SEARCH trials
  2. Assuming standard multi-turn workflow costs, estimate end-to-end savings
  3. Back-of-envelope token cost savings using provider pricing

Assumptions (editable at top):
  - eflaw_search external API call: 400ms avg (LexLink production estimate)
  - eflaw_service external API call: 500ms avg
  - A "SEARCH path" has 3 LLM turns, an "EMBED path" has 2 LLM turns
  - Per-turn token overhead in SEARCH path: +1500 input tokens (search result list)
                                              +50 output tokens (extra tool call)
  - Final-answer turn is the same for both paths (excluded from savings)
"""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

TRIALS = Path("tests/results/phase3_trials.jsonl")

# ── Assumptions (adjust if LexLink production logs give better numbers) ──
EFLAW_SEARCH_MS = 400    # typical latency of one eflaw_search call
EFLAW_SERVICE_MS = 500   # typical latency of one eflaw_service call

EXTRA_INPUT_TOKENS = 1500  # search result list size in conversation history
EXTRA_OUTPUT_TOKENS = 50   # the extra eflaw_service tool call

# Provider pricing (USD per 1M tokens) — approximate as of 2026-04
PRICING = {
    "anthropic": {  # Claude Sonnet 4.5 representative
        "input": 3.00,
        "output": 15.00,
    },
    "gemini": {  # Gemini 2.5 Flash representative
        "input": 0.075,
        "output": 0.30,
    },
    "openai": {  # GPT-5 representative
        "input": 1.25,
        "output": 10.00,
    },
}


def strict_verdict(r: dict) -> str:
    fc = r.get("first_tool_call", {}) or {}
    name = fc.get("name", "")
    args = fc.get("arguments", {}) or {}
    exp = r.get("expected_id")
    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == exp:
        return "EMBED"
    if name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "EMBED_WRONG_ID"
    if name == "lookup_law_id":
        return "LOOKUP"
    if name == "eflaw_search":
        return "SEARCH"
    return "OTHER"


def load_latencies() -> dict:
    """Bucket latencies by (provider, model_id, verdict)."""
    buckets = defaultdict(list)
    with open(TRIALS) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            v = strict_verdict(r)
            if v in ("EMBED_WRONG_ID", "OTHER"):
                continue
            lat = r.get("latency_ms")
            if lat is None or lat <= 0:
                continue
            key = (r["provider"], r["model_id"], v)
            buckets[key].append(lat)
    return buckets


def main() -> None:
    buckets = load_latencies()

    # Aggregate per model
    per_model = defaultdict(dict)
    for (provider, model, verdict), lats in buckets.items():
        per_model[(provider, model)][verdict] = {
            "n": len(lats),
            "mean_ms": mean(lats),
            "median_ms": median(lats),
        }

    # ── Print first-turn latency comparison ──
    print("=" * 110)
    print("First-turn LLM latency per model (measured, no assumptions)")
    print("=" * 110)
    hdr = f"{'provider':<10} {'model':<32} {'EMBED (n, mean)':<22} {'SEARCH (n, mean)':<22} {'Δ (S−E) ms':>12}"
    print(hdr)
    print("-" * len(hdr))
    for (prov, model), by_v in sorted(per_model.items()):
        e = by_v.get("EMBED", {})
        s = by_v.get("SEARCH", {})
        e_cell = f"n={e.get('n', 0):>4}  {e.get('mean_ms', 0):>6.0f}ms" if e else f"{'(none)':>22}"
        s_cell = f"n={s.get('n', 0):>4}  {s.get('mean_ms', 0):>6.0f}ms" if s else f"{'(none)':>22}"
        if e and s:
            delta = s["mean_ms"] - e["mean_ms"]
            delta_str = f"{delta:+8.0f}"
        else:
            delta_str = "—"
        print(f"{prov:<10} {model:<32} {e_cell:<22} {s_cell:<22} {delta_str:>12}")

    # ── End-to-end latency savings estimate ──
    print()
    print("=" * 110)
    print("Estimated end-to-end savings per query when model uses EMBED instead of SEARCH")
    print("=" * 110)
    print(f"Assumptions: eflaw_search={EFLAW_SEARCH_MS}ms, eflaw_service={EFLAW_SERVICE_MS}ms")
    print(f"             EMBED path = 2 LLM turns + 1 eflaw_service call")
    print(f"             SEARCH path = 3 LLM turns + 1 eflaw_search + 1 eflaw_service call")
    print(f"             Savings = (3−2)×first_turn_latency + 1×eflaw_search_latency")
    print()
    hdr = f"{'provider':<10} {'model':<32} {'avg 1st turn':<14} {'latency save':<14} {'$/1M queries':<14}"
    print(hdr)
    print("-" * len(hdr))

    for (prov, model), by_v in sorted(per_model.items()):
        if "EMBED" not in by_v and "SEARCH" not in by_v:
            continue
        # Use whichever we have more of as the baseline first-turn latency
        if "EMBED" in by_v and "SEARCH" in by_v:
            turn_ms = (by_v["EMBED"]["mean_ms"] + by_v["SEARCH"]["mean_ms"]) / 2
        else:
            turn_ms = list(by_v.values())[0]["mean_ms"]

        latency_save_ms = turn_ms + EFLAW_SEARCH_MS  # 1 extra LLM turn + 1 extra eflaw_search call
        # Note: EMBED avoids the search result also coming back, but we ignore that delta for now

        # Token cost savings — 1 extra turn processes the search result list
        pricing = PRICING.get(prov, {"input": 1.0, "output": 10.0})
        extra_input_cost = EXTRA_INPUT_TOKENS * pricing["input"] / 1_000_000
        extra_output_cost = EXTRA_OUTPUT_TOKENS * pricing["output"] / 1_000_000
        per_query_cost_usd = extra_input_cost + extra_output_cost
        per_1m_queries_usd = per_query_cost_usd * 1_000_000

        print(
            f"{prov:<10} {model:<32} {turn_ms:>6.0f}ms     "
            f"{latency_save_ms:>6.0f}ms     "
            f"${per_1m_queries_usd:>10,.0f}"
        )


if __name__ == "__main__":
    main()
