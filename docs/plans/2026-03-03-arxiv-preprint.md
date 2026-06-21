# arXiv Preprint Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Write a complete arXiv preprint (ACL 2023 LaTeX) reporting the LLM instruction adherence study (72,000 trials, 24 models, 12 conditions).

**Architecture:** Single `main.tex` with `\input{appendix}`. All tables inline in LaTeX. Figures as TikZ/pgfplots (no external image generation needed). References in `references.bib`.

**Tech Stack:** LaTeX, ACL 2023 style, pgfplots, booktabs, xcolor

**Data sources:**
- `docs/private/LLM_INSTRUCTIONS_TEST.md` — full study design and results
- `tests/results/phase3_matrix.csv` — EMBED rate matrix
- `tests/results/phase3_summary.json` — per-trial aggregated counts
- `tests/test_phase3.py` — exact instruction texts, tool schemas, query definitions

---

### Task 1: LaTeX Project Scaffold

**Files:**
- Create: `assets/paper/main.tex` (skeleton with all section headings)
- Create: `assets/paper/references.bib` (empty)
- Create: `assets/paper/appendix.tex` (skeleton)
- Download: `assets/paper/acl2023.sty` and `assets/paper/acl_natbib.bst`

**Step 1:** Download ACL 2023 style files from the official ACL repository.

**Step 2:** Create `main.tex` with:
- Document class, packages (booktabs, pgfplots, xcolor, CJKutf8, hyperref)
- `\title`, `\author` (placeholder), `\abstract` (placeholder)
- All 8 section headings as `\section{}` stubs
- `\input{appendix}` before `\bibliography`

**Step 3:** Create empty `references.bib` and `appendix.tex` stubs.

**Step 4:** Verify compilation: `cd assets/paper && pdflatex main.tex`

**Step 5:** Commit: `"chore: scaffold LaTeX project for arXiv preprint"`

---

### Task 2: Abstract + Introduction

**Files:**
- Modify: `assets/paper/main.tex` (abstract, section 1)

**Step 1:** Write the abstract (~200 words):
- Problem: MCP servers embed cached data in instructions, but LLMs often ignore it
- Method: 72,000 API calls, 24 models, 3 providers, 12 conditions, 5 queries
- Key findings: (1) verify-first bias, (2) generation≠adherence, (3) combined instructions fix it, (4) strong directives can backfire
- Contribution: first large-scale instruction adherence benchmark for tool-use

**Step 2:** Write Introduction (~1 page):
- Para 1: MCP enables LLM-to-API integration. Servers embed cached data to reduce latency. But do LLMs use it?
- Para 2: Three communication channels — resources, instructions, tool schemas. Not equally attended to.
- Para 3: Our study — LexLink Korean law server, 24 models, 72K trials. Preview surprising findings.
- Para 4: Contributions (numbered list, 4 items).

**Step 3:** Verify compilation.

**Step 4:** Commit: `"docs: write abstract and introduction"`

---

### Task 3: Background & Related Work

**Files:**
- Modify: `assets/paper/main.tex` (section 2)
- Modify: `assets/paper/references.bib` (add citations)

**Step 1:** Write Background section (~0.75 page), 3 subsections:

**2.1 Model Context Protocol:**
- What MCP is, client-server architecture
- Three data channels: resources, SERVER_INSTRUCTIONS, tool schemas
- Key distinction: resources are application-driven (host decides), instructions/tools are always injected

**2.2 Tool Use in LLMs:**
- Function calling / tool use across Anthropic, OpenAI, Google
- Tool selection as a decision problem
- Cite: Schick et al. (Toolformer), Qin et al. (ToolLLM), Patil et al. (Gorilla)

**2.3 Instruction Following:**
- System prompt adherence literature
- Instruction hierarchy (system > user)
- Cite: Zhou et al. (IFEval), Wallace et al. (instruction hierarchy)

**Step 2:** Add ~15 references to `references.bib`.

**Step 3:** Verify compilation.

**Step 4:** Commit: `"docs: write background and related work"`

---

### Task 4: Experimental Setup

**Files:**
- Modify: `assets/paper/main.tex` (section 3)

**Step 1:** Write section 3 (~1.5 pages), 5 subsections:

**3.1 LexLink: A Korean Legal Information Server**
- MCP server wrapping law.go.kr API
- 26 tools, 2 resources
- Key feature: embedded lookup table of 20 common law→ID mappings in SERVER_INSTRUCTIONS
- The table enables direct API calls without search

**3.2 Models** — Table 1 (24 models):
- 9 Anthropic (Claude 3 Haiku through Opus 4.6)
- 6 Google Gemini (2.0-flash through 3.1-pro)
- 9 OpenAI GPT (4o-mini through 5.2)

**3.3 Queries** — Table 2 (5 queries):
- Q1-Q5 with Korean text, English translation, expected ID, difficulty level
- Difficulty rationale (simple name → abbreviation matching)

**3.4 Experimental Conditions** — Table 3 (12 conditions):
- 8 instruction combinations (2³ factorial: B×C×D)
- 1 diagnostic (no_search)
- 3 resource-as-tool (R, R_no_embed, R_no_search)
- Describe each modification factor (B, C, D) with examples

**3.5 Evaluation**
- Classification of first tool call (EMBED/SEARCH/RESOURCE/OTHER/NO_TOOL/ERROR)
- EMBED rate as primary metric
- 50 rounds per cell, total 72,000 calls
- API configuration (SDKs, rate limiting, parallelism)

