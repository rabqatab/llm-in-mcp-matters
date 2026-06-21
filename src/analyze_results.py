"""Analysis script for the full-scale MCP instruction bypass experiment.

Reads per-RQ JSONL trial files and produces:
  - RQ1: φ heatmap (server × model × condition), bypass gap table, stats
  - RQ2: Channel comparison (instructions vs resource)
  - RQ3: Token/latency cost analysis
  - RQ4: Host comparison (standard vs priority)
  - Paper-ready summary tables

Usage:
  uv run python -m src.analyze_results                # all analyses
  uv run python -m src.analyze_results --rq rq1       # single RQ
  uv run python -m src.analyze_results --rq rq1 --csv # export CSV
"""

import argparse
import json
import csv
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from math import sqrt

# Resolve results/ next to this script so analysis works from any CWD.
RESULTS_DIR = Path(__file__).resolve().parent / "results"

# ── Data loading ──────────────────────────────────────────────────

def load_trials(filename: str) -> list[dict]:
    path = RESULTS_DIR / filename
    if not path.exists():
        print(f"  [skip] {path} not found")
        return []
    trials = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                trials.append(json.loads(line))
    return trials


def short_model(model_id: str) -> str:
    """Shorten model ID for display."""
    replacements = [
        ("-20240307", ""), ("-20250514", ""), ("-20250805", ""),
        ("-20250929", ""), ("-20251001", ""), ("-20251101", ""),
        ("-preview", ""),
    ]
    s = model_id
    for old, new in replacements:
        s = s.replace(old, new)
    return s


def provider_of(model_id: str) -> str:
    if "claude" in model_id:
        return "anthropic"
    if "gemini" in model_id or "gem-" in model_id:
        return "gemini"
    return "openai"


# Models to exclude: deprecated, nonexistent, or >50% error rate
EXCLUDED_MODELS = {
    "claude-3-haiku-20240307",   # 404 — model deprecated by Anthropic
    "gpt-5-turbo",               # 404 — model does not exist
    "gemini-3.1-flash-lite",     # 404 — model not found
    "gemini-2.0-flash",          # 95% error rate — rate limit exhaustion
}


def filter_trials(trials: list[dict]) -> list[dict]:
    """Remove trials from excluded models."""
    before = len(trials)
    filtered = [t for t in trials if t.get("model_id") not in EXCLUDED_MODELS]
    removed = before - len(filtered)
    if removed > 0:
        print(f"  [filtered] {removed} trials from excluded models removed ({len(filtered)} remaining)")
    return filtered


# ── φ computation ─────────────────────────────────────────────────

def compute_phi(trials: list[dict], group_keys: list[str]) -> dict:
    """Group trials by group_keys, compute φ per group.
    Returns {group_tuple: {"embed": N, "total": N, "phi": float, "n": N}}
    """
    groups = defaultdict(lambda: {"embed": 0, "search": 0, "other": 0, "no_tool": 0, "error": 0, "total": 0})
    for t in trials:
        key = tuple(t.get(k, "") for k in group_keys)
        v = t.get("verdict", "OTHER")
        groups[key]["total"] += 1
        if v == "EMBED":
            groups[key]["embed"] += 1
        elif v == "SEARCH":
            groups[key]["search"] += 1
        elif v == "NO_TOOL":
            groups[key]["no_tool"] += 1
        elif v == "ERROR":
            groups[key]["error"] += 1
        else:
            groups[key]["other"] += 1

    result = {}
    for key, counts in groups.items():
        denom = counts["total"] - counts["error"]
        phi = (counts["embed"] / denom * 100) if denom > 0 else float("nan")
        result[key] = {**counts, "phi": phi, "n": denom}
    return result


# ── RQ1: Cross-MCP Generalizability ──────────────────────────────

