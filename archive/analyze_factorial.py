"""
Factorial analysis for extended abstract revision (B4).
Computes:
  1. Clopper-Pearson 95% CIs for key claims
  2. Main effects and interaction effects for B, C, D factors
  3. Per-model and aggregate statistics
"""

import json
import csv
import numpy as np
from scipy import stats
from itertools import product

# --- Load data ---

with open("results/phase3_summary.json") as f:
    summary = json.load(f)

with open("results/phase3_matrix.csv") as f:
    reader = csv.DictReader(f)
    matrix = list(reader)

# --- Helpers ---

def clopper_pearson(k, n, alpha=0.05):
    """Exact binomial CI."""
    if n == 0:
        return (0.0, 1.0)
    lo = stats.beta.ppf(alpha / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    return (lo, hi)

def get_embed_count(model, condition, query):
    """Get EMBED count and valid total for a model/condition/query."""
    key = f"{model}/{condition}/{query}"
    if key not in summary:
        return None, None
    entry = summary[key]
    embed = entry["counts"].get("EMBED", 0)
    valid = entry["valid"]
    return embed, valid

def get_cell(model, condition):
    """Aggregate across queries for a model/condition cell."""
    queries = ["Q1", "Q2", "Q3", "Q4", "Q5"]
    total_embed = 0
    total_valid = 0
    for q in queries:
        e, v = get_embed_count(model, condition, q)
        if e is None:
            continue
        total_embed += e
        total_valid += v
    return total_embed, total_valid

# --- Model list ---
models = [row["model"] for row in matrix]

# --- Condition mapping for factorial ---
factorial_conditions = {
    "baseline": (0, 0, 0),  # no B, no C, no D
    "B":        (1, 0, 0),
    "C":        (0, 1, 0),
    "D":        (0, 0, 1),
    "BC":       (1, 1, 0),
    "BD":       (1, 0, 1),
    "CD":       (0, 1, 1),
    "BCD":      (1, 1, 1),
}

print("=" * 80)
print("PART 1: Clopper-Pearson 95% CIs for key claims")
print("=" * 80)

# Key claims to verify:
# 1. GPT-5.2 baseline: 5% (n=250) -- is drop to 0% under B significant?
# 2. GPT-5.2 under B: 0% (n=250)
# 3. Main effects: +19.9 pp for B, +19.8 pp for C
# 4. GPT-5-mini under C: 0% (claimed "no effect")

key_cells = [
    ("gpt-5.2", "baseline", "GPT-5.2 baseline"),
    ("gpt-5.2", "B", "GPT-5.2 under B (claimed drop to 0%)"),
    ("gpt-5.2", "C", "GPT-5.2 under C (claimed 100%)"),
    ("gpt-5.2", "BC", "GPT-5.2 under BC (claimed 100%)"),
    ("gpt-5-mini", "baseline", "GPT-5-mini baseline"),
    ("gpt-5-mini", "C", "GPT-5-mini under C (claimed no effect)"),
    ("gpt-5-nano", "baseline", "GPT-5-nano baseline"),
    ("gpt-5-nano", "B", "GPT-5-nano under B (claimed +80.9pp)"),
    ("gemini-3-flash-preview", "baseline", "Gemini-3-flash baseline"),
    ("gemini-3-flash-preview", "BCD", "Gemini-3-flash under BCD"),
    ("claude-opus-4-6", "baseline", "Claude Opus 4.6 baseline"),
    ("claude-opus-4-6", "no_search", "Claude Opus 4.6 no_search"),
]

print(f"\n{'Description':<45} {'k':>5} {'n':>5} {'rate':>7} {'95% CI':>18}")
print("-" * 85)
for model_key, cond, desc in key_cells:
    # Find model in summary
    model = None
    for m in models:
        if model_key in m.lower().replace("-", "-"):
            model = m
            break
    if model is None:
        # Try substring match
        for m in models:
            if model_key.replace("-", "") in m.replace("-", ""):
                model = m
                break
    if model is None:
        print(f"{desc:<45} MODEL NOT FOUND: {model_key}")
        continue

    k, n = get_cell(model, cond)
    if n == 0:
        print(f"{desc:<45} NO DATA")
        continue
    rate = k / n
    lo, hi = clopper_pearson(k, n)
    print(f"{desc:<45} {k:>5} {n:>5} {rate:>6.1%} [{lo:>6.1%}, {hi:>6.1%}]")


print("\n")
print("=" * 80)
print("PART 2: Factorial main effects and interactions (averaged across all 24 models)")
print("=" * 80)

# For each model, compute EMBED rate per factorial condition
# Then compute main effects as marginal means

all_effects = {m: {} for m in models}
for model in models:
    for cond, (b, c, d) in factorial_conditions.items():
        k, n = get_cell(model, cond)
        if n > 0:
            all_effects[model][cond] = k / n
        else:
            all_effects[model][cond] = None

# Compute main effects per model
def main_effect(model_data, factor_idx):
    """Main effect = mean(factor=1) - mean(factor=0)."""
    high = []
    low = []
    for cond, (b, c, d) in factorial_conditions.items():
        factors = (b, c, d)
        val = model_data.get(cond)
        if val is None:
            continue
        if factors[factor_idx] == 1:
            high.append(val)
        else:
            low.append(val)
    if not high or not low:
        return None
    return np.mean(high) - np.mean(low)

def interaction_bc(model_data):
    """B×C interaction = 0.5*[(BC - B) - (C - base) + (BCD - BD) - (CD - D)]."""
    vals = model_data
    if any(vals.get(c) is None for c in factorial_conditions):
        return None
    # Standard 2^3 interaction formula for B×C
    bc_effect = 0.25 * (
        (vals["BCD"] - vals["CD"]) - (vals["BD"] - vals["D"])
        + (vals["BC"] - vals["C"]) - (vals["B"] - vals["baseline"])
    )
    return bc_effect

print(f"\n{'Model':<35} {'ME(B)':>8} {'ME(C)':>8} {'ME(D)':>8} {'B×C':>8}")
print("-" * 75)

me_b_all, me_c_all, me_d_all = [], [], []
for model in models:
    me_b = main_effect(all_effects[model], 0)
    me_c = main_effect(all_effects[model], 1)
    me_d = main_effect(all_effects[model], 2)
    bc_int = interaction_bc(all_effects[model])

    if me_b is not None:
        me_b_all.append(me_b)
        me_c_all.append(me_c)
        me_d_all.append(me_d)

    short = model[:33]
    print(f"{short:<35} {me_b*100 if me_b else 0:>+7.1f} {me_c*100 if me_c else 0:>+7.1f} {me_d*100 if me_d else 0:>+7.1f} {bc_int*100 if bc_int else 0:>+7.1f}")

print("-" * 75)
print(f"{'MEAN (all 24 models)':<35} {np.mean(me_b_all)*100:>+7.1f} {np.mean(me_c_all)*100:>+7.1f} {np.mean(me_d_all)*100:>+7.1f}")
print(f"{'SD':<35} {np.std(me_b_all, ddof=1)*100:>7.1f} {np.std(me_c_all, ddof=1)*100:>7.1f} {np.std(me_d_all, ddof=1)*100:>7.1f}")

# One-sample t-test: is each main effect significantly different from 0?
print("\n--- One-sample t-tests (H0: main effect = 0) ---")
for name, vals in [("B", me_b_all), ("C", me_c_all), ("D", me_d_all)]:
    t_stat, p_val = stats.ttest_1samp(vals, 0)
    print(f"  ME({name}): mean={np.mean(vals)*100:+.1f}pp, t({len(vals)-1})={t_stat:.2f}, p={p_val:.4f}")


print("\n")
print("=" * 80)
print("PART 3: BCD coverage — models achieving phi >= 86%")
print("=" * 80)

bcd_rates = []
for model in models:
    k, n = get_cell(model, "BCD")
    if n > 0:
        rate = k / n
        lo, hi = clopper_pearson(k, n)
        above = "YES" if rate >= 0.86 else "NO"
        bcd_rates.append((model, rate, lo, hi, above))

print(f"\n{'Model':<35} {'rate':>7} {'95% CI':>18} {'>=86%':>6}")
print("-" * 70)
for model, rate, lo, hi, above in bcd_rates:
    short = model[:33]
    print(f"{short:<35} {rate:>6.1%} [{lo:>6.1%}, {hi:>6.1%}] {above:>6}")

count_above = sum(1 for _, r, _, _, _ in bcd_rates if r >= 0.86)
print(f"\nModels with BCD >= 86%: {count_above}/24")


print("\n")
print("=" * 80)
print("PART 4: no_search diagnostic — models achieving phi >= 99%")
print("=" * 80)

print(f"\n{'Model':<35} {'k':>5} {'n':>5} {'rate':>7} {'95% CI':>18}")
print("-" * 75)
for model in models:
    k, n = get_cell(model, "no_search")
    if n > 0:
        rate = k / n
        lo, hi = clopper_pearson(k, n)
        print(f"{model[:33]:<35} {k:>5} {n:>5} {rate:>6.1%} [{lo:>6.1%}, {hi:>6.1%}]")


print("\n")
print("=" * 80)
print("PART 5: Key pairwise comparisons (Fisher exact / proportion z-test)")
print("=" * 80)

def proportion_ztest(k1, n1, k2, n2):
    """Two-proportion z-test."""
    p1, p2 = k1/n1, k2/n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
    if se == 0:
        return 0, 1.0
    z = (p1 - p2) / se
    p_val = 2 * stats.norm.sf(abs(z))
    return z, p_val

comparisons = [
    ("gpt-5.2", "baseline", "B", "GPT-5.2: baseline vs B (5%->0%)"),
    ("gpt-5.2", "baseline", "BC", "GPT-5.2: baseline vs BC (5%->100%)"),
    ("gpt-5-nano", "baseline", "B", "GPT-5-nano: baseline vs B (1%->98%)"),
    ("gpt-5-mini", "baseline", "C", "GPT-5-mini: baseline vs C (0%->0%)"),
    ("claude-opus-4-6", "baseline", "B", "Claude Opus 4.6: baseline vs B (63%->100%)"),
]

print(f"\n{'Comparison':<50} {'z':>7} {'p':>10}")
print("-" * 70)
for model_key, cond1, cond2, desc in comparisons:
    model = None
    for m in models:
        if model_key.replace("-", "") in m.replace("-", ""):
            model = m
            break
    if model is None:
        print(f"{desc:<50} MODEL NOT FOUND")
        continue
    k1, n1 = get_cell(model, cond1)
    k2, n2 = get_cell(model, cond2)
    z, p = proportion_ztest(k1, n1, k2, n2)
    sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
    print(f"{desc:<50} {z:>+7.2f} {p:>9.2e} {sig}")
