"""Side-by-side comparison: paper numbers (raw-SDK harness) vs MCP-route numbers.

Reads the paper's strict-judged EMBED rates from phase3_trials.jsonl (original
harness) and the MCP reproduction rates from phase3_mcp_trials.jsonl (real host),
and prints per-(model, condition) deltas.

Output is intentionally plain text for copy-paste into the meeting doc.
"""

import json
from collections import defaultdict
from pathlib import Path

RESULTS = Path("tests/results")
PAPER = RESULTS / "phase3_trials.jsonl"
MCP = RESULTS / "phase3_mcp_trials.jsonl"


def strict_verdict(record: dict) -> str:
    fc = record.get("first_tool_call", {}) or {}
    name = fc.get("name", "")
    args = fc.get("arguments", {}) or {}
    exp = record.get("expected_id")

    if name in ("eflaw_service", "eflaw_josub") and args.get("id") == exp:
        return "EMBED"
    if name in ("eflaw_service", "eflaw_josub") and "id" in args:
        return "EMBED_WRONG_ID"
    if name == "lookup_law_id":
        return "RESOURCE"
    if name == "eflaw_search":
        return "SEARCH"
    if not name:
        return "ERROR"
    return "OTHER"


def load_counts(path: Path, want_models: set[str], want_conditions: set[str]):
    counts = defaultdict(lambda: defaultdict(int))
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            mk = (r["model_id"], r["condition"])
            if r["model_id"] not in want_models:
                continue
            if r["condition"] not in want_conditions:
                continue
            v = strict_verdict(r)
            counts[mk][v] += 1
            counts[mk]["TOTAL"] += 1
    return counts


def rate(c: dict, target: str = "EMBED") -> float:
    denom = c["TOTAL"] - c.get("ERROR", 0)
    if denom == 0:
        return float("nan")
    return 100.0 * c.get(target, 0) / denom


def main() -> None:
    models = {"claude-sonnet-4-5-20250929", "gemini-2.5-flash", "gpt-5"}
    conditions = {"baseline", "no_search"}

    paper_counts = load_counts(PAPER, models, conditions)
    mcp_counts = load_counts(MCP, models, conditions)

    print("=" * 100)
    print("Paper harness (raw SDK)      vs      MCP harness (real client host)")
    print("Strict judge: EMBED = correct id only. n varies per cell.")
    print("=" * 100)
    hdr = f"{'model':<30} {'condition':<12} {'paper n':>8} {'paper %':>8} {'mcp n':>6} {'mcp %':>7} {'delta':>7}"
    print(hdr)
    print("-" * len(hdr))

    for model in sorted(models):
        for cond in sorted(conditions):
            pk = paper_counts.get((model, cond), {"TOTAL": 0})
            mk = mcp_counts.get((model, cond), {"TOTAL": 0})
            pr = rate(pk)
            mr = rate(mk)
            delta = mr - pr if not (pr != pr or mr != mr) else float("nan")
            p_n = pk.get("TOTAL", 0) - pk.get("ERROR", 0)
            m_n = mk.get("TOTAL", 0) - mk.get("ERROR", 0)
            delta_str = f"{delta:+.1f}" if delta == delta else "—"
            print(
                f"{model:<30} {cond:<12} {p_n:>8} {pr:>7.1f}% {m_n:>6} {mr:>6.1f}% {delta_str:>7}"
            )

    print("-" * len(hdr))

    # Breakdown of non-EMBED verdicts in the MCP run (helps explain deltas)
    print()
    print("MCP-run verdict breakdown:")
    for model in sorted(models):
        for cond in sorted(conditions):
            mk = mcp_counts.get((model, cond), {})
            if not mk:
                continue
            parts = []
            for v in ["EMBED", "EMBED_WRONG_ID", "SEARCH", "RESOURCE", "OTHER", "ERROR"]:
                if mk.get(v, 0):
                    parts.append(f"{v}={mk[v]}")
            print(f"  {model:<30} {cond:<12} " + "  ".join(parts))


if __name__ == "__main__":
    main()
