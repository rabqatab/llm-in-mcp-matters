"""Quick pass over phase3_trials.jsonl to quantify the impact of the strict judge.

Shows, per model, how many existing EMBED verdicts used a WRONG id
(which the old permissive judge counted as success but the strict judge does not).
"""

import json
from collections import defaultdict
from pathlib import Path

TRIALS = Path("tests/results/phase3_trials.jsonl")


def main() -> None:
    counts = defaultdict(lambda: {"correct": 0, "wrong_id": 0})
    per_model_condition = defaultdict(lambda: {"correct": 0, "wrong_id": 0, "total_non_err": 0})

    with open(TRIALS) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            fc = r.get("first_tool_call", {}) or {}
            name = fc.get("name", "")
            args = fc.get("arguments", {}) or {}
            exp = r.get("expected_id")
            mk = (r["provider"], r["model_id"])
            mck = (r["model_id"], r["condition"])

            if r.get("verdict") != "EMBED":
                if name:
                    per_model_condition[mck]["total_non_err"] += 1
                continue

            per_model_condition[mck]["total_non_err"] += 1
            if name in ("eflaw_service", "eflaw_josub") and args.get("id") == exp:
                counts[mk]["correct"] += 1
                per_model_condition[mck]["correct"] += 1
            elif name in ("eflaw_service", "eflaw_josub") and "id" in args:
                counts[mk]["wrong_id"] += 1
                per_model_condition[mck]["wrong_id"] += 1

    header = f"{'provider':<10} {'model':<32} {'correct':>10} {'wrong_id':>10} {'% wrong':>10}"
    print(header)
    print("-" * len(header))
    total_correct = 0
    total_wrong = 0
    for (prov, mid), c in sorted(counts.items()):
        total_embed = c["correct"] + c["wrong_id"]
        pct = (100 * c["wrong_id"] / total_embed) if total_embed else 0
        total_correct += c["correct"]
        total_wrong += c["wrong_id"]
        print(f"{prov:<10} {mid:<32} {c['correct']:>10} {c['wrong_id']:>10} {pct:>9.1f}%")

    grand_total = total_correct + total_wrong
    grand_pct = (100 * total_wrong / grand_total) if grand_total else 0
    print("-" * len(header))
    print(f"{'TOTAL':<10} {'':<32} {total_correct:>10} {total_wrong:>10} {grand_pct:>9.1f}%")

    # Which cells would most change under strict scoring?
    print()
    print("Cells most affected by strict scoring (top 10 by wrong_id count):")
    worst = sorted(per_model_condition.items(), key=lambda kv: kv[1]["wrong_id"], reverse=True)[:10]
    for (mid, cond), d in worst:
        if d["wrong_id"] == 0:
            continue
        old_rate = 100 * (d["correct"] + d["wrong_id"]) / d["total_non_err"] if d["total_non_err"] else 0
        new_rate = 100 * d["correct"] / d["total_non_err"] if d["total_non_err"] else 0
        print(
            f"  {mid:<30} {cond:<12} wrong_id={d['wrong_id']:>3} "
            f"old={old_rate:>5.1f}% → strict={new_rate:>5.1f}% (Δ={old_rate - new_rate:+5.1f})"
        )


if __name__ == "__main__":
    main()