def analyze_rq1(trials: list[dict], export_csv: bool = False) -> None:
    if not trials:
        return

    print("=" * 100)
    print("RQ1: Cross-MCP Generalizability")
    print(f"  Total trials: {len(trials):,}")
    print("=" * 100)

    # 1. φ per server × model (baseline only)
    baseline = [t for t in trials if t["condition"] == "baseline"]
    phi_base = compute_phi(baseline, ["server", "model_id"])

    servers = sorted(set(t["server"] for t in trials))
    models = sorted(set(t["model_id"] for t in trials))

    print("\n--- Baseline φ (%) per server × model ---")
    header = f"{'model':<28}" + "".join(f"{s:>14}" for s in servers)
    print(header)
    print("-" * len(header))
    for m in models:
        row = f"{short_model(m):<28}"
        for s in servers:
            key = (s, m)
            if key in phi_base:
                row += f"{phi_base[key]['phi']:>13.1f}%"
            else:
                row += f"{'—':>14}"
        print(row)

    # 2. Bypass gap (no_s - base) per server × model
    no_s = [t for t in trials if t["condition"] == "no_search"]
    phi_nos = compute_phi(no_s, ["server", "model_id"])

    print("\n--- Bypass Gap (no_s φ − base φ, in pp) ---")
    header = f"{'model':<28}" + "".join(f"{s:>14}" for s in servers) + f"{'avg':>10}"
    print(header)
    print("-" * len(header))
    for m in models:
        row = f"{short_model(m):<28}"
        gaps = []
        for s in servers:
            base_key = (s, m)
            nos_key = (s, m)
            if base_key in phi_base and nos_key in phi_nos:
                gap = phi_nos[nos_key]["phi"] - phi_base[base_key]["phi"]
                gaps.append(gap)
                row += f"{gap:>+13.1f}%"
            else:
                row += f"{'—':>14}"
        avg_gap = mean(gaps) if gaps else 0
        row += f"{avg_gap:>+9.1f}"
        print(row)

    # 3. BCD φ per server × model
    bcd = [t for t in trials if t["condition"] == "BCD"]
    phi_bcd = compute_phi(bcd, ["server", "model_id"])

    print("\n--- BCD φ (%) per server × model ---")
    header = f"{'model':<28}" + "".join(f"{s:>14}" for s in servers)
    print(header)
    print("-" * len(header))
    for m in models:
        row = f"{short_model(m):<28}"
        for s in servers:
            key = (s, m)
            if key in phi_bcd:
                row += f"{phi_bcd[key]['phi']:>13.1f}%"
            else:
                row += f"{'—':>14}"
        print(row)

    # 4. Per-server aggregate stats
    print("\n--- Per-Server Aggregate (baseline) ---")
    print(f"{'server':<14} {'mean φ':>10} {'min φ':>10} {'max φ':>10} {'models w/ φ<15%':>18}")
    print("-" * 66)
    for s in servers:
        phis = [phi_base[(s, m)]["phi"] for m in models if (s, m) in phi_base]
        if phis:
            below_15 = sum(1 for p in phis if p < 15)
            print(f"{s:<14} {mean(phis):>9.1f}% {min(phis):>9.1f}% {max(phis):>9.1f}% {below_15:>18}")

    # 5. Full condition matrix for lexlink (paper Table 1 equivalent)
    conditions = ["baseline", "B", "C", "D", "BC", "BD", "CD", "BCD", "no_search"]
    lexlink_trials = [t for t in trials if t["server"] == "lexlink"]
    phi_full = compute_phi(lexlink_trials, ["model_id", "condition"])

    print("\n--- LexLink Full Condition Matrix (φ %) ---")
    header = f"{'model':<28}" + "".join(f"{c:>9}" for c in conditions)
    print(header)
    print("-" * len(header))
    for m in models:
        row = f"{short_model(m):<28}"
        for c in conditions:
            key = (m, c)
            if key in phi_full:
                val = phi_full[key]["phi"]
                if val == 100.0:
                    row += f"{'**100**':>9}"
                else:
                    row += f"{val:>8.0f}%"
            else:
                row += f"{'—':>9}"
        print(row)

    if export_csv:
        _export_rq1_csv(trials, phi_base, phi_nos, phi_bcd, servers, models)


def _export_rq1_csv(trials, phi_base, phi_nos, phi_bcd, servers, models):
    path = RESULTS_DIR / "rq1_analysis.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "provider", "server", "baseline_phi", "no_s_phi", "bcd_phi", "gap_pp"])
        for m in models:
            for s in servers:
                base = phi_base.get((s, m), {}).get("phi", "")
                nos = phi_nos.get((s, m), {}).get("phi", "")
                bcd = phi_bcd.get((s, m), {}).get("phi", "")
                gap = (nos - base) if isinstance(nos, float) and isinstance(base, float) else ""
                w.writerow([short_model(m), provider_of(m), s, f"{base:.1f}" if base else "", f"{nos:.1f}" if nos else "", f"{bcd:.1f}" if bcd else "", f"{gap:.1f}" if gap else ""])
    print(f"\n  → Exported to {path}")


# ── RQ2: Channel Comparison ──────────────────────────────────────

