# Paper Outline: LLM for MCP Matters

**Target**: 6–8 pages + references, ACM sigconf, XeLaTeX
**Total word budget**: ~4,500 words (body) + tables/figures

---

## §1 Introduction (~600 words, ~1 page)

**Opening hook**: MCP has become the de facto standard for connecting LLMs to external tools. But do LLMs actually USE the capabilities MCP servers expose?

**Problem statement**: MCP servers expose data through three channels — Resources, server instructions, and tool schemas — but their delivery path to the LLM differs. Server instructions embed static data (lookup tables) in the system prompt, which the LLM may ignore in favor of calling a search tool, even when the data makes search redundant.

**Scale of the problem**: We demonstrate this with a 72,000-trial study on LexLink (Korean legal server) and extend to 5 servers, 23 LLMs, ~90,000 new trials.

**Contributions** (numbered list):
1. Behavioral diagnostic proving instruction bypass is a preference, not a limitation (no_s)
2. Cross-MCP generalizability across 5 domains — bypass on all, Claude also bypasses on ContactBook
3. Channel comparison: Resources vs Instructions
4. Host-level mitigation: structured-constraint priority host (+35pp for Gemini)
5. Factorial interaction analysis (2³ B/C/D) showing backfire risks

**Organization**: Brief roadmap of remaining sections.

---

## §2 Background & Related Work (~600 words, ~1 page)

### 2.1 MCP Architecture (~150 words)
- Host application (Claude Desktop, Cursor) contains LLM + MCP Client library
- MCP Server exposes: (i) Resources (URI-based data, host-fetched), (ii) Server instructions (system prompt text), (iii) Tool schemas (function-calling API)
- The spec says instruction handling is "implementation-defined" — host decides how/whether to inject

### 2.2 MCP Benchmarks (~150 words)
- MCPGauge (proactivity/compliance/effectiveness/overhead) — closest work, but no diagnostic, no channel comparison, no host intervention
- MCP-Bench (28 servers, task completion) — different metric
- MCPAgentBench (20k+ tools, distractors) — scale, not instruction compliance
- ETOM (5-level orchestration) — complementary focus

### 2.3 Instruction Following & Tool Selection (~200 words)
- Instruction Hierarchy (Wallace 2024) — theory of privileged instructions
- Control Illusion (Geng 2026, AAAI) — hierarchies fail in practice
- ManyIH (2026) — 12-tier conflicts, frontier models ~40%
- Instruction Gap (2025) — enterprise instruction compliance gaps
- Tool Preferences (Faghih 2025, EMNLP) — unreliable tool selection
- BiasBusters (2025) — mitigation of tool bias

### 2.4 Our Positioning (~100 words)
Four gaps filled: (1) no_s diagnostic isolates trigger, (2) channel comparison, (3) cross-MCP generalizability, (4) host-level intervention built and measured.

---

## §3 Research Questions (~300 words, ~0.5 page)

RQ1: Does instruction bypass generalize across diverse MCP servers?
RQ2: Does the delivery channel (instructions vs Resources) affect consumption?
RQ3: What is the token/latency cost of bypass?
RQ4: Can a host-level mechanism improve adherence without prompt engineering?

Each with 1-sentence hypothesis.

---

## §4 Study Design (~900 words, ~1.5 pages)

### 4.1 MCP Server Testbed (~250 words)
- Table: 5 servers (LexLink, GeoLookup, PaperSearch, DBQuery, ContactBook)
- Common structure: embedded table + service tool (1-step) + search tool (2-step)
- Design principles: indirect queries, attractive search tool, formal table
- All servers expose same data via Resources primitive (for RQ2)

### 4.2 Client LLMs (~100 words)
- 23 valid models (8 Claude, 5 Gemini, 10 GPT) after excluding 4 (deprecated/unavailable/rate-limited)
- Multiple generations per provider
- Default params: single-turn, temperature 1.0, max_tokens 512

### 4.3 Experimental Conditions (~250 words)
**Factorial (9)**: base, B (directive), C (few-shot), D (tool hint), BC, BD, CD, BCD, no_s (search removed)
- B and C modify instructions text; D modifies tool description
- no_s removes search tool entirely (diagnostic)

**Channel (2)**: instructions vs Resources (same data, different MCP channel)

**Host (2)**: standard vs structured-constraint priority host

### 4.4 Evaluation Metrics (~100 words)
- φ (hit ratio): fraction using embedded data directly
- Token counts: input + output per trial
- Latency: first-turn response time
- Cost: tokens × provider pricing

