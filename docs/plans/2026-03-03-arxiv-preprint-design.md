# Design: arXiv Preprint — LLM Instruction Adherence in Tool-Use Systems

**Date:** 2026-03-03
**Output:** `assets/paper/` (LaTeX, ACL 2023 style)

---

## Framing

**Central question:** Which communication channels do LLMs actually attend to in tool-use systems?

MCP defines 3 channels (resources, system instructions, tool schemas). We measure whether 24 LLMs use cached data embedded in system instructions vs. calling a search tool, across 12 experimental conditions. 72,000 API calls total.

**Key contributions:**
1. First large-scale benchmark of instruction adherence in tool-use contexts
2. Factorial analysis of 3 instruction modifications (strong directive, few-shot, tool hint)
3. Evidence that the "resource-as-tool" pattern is less effective than instruction modifications
4. Discovery that model generation does not predict adherence

## Target

- **Venue:** NLP/AI (ACL/EMNLP style, arXiv cs.CL)
- **Format:** LaTeX, ACL 2023 style (`acl2023.sty`)
- **Language:** English, Korean examples preserved with translations
- **Author:** Single author, placeholder for name/affiliation
- **Length:** ~8 pages + references + appendix

## Structure (Approach B: unified results)

| # | Section | ~Pages | Content |
|---|---------|--------|---------|
| 1 | Abstract | 0.25 | 200 words. Problem, method, key findings. |
| 2 | Introduction | 1.0 | MCP channels problem. Preview: verify-first bias, generation≠adherence, BCD fix. |
| 3 | Background | 0.75 | MCP protocol overview. Tool-use in LLMs. Instruction following literature. |
| 4 | Experimental Setup | 1.5 | LexLink system. 24 models (Table 1). 5 queries (Table 2). 12 conditions (Table 3). Evaluation metric. Pilot studies (Phases 1-2) mentioned. |
| 5 | Results | 3.0 | 5.1 Baseline adherence (heatmap figure + tier classification). 5.2 Factorial analysis (main effects table, B-paradox). 5.3 Resource channel (verdict distribution, hypothesis validation). 5.4 Per-query breakdown (difficulty gradient). |
| 6 | Discussion | 1.0 | Verify-first bias. Strong directives backfire. Generation≠adherence. Practical recommendations. |
| 7 | Limitations | 0.5 | Single domain (Korean law). Single-turn only. No reasoning-trace analysis. |
| 8 | Conclusion | 0.25 | Summary + call to action for MCP developers. |
| — | References | 1.0 | ~25-30 citations. |
| A | Appendix | 2-3 | Full data tables. Exact instruction texts. Tool schemas. |

## Key Figures & Tables

| ID | Type | Content |
|----|------|---------|
| Table 1 | Table | 24 models with provider, tier, release date |
| Table 2 | Table | 5 queries with expected IDs and difficulty |
| Table 3 | Table | 12 experimental conditions |
| Figure 1 | Diagram | MCP architecture: 3 channels from server to LLM |
| Figure 2 | Heatmap | 24×12 EMBED rate matrix (main result) |
| Figure 3 | Bar chart | Factorial main effects (B, C, D) per model |
| Table 4 | Table | Baseline per-query breakdown |
| Table 5 | Table | Resource condition verdict distribution |
| Table 6 | Table | Tier classification |

## File Layout

```
assets/paper/
├── main.tex          # Main paper
├── acl2023.sty       # ACL style file
├── acl_natbib.bst    # Bibliography style
├── references.bib    # Bibliography
├── figures/          # Generated figures
│   └── (placeholder for figures)
└── appendix.tex      # Appendix (included from main)
```

## Decisions

- Phases 1 & 2 are described as "pilot studies" in Section 4, not given their own results sections
- The 72,000-call Phase 3 dataset is the primary evidence throughout
- Korean terms (법령ID, 조항호목) kept as-is with first-use English gloss
- Model names shortened in tables (e.g., "claude-s4" for claude-sonnet-4)
