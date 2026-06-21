"""Per-cell comparison of F2/F3 validation trials against paper numbers.

Prints:
  - For Phase A (R_no_embed): E/S/R verdict shares vs paper Table 1(b)
  - For Phase B (gpt-5.2 factorial): EMBED rate per condition vs paper Table 1(a)
  - For Phase C (BCD recipe): EMBED rate vs paper Table 1(a)
  - A flat per-cell pass/noisy table at the end
"""

import json
from collections import defaultdict
from pathlib import Path

TRIALS = Path("tests/results/phase3_mcp_trials.jsonl")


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


def load_f2f3() -> dict:
    counts = defaultdict(lambda: defaultdict(int))
    with open(TRIALS) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("phase") != "f2_f3":
                continue
            v = strict_verdict(r)
            key = (r["model_id"], r["condition"])
            counts[key][v] += 1
            counts[key]["TOTAL"] += 1
    return counts


# Paper Table 1(b) verdict-share rows for the cells we reproduced
PAPER_T1B = {
    # (model, condition): (E, S, R)
    ("claude-sonnet-4-5-20250929", "R_no_embed"): (0, 0, 100),
    ("gemini-2.5-flash", "R_no_embed"): (0, 71, 27),
    ("gpt-5", "R_no_embed"): (0, 86, 14),
}

# Paper Table 1(a) EMBED rates for the cells we reproduced
PAPER_T1A = {
    ("gpt-5.2", "baseline"): 5,
    ("gpt-5.2", "B"): 0,
    ("gpt-5.2", "BC"): 100,
    ("gpt-5.2", "BCD"): 77,
    ("gemini-2.5-flash", "BCD"): 57,
    ("gpt-5", "BCD"): 100,
}


def share(count: dict, verdict: str) -> float:
    """Share of non-error non-no_tool trials."""
    denom = (
        count["TOTAL"]
        - count.get("ERROR", 0)
        - count.get("NO_TOOL", 0)
        - count.get("OTHER", 0)
    )
    if denom == 0:
        return float("nan")
    return 100.0 * count.get(verdict, 0) / denom


def main() -> None:
    counts = load_f2f3()

    print("=" * 92)
    print("F2 validation — R_no_embed verdict shares (Table 1(b) reproduction)")
    print("=" * 92)
    hdr = f"{'model':<32} {'n':>4}  {'E paper':>8} {'E mcp':>7}  {'S paper':>8} {'S mcp':>7}  {'R paper':>8} {'R mcp':>7}"
    print(hdr)
    print("-" * len(hdr))
    for (model, cond), (pe, ps, pr) in PAPER_T1B.items():
        c = counts.get((model, cond), {})
        n = c.get("TOTAL", 0)
        n_valid = n - c.get("ERROR", 0) - c.get("NO_TOOL", 0) - c.get("OTHER", 0)
        me = share(c, "EMBED")
        ms = share(c, "SEARCH")
        mr = share(c, "RESOURCE")
        print(
            f"{model:<32} {n_valid:>4}  {pe:>7.0f}% {me:>6.1f}%  {ps:>7.0f}% {ms:>6.1f}%  {pr:>7.0f}% {mr:>6.1f}%"
        )

    print()
    print("=" * 92)
    print("F3 backfire arc — gpt-5.2 factorial EMBED rates (Table 1(a) reproduction)")
    print("=" * 92)
    hdr = f"{'model':<20} {'cond':<10} {'n':>4}  {'paper %':>8} {'mcp %':>7} {'delta':>7}  {'verdict breakdown':<30}"
    print(hdr)
    print("-" * len(hdr))
    f3_cells = [
        ("gpt-5.2", "baseline"),
        ("gpt-5.2", "B"),
        ("gpt-5.2", "BC"),
        ("gpt-5.2", "BCD"),
        ("gemini-2.5-flash", "BCD"),
        ("gpt-5", "BCD"),
    ]
    for model, cond in f3_cells:
        c = counts.get((model, cond), {})
        n = c.get("TOTAL", 0)
        n_valid = n - c.get("ERROR", 0) - c.get("NO_TOOL", 0) - c.get("OTHER", 0)
        me = share(c, "EMBED")
        paper = PAPER_T1A.get((model, cond), float("nan"))
        delta = me - paper if me == me and paper == paper else float("nan")
        delta_s = f"{delta:+.1f}" if delta == delta else "—"
        parts = []
        for v in ["EMBED", "SEARCH", "RESOURCE", "EMBED_WRONG_ID"]:
            if c.get(v, 0):
                parts.append(f"{v[:7]}={c[v]}")
        breakdown = " ".join(parts)
        print(
            f"{model:<20} {cond:<10} {n_valid:>4}  {paper:>7.0f}% {me:>6.1f}% {delta_s:>7}  {breakdown:<30}"
        )


if __name__ == "__main__":
    main()