### 4.5 Priority Host Design (~200 words)
- Standard: inject instructions as system prompt
- Priority: parse instructions → extract table → JSON constraint block → prepend
- Implementation: ~200 lines Python, no server-side changes needed

---

## §5 Results (~1200 words, ~2 pages)

### 5.1 RQ1: Cross-MCP Generalizability (~400 words)
**Table 1**: Baseline φ heatmap (5 servers × 23 models) — main result table
**Table 2**: Bypass gap (no_s − base) summary per server

Key findings:
- Bypass observed on all 5 servers
- Magnitude varies: LexLink strongest, PaperSearch weakest
- Claude bypasses on ContactBook (base=80%) — first evidence of Claude non-compliance
- Mean bypass gap: Gemini +50pp, GPT +48pp across servers

**Figure 1**: Bar chart — mean bypass gap per server × provider family

### 5.2 RQ2: Channel Comparison (~200 words)
**Table 3**: Instructions φ vs Resources φ per model

Key findings:
- Resources channel improves Gemini (+15pp)
- No effect for Claude (ceiling) or GPT-5 (floor)
- Channel effect is model-dependent

### 5.3 RQ3: Cost Analysis (~200 words)
**Table 4**: Token/latency cost per condition (base vs no_s vs BCD)

Key findings:
- Bypass costs X extra tokens and Y ms per query
- Reasoning models: 10-20s additional latency from unnecessary search round-trip
- Dollar cost: $Z per 1M queries saved by instruction compliance

### 5.4 RQ4: Host-Level Mitigation (~400 words)
**Table 5**: Standard vs priority host φ per model (baseline)

Key findings:
- Priority host improves Gemini baseline by +35pp
- Effective for mid-range models (partial instruction sensitivity)
- Ineffective for GPT-5 (search bias too strong)
- Combined priority + BCD: potential for wider coverage

**Figure 2**: Paired bar chart — standard vs priority per model

---

## §6 Discussion (~300 words, ~0.5 page)

### Implications for MCP protocol design
- Server instructions should not be optional — host implementations must guarantee injection
- Protocol-level mechanism: consult-instructions-first callback

### Implications for LLM training
- Claude's high compliance suggests Anthropic-specific training on MCP-formatted content
- Cross-provider divergence cannot be fixed by server design alone

### Implications for server developers
- Always include few-shot examples (only factor that never decreases φ)
- Combine B+C+D for broadest coverage
- Validate with floor-tier models

### Limitations
- Stub servers (not production APIs) for 4 of 5 domains
- Single-turn only (multi-turn may differ)
- 23 models from 3 providers (no open-source)
- Priority host tested on one implementation variant

---

## §7 Conclusion (~300 words, ~0.5 page)

- Restate core finding: LLMs systematically bypass MCP server instructions
- The bypass is behavioral (no_s proves capability), generalizable (5 servers), and partially fixable (host-level +35pp, BCD +86% for 20/24)
- But no universal fix: individual factors backfire, and extreme models resist intervention
- Call to action: MCP hosts should incorporate instruction-priority mechanisms; server developers should design for the worst-performing client LLM

---

## References (~1 page)

~19 references (14 existing + 5 new)

---

## Tables & Figures

| ID | Content | Size |
|---|---|---|
| Table 1 | Baseline φ heatmap: 5 servers × 23 models | ~0.5 page |
| Table 2 | Bypass gap summary per server | ~0.25 page |
| Table 3 | Channel comparison: instructions vs Resources | ~0.25 page |
| Table 4 | Cost analysis: tokens/latency per condition | ~0.25 page |
| Table 5 | Host comparison: standard vs priority | ~0.25 page |
| Figure 1 | Bypass gap bar chart (server × provider) | ~0.3 page |
| Figure 2 | Host comparison paired bars | ~0.3 page |

Total visual elements: ~2 pages

---

## Page Budget

| Section | Words | Pages |
|---|---|---|
| §1 Introduction | 600 | 1.0 |
| §2 Background | 600 | 1.0 |
| §3 RQs | 300 | 0.5 |
| §4 Design | 900 | 1.5 |
| §5 Results | 1200 | 2.0 |
| §6 Discussion | 300 | 0.5 |
| §7 Conclusion | 300 | 0.5 |
| Tables/Figures | — | 2.0 |
| References | — | 1.0 |
| **Total** | **~4200** | **~10 pages** |

⚠️ Over budget by ~2 pages. Compression options:
- Reduce Table 1 to provider-averaged (saves ~0.3 page)
- Merge Tables 3+5 into one (saves ~0.2 page)
- Tighten §4 Design (cut host implementation details to appendix)
- Cut Figure 2 (host comparison can be table only)