**Step 2:** Verify compilation.

**Step 3:** Commit: `"docs: write experimental setup"`

---

### Task 5: Results — Baseline + Factorial Analysis

**Files:**
- Modify: `assets/paper/main.tex` (sections 5.1, 5.2)

**Step 1:** Write section 5.1 Baseline Adherence (~0.75 page):
- Figure 2: Heatmap of 24×12 EMBED rate matrix (pgfplots or tabular with cell coloring)
- Tier classification table (ceiling/high/low/floor)
- Key observation: generation≠adherence (GPT-5 < GPT-4.1, Gemini 3 < 2.5-pro, Opus 4.6 < Sonnet 4)
- no_search diagnostic: 100% for 22/24 models → verify-first bias confirmed

**Step 2:** Write section 5.2 Factorial Analysis (~0.75 page):
- Main effects table: Effect B, C, D per model (from LLM_INSTRUCTIONS_TEST.md §9.3)
- Grand averages: B=+20%, C=+20%, D=+6.5%
- B and C equally powerful but different profiles
- B-paradox: gpt-5.2 drops from 5% to 0% with strong directive
- BCD combined: ≥86% for 22/24 models

**Step 3:** Verify compilation.

**Step 4:** Commit: `"docs: write baseline and factorial results"`

---

### Task 6: Results — Resource Channel + Per-Query

**Files:**
- Modify: `assets/paper/main.tex` (sections 5.3, 5.4)

**Step 1:** Write section 5.3 Resource Channel Experiments (~0.75 page):
- Table 5: Verdict distribution (E/S/R) for R, R_no_embed, R_no_search
- Hypothesis validation (R1-R4)
- Key finding: R_no_search → 20/24 models achieve 100% EMBED (prefer table over tool)
- R_no_embed: tool channel alone insufficient for some models (Gemini-3-pro, gpt-4.1-mini still search 100%)

**Step 2:** Write section 5.4 Per-Query Analysis (~0.5 page):
- Table 4: Baseline per-query breakdown
- Difficulty gradient: Q1 (simple) > Q2 > Q3 > Q4 (space) > Q5 (abbreviation)
- Only 4/24 models score >90% on Q5

**Step 3:** Verify compilation.

**Step 4:** Commit: `"docs: write resource and per-query results"`

---

### Task 7: Discussion + Limitations + Conclusion

**Files:**
- Modify: `assets/paper/main.tex` (sections 6, 7, 8)

**Step 1:** Write Discussion (~1 page):
- **Verify-first bias:** Models prefer tool verification over static data. This is rational but costly.
- **Strong directives backfire:** CRITICAL/MUST language → gpt-5.2 always searches. Possible RLHF overcorrection.
- **Generation ≠ adherence:** No monotonic improvement with newer models. Instruction following may trade off against other capabilities.
- **Practical recommendations:** (1) Use BCD combined, (2) If one modification, use C (never hurts), (3) Consider removing search for cached queries, (4) Test with floor-tier models.

**Step 2:** Write Limitations (~0.5 page):
- Single domain (Korean law), single language
- Single-turn only (no multi-turn correction)
- No analysis of reasoning traces (why models choose search)
- Snapshot: model behavior may change with updates
- Provider API differences (tool_choice semantics)

**Step 3:** Write Conclusion (~0.25 page):
- Summary of findings
- Implication: MCP server developers should not assume instruction adherence
- Call to action: test across model tiers, use combined modifications

**Step 4:** Verify compilation.

**Step 5:** Commit: `"docs: write discussion, limitations, conclusion"`

---

### Task 8: Appendix

**Files:**
- Modify: `assets/paper/appendix.tex`

**Step 1:** Write Appendix A — Full EMBED Rate Matrix:
- Complete 24×12 table with exact percentages (from phase3_matrix.csv)

**Step 2:** Write Appendix B — Instruction Texts:
- Baseline SERVER_INSTRUCTIONS (exact text from test_phase3.py)
- Strong directive text (B)
- Few-shot example text (C)
- Tool hint description (D)

**Step 3:** Write Appendix C — Tool Schemas:
- 4 base tools + lookup_law_id (JSON format)

**Step 4:** Write Appendix D — Per-Query Baseline:
- Full 24×5 table

**Step 5:** Verify compilation.

**Step 6:** Commit: `"docs: write appendix"`

---

### Task 9: References

**Files:**
- Modify: `assets/paper/references.bib`

**Step 1:** Complete bibliography (~25-30 entries):
- MCP specification (Anthropic, 2024)
- Tool-use papers (Toolformer, ToolLLM, Gorilla, API-Bank)
- Instruction following (IFEval, instruction hierarchy, AlpacaEval)
- Function calling documentation (Anthropic, OpenAI, Google)
- Korean NLP context if relevant

**Step 2:** Verify all citations resolve: `pdflatex && bibtex && pdflatex && pdflatex`

**Step 3:** Commit: `"docs: complete references"`

---

### Task 10: Final Polish + Compile

**Files:**
- Modify: `assets/paper/main.tex` (minor adjustments)

**Step 1:** Full compilation: `pdflatex → bibtex → pdflatex → pdflatex`

**Step 2:** Check page count (target: 8 + refs + appendix)

**Step 3:** Proofread: section flow, table/figure references, citation completeness

**Step 4:** Final commit: `"docs: complete arXiv preprint draft"`
