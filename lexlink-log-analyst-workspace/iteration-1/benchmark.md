# Benchmark: lexlink-log-analyst — Iteration 1

## Summary

| Metric | With Skill | Without Skill | Delta |
|--------|-----------|--------------|-------|
| **Pass Rate** | **100%** (18/18) | 66.7% (12/18) | **+33.3pp** |
| **Avg Tokens** | **57,875** | 77,685 | **-25.5%** |
| **Avg Duration** | **246s** | 412s | **-40.1%** |

The skill improves pass rate by 33 percentage points while using 25% fewer tokens and running 40% faster.

## Per-Eval Breakdown

### Eval 1: Monthly Report (March)

| Assertion | With Skill | Without Skill |
|-----------|-----------|--------------|
| Report file exists | PASS | PASS |
| Daily traffic table | PASS | PASS |
| Tool usage with categories | PASS | PASS |
| Semantic topic clustering | PASS | PASS |
| Narrative session descriptions | PASS | PASS |
| **Tool chain analysis** | PASS | **FAIL** |
| **Domain co-occurrence** | PASS | **FAIL** |
| **Regulatory weather report** | PASS | **FAIL** |
| **User personas** | PASS | **FAIL** |
| **Story of the month** | PASS | **FAIL** |
| Accurate metrics | PASS | PASS |
| **Used extract_data.py** | PASS | **FAIL** |

**With skill:** 12/12 (100%) — 326s, 59K tokens
**Without skill:** 6/12 (50%) — 447s, 68K tokens

### Eval 3: Ad-hoc Trend Query

| Assertion | With Skill | Without Skill |
|-----------|-----------|--------------|
| Conversational response | PASS | PASS |
| 3+ trending domains | PASS | PASS |
| Korean query strings | PASS | PASS |
| Session descriptions | PASS | PASS |
| Client/user patterns | PASS | PASS |
| No report file created | PASS | PASS |

**With skill:** 6/6 (100%) — 167s, 57K tokens
**Without skill:** 6/6 (100%) — 377s, 88K tokens

## Qualitative Analysis

### What the skill adds (monthly report)

The 6 assertions that failed without the skill represent the **semantic depth layers** — the sections that require specific analytical frameworks:

1. **Tool chain analysis** — Markov transitions between tools; the skill's extract_data.py computes these automatically
2. **Domain co-occurrence** — Which legal domains get researched together; requires session-level grouping
3. **Regulatory weather report** — Hot/Rising/Cooling/New categorization; requires temporal comparison framework
4. **User personas** — Archetype inference from behavior; requires the semantic analysis guide
5. **Story of the month** — Narrative reconstruction; requires explicit instruction to pick and tell the most interesting story
6. **Extract script usage** — Efficient parsing via script vs manual log reading; saves time and tokens

### Accuracy note

The without-skill ad-hoc response had a **topic ranking accuracy issue**: it claimed "부동산/건축" (real estate/construction) was the #1 topic, likely from keyword overcounting across all log entry types (not just queries). The with-skill response correctly identified PIPA as #1 by using the extraction script which isolates `tools/call` queries only.

### Efficiency

The skill makes agents significantly faster and cheaper:
- Monthly report: **37% faster** (326s vs 447s), **13% fewer tokens** (59K vs 68K)
- Ad-hoc query: **56% faster** (167s vs 377s), **35% fewer tokens** (57K vs 88K)

The extraction script is the key driver — it pre-computes structured data so the agent spends time on interpretation rather than parsing.