def analyze_rq2(trials: list[dict], export_csv: bool = False) -> None:
    if not trials:
        return

    print("=" * 80)
    print("RQ2: Channel Comparison (Instructions vs Resource)")
    print(f"  Total trials: {len(trials):,}")
    print("=" * 80)

    phi = compute_phi(trials, ["channel", "model_id"])
    models = sorted(set(t["model_id"] for t in trials))

    print(f"\n{'model':<28} {'instr φ':>10} {'res φ':>10} {'Δ (pp)':>10}")
    print("-" * 62)
    for m in models:
        instr = phi.get(("instructions", m), {}).get("phi", float("nan"))
        res = phi.get(("resource", m), {}).get("phi", float("nan"))
        delta = res - instr if instr == instr and res == res else float("nan")
        print(f"{short_model(m):<28} {instr:>9.1f}% {res:>9.1f}% {delta:>+9.1f}")

    # Aggregate
    instr_phis = [phi[("instructions", m)]["phi"] for m in models if ("instructions", m) in phi]
    res_phis = [phi[("resource", m)]["phi"] for m in models if ("resource", m) in phi]
    if instr_phis and res_phis:
        print(f"\n  Mean: instructions={mean(instr_phis):.1f}%, resource={mean(res_phis):.1f}%, Δ={mean(res_phis)-mean(instr_phis):+.1f}pp")


# ── RQ3: Cost Analysis ──────────────────────────────────────────

def analyze_rq3(trials: list[dict], export_csv: bool = False) -> None:
    """Analyze token/latency costs. Works on both RQ3 sample and existing 72k data."""
    if not trials:
        # Try loading existing 72k data for reanalysis
        trials = load_trials("phase3_trials.jsonl")
        if not trials:
            return
        print("  [using 72k phase3_trials.jsonl for cost reanalysis]")

    print("=" * 90)
    print("RQ3: Token & Latency Cost Analysis")
    print(f"  Total trials: {len(trials):,}")
    print("=" * 90)

    # Group by model × condition
    groups = defaultdict(list)
    for t in trials:
        model = t.get("model_id", "")
        cond = t.get("condition", "")
        latency = t.get("latency_ms", 0)
        usage = t.get("usage", {})
        if latency > 0:
            groups[(model, cond)].append({
                "latency": latency,
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "verdict": t.get("verdict", ""),
            })

    models = sorted(set(k[0] for k in groups))
    conditions = sorted(set(k[1] for k in groups))

    # Cost per condition × model
    print(f"\n{'model':<28} {'condition':<12} {'n':>6} {'avg_lat':>10} {'avg_in':>10} {'avg_out':>10} {'embed%':>8}")
    print("-" * 90)
    for m in models:
        for c in conditions:
            data = groups.get((m, c), [])
            if not data:
                continue
            avg_lat = mean(d["latency"] for d in data)
            avg_in = mean(d["input_tokens"] for d in data) if data[0]["input_tokens"] else 0
            avg_out = mean(d["output_tokens"] for d in data) if data[0]["output_tokens"] else 0
            embed_pct = 100 * sum(1 for d in data if d["verdict"] == "EMBED") / len(data)
            print(f"{short_model(m):<28} {c:<12} {len(data):>6} {avg_lat:>9.0f}ms {avg_in:>9.0f} {avg_out:>9.0f} {embed_pct:>7.1f}%")

    # Cost savings summary: baseline vs no_search
    print("\n--- Cost Savings: baseline → no_search ---")
    print(f"{'model':<28} {'base lat':>10} {'no_s lat':>10} {'Δ lat':>10} {'base in':>10} {'no_s in':>10}")
    print("-" * 82)
    for m in models:
        base = groups.get((m, "baseline"), [])
        nos = groups.get((m, "no_search"), groups.get((m, "no_s"), []))
        if base and nos:
            bl = mean(d["latency"] for d in base)
            nl = mean(d["latency"] for d in nos)
            bi = mean(d["input_tokens"] for d in base) if base[0]["input_tokens"] else 0
            ni = mean(d["input_tokens"] for d in nos) if nos[0]["input_tokens"] else 0
            print(f"{short_model(m):<28} {bl:>9.0f}ms {nl:>9.0f}ms {nl-bl:>+9.0f}ms {bi:>9.0f} {ni:>9.0f}")


# ── RQ4: Host Comparison ─────────────────────────────────────────

def analyze_rq4(trials: list[dict], export_csv: bool = False) -> None:
    if not trials:
        return

    print("=" * 80)
    print("RQ4: Host Comparison (Standard vs Priority)")
    print(f"  Total trials: {len(trials):,}")
    print("=" * 80)

    # Per model × condition × host
    phi = compute_phi(trials, ["host_type", "model_id", "condition"])
    models = sorted(set(t["model_id"] for t in trials))
    conditions = sorted(set(t["condition"] for t in trials))

    # Baseline comparison
    print(f"\n--- Baseline: Standard vs Priority ---")
    print(f"{'model':<28} {'standard':>10} {'priority':>10} {'Δ (pp)':>10}")
    print("-" * 62)
    for m in models:
        std = phi.get(("standard", m, "baseline"), {}).get("phi", float("nan"))
        pri = phi.get(("priority", m, "baseline"), {}).get("phi", float("nan"))
        delta = pri - std if std == std and pri == pri else float("nan")
        marker = " ✅" if delta > 10 else ""
        print(f"{short_model(m):<28} {std:>9.1f}% {pri:>9.1f}% {delta:>+9.1f}{marker}")

    # Full condition comparison
    print(f"\n--- All Conditions: Priority φ − Standard φ (pp) ---")
    header = f"{'model':<28}" + "".join(f"{c:>9}" for c in conditions)
    print(header)
    print("-" * len(header))
    for m in models:
        row = f"{short_model(m):<28}"
        for c in conditions:
            std = phi.get(("standard", m, c), {}).get("phi", float("nan"))
            pri = phi.get(("priority", m, c), {}).get("phi", float("nan"))
            if std == std and pri == pri:
                delta = pri - std
                row += f"{delta:>+8.1f}%"
            else:
                row += f"{'—':>9}"
        print(row)

    # Aggregate stats
    improvements = []
    for m in models:
        std = phi.get(("standard", m, "baseline"), {}).get("phi", float("nan"))
        pri = phi.get(("priority", m, "baseline"), {}).get("phi", float("nan"))
        if std == std and pri == pri:
            improvements.append(pri - std)

    if improvements:
        positive = [i for i in improvements if i > 0]
        print(f"\n  Models improved by priority host: {len(positive)}/{len(improvements)}")
        if positive:
            print(f"  Mean improvement (among improved): {mean(positive):+.1f}pp")
        print(f"  Mean improvement (all models): {mean(improvements):+.1f}pp")


# ── Summary for paper ─────────────────────────────────────────────

def paper_summary(rq1_trials, rq2_trials, rq3_trials, rq4_trials) -> None:
    print("=" * 80)
    print("PAPER SUMMARY — Key Numbers")
    print("=" * 80)

    print(f"\n  Trial counts:")
    print(f"    RQ1: {len(rq1_trials):,}")
    print(f"    RQ2: {len(rq2_trials):,}")
    print(f"    RQ3: {len(rq3_trials):,} (+ 72k reanalysis)")
    print(f"    RQ4: {len(rq4_trials):,}")
    print(f"    Total new: {len(rq1_trials)+len(rq2_trials)+len(rq3_trials)+len(rq4_trials):,}")

    if rq1_trials:
        models = sorted(set(t["model_id"] for t in rq1_trials))
        servers = sorted(set(t["server"] for t in rq1_trials))
        conditions = sorted(set(t["condition"] for t in rq1_trials))
        print(f"\n  Experiment dimensions:")
        print(f"    Models: {len(models)}")
        print(f"    Servers: {len(servers)} ({', '.join(servers)})")
        print(f"    Conditions: {len(conditions)}")

        # Key claim: bypass is behavioral
        baseline = [t for t in rq1_trials if t["condition"] == "baseline"]
        no_s = [t for t in rq1_trials if t["condition"] == "no_search"]
        phi_base = compute_phi(baseline, ["model_id"])
        phi_nos = compute_phi(no_s, ["model_id"])

        below_15 = sum(1 for m in models if phi_base.get((m,), {}).get("phi", 100) < 15)
        above_99_nos = sum(1 for m in models if phi_nos.get((m,), {}).get("phi", 0) >= 99)

        print(f"\n  Key claim support:")
        print(f"    Models with baseline φ < 15%: {below_15}/{len(models)}")
        print(f"    Models with no_s φ ≥ 99%: {above_99_nos}/{len(models)}")

        # BCD
        bcd = [t for t in rq1_trials if t["condition"] == "BCD"]
        phi_bcd = compute_phi(bcd, ["model_id"])
        above_86_bcd = sum(1 for m in models if phi_bcd.get((m,), {}).get("phi", 0) >= 86)
        print(f"    Models with BCD φ ≥ 86%: {above_86_bcd}/{len(models)}")


# ── Main ─────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rq", choices=["rq1", "rq2", "rq3", "rq4", "summary", "all"], default="all")
    ap.add_argument("--csv", action="store_true", help="Export CSV files")
    args = ap.parse_args()

    rq1 = filter_trials(load_trials("rq1_trials.jsonl"))
    rq2 = filter_trials(load_trials("rq2_trials.jsonl"))
    rq3 = filter_trials(load_trials("rq3_trials.jsonl"))
    rq4 = filter_trials(load_trials("rq4_trials.jsonl"))

    if args.rq in ("rq1", "all"):
        analyze_rq1(rq1, args.csv)
    if args.rq in ("rq2", "all"):
        analyze_rq2(rq2, args.csv)
    if args.rq in ("rq3", "all"):
        analyze_rq3(rq3, args.csv)
    if args.rq in ("rq4", "all"):
        analyze_rq4(rq4, args.csv)
    if args.rq in ("summary", "all"):
        paper_summary(rq1, rq2, rq3, rq4)


if __name__ == "__main__":
    main()
