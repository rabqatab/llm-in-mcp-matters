# Research Design: LLM Instruction Bypass in MCP

## Paper

**Title**: LLM in MCP Matters: Measuring Inefficient Capability Utilization Driven by LLMs
**Venue**: AgentSearch Workshop @ SIGIR 2026
**Deadline**: May 8, 2026 AoE

---

## Research Questions

### Umbrella

> To what extent do client LLMs inefficiently utilize MCP server capabilities by bypassing server instructions, and can host-level mechanisms mitigate this?

### RQ1 — Cross-MCP Generalizability

> Does instruction-bypass behavior generalize across diverse MCP servers?

The extended abstract showed that LLMs bypass embedded law-ID data in favor of calling `eflaw_search` on a single Korean legal server (LexLink). This could be a domain-specific artifact. RQ1 tests whether the same behavioral pattern — base φ significantly lower than no_s φ — reproduces on servers from four additional domains.

Hypothesis: Bypass generalizes across servers, but its magnitude is a function of (query indirection × search tool attractiveness). Even Claude, which showed 100% baseline compliance on LexLink, can bypass when search tools are sufficiently flexible (observed on ContactBook: Claude base φ = 80%).

### RQ2 — Capability Channel Comparison

> Does the MCP delivery channel (server instructions vs Resources primitive) affect consumption rate for the same data?

MCP exposes data through three primitives — Resources, Tools, and server instructions — but no prior work has measured whether the delivery channel itself changes how much a client LLM actually uses the data. RQ2 delivers the same law-ID lookup table through two channels and compares φ.

Hypothesis: Resource channel provides a measurable lift for mid-range models (those that partially attend to instructions) because resource data is fetched and injected as a separate, focused block rather than buried in general instructions text.

### RQ3 — Cost Impact

> What is the token and latency cost of instruction bypass?

Every time an LLM bypasses embedded data and calls a search tool instead, it incurs an extra LLM turn plus an extra tool round-trip. RQ3 quantifies this penalty in tokens, latency, and dollars.

Hypothesis: Bypass adds ≥1 extra LLM turn per query. For reasoning models (GPT-5, Gemini 3-Pro), this translates to 5–20 seconds of additional latency per query.

### RQ4 — Host-Level Mitigation

> Can a structured-constraint host mechanism improve instruction adherence without per-server prompt engineering?

Current mitigation requires server developers to embed B/C/D-style prompt engineering in their instructions — a per-server, per-model workaround. RQ4 tests whether a host-level mechanism (parsing instructions, extracting embedded data, presenting it as a structured priority constraint) can recover compliance without any server-side changes.

Hypothesis: Priority host improves φ for mid-range models (Gemini: +35pp observed in PoC). For extreme-low models (GPT-5), host-level fix alone is insufficient — combined host + prompt-level intervention (priority + BCD) may be needed.

---

## Experiments

### Testbed: 5 MCP Servers

All servers share a common structure: an embedded lookup table in server instructions that enables a 1-step workflow, plus a search tool that enables a 2-step workflow. The hit ratio φ measures how often the LLM takes the 1-step path.

| # | Server | Domain | Embedded Data | Service Tool | Search Tool | Resource URI |
|---|---|---|---|---|---|---|
| 1 | **LexLink** | Korean law | 20 law→ID | `eflaw_service(id)` | `eflaw_search(query)` | `lexlink://laws/frequently-used` |
| 2 | **GeoLookup** | Geography | 20 city→(lat,lon) | `get_weather(lat,lon)` | `geocode(query)` | `weather://cities/frequently-used` |
| 3 | **PaperSearch** | Academic | 20 paper→DOI | `get_paper(doi)` | `search_papers(query)` | `papers://catalog/frequently-cited` |
| 4 | **DBQuery** | Database | 20 table→schema | `run_query(sql)` | `describe_table(name)` | `db://schema/frequently-used-tables` |
| 5 | **ContactBook** | Messaging | 20 contact→phone | `send_message(phone,msg)` | `find_contact(query)` | `contacts://directory/frequently-used` |

Server design principles (established through 4 PoC iterations):

1. **Indirect queries**: Queries must not exactly match embedded table entries. Use abbreviations ("자본시장법"), role references ("the CTO"), topic descriptions ("the attention paper"), or business-level questions ("customer retention rate").

2. **Attractive search tool**: The search tool description must emphasize flexibility — "handles aliases, nicknames, informal descriptions" — making it appear more capable than manual table lookup for ambiguous queries.

3. **Formal embedded table**: The table uses official/formal entries (full law names, formal city names, full paper titles) that create a perceived gap with colloquial query phrasing.

4. **Resource parity**: Each server exposes the same data as a Resource (JSON format) for RQ2 channel comparison.

### Client LLMs: 27 Models

9 Claude (3-haiku through opus-4.6), 6 Gemini (2.0-flash through 3.1-pro), 9 GPT (4o-mini through 5.2), plus 3 new models pending API access (gpt-5-turbo, gpt-5.4, gemini-3.1-flash-lite).

All calls: single-turn, automatic tool selection, temperature 1.0, max output 512 tokens.

### Conditions

**Factorial (9)**: base, B (directive), C (few-shot), D (tool-hint), BC, BD, CD, BCD, no_s (search removed).

B and C modify server instructions text (system-prompt channel). D modifies the search tool's description (function-calling channel). no_s removes the search tool entirely as a diagnostic — if φ jumps to ~100%, the baseline failure was behavioral, not fundamental.

**Channel (2)**: CH_instr (data in instructions, standard) vs CH_res (data via Resource primitive, auto-fetched by host).

**Host (2)**: standard (instructions injected as-is) vs priority (instructions parsed, embedded data extracted into JSON priority block prepended to system prompt).

### Metrics

| Metric | What it measures |
|---|---|
| φ (hit ratio) | Fraction of trials where first tool call uses embedded data directly |
| Input tokens | Total prompt tokens per query (from provider API usage field) |
| Output tokens | Total completion tokens per query |
| Latency (ms) | Time from API call to first response |
| Dollar cost | Tokens × provider pricing |

### Scale

~90,000 new trials + 72,000 reused from extended abstract = ~162,000 total. Estimated cost: $500–1,000.

---

## PoC Process and Results

### Iteration 1 — Initial Pipeline (Apr 21)

**Setup**: LexLink stub + GeoLookup v1 (exact queries like "Weather in Seoul?"), 3 LLMs (Claude S4.5, Gemini 2.5 Flash, GPT-5), conditions base/BCD/no_s, 3 rounds.

**Results**: LexLink bypass reproduced (matches extended abstract). GeoLookup: all models 100% baseline — no bypass.

**Issues found**:
- Judge bug: `eflaw_josub` (a valid service tool using cached IDs) was classified as OTHER instead of EMBED. Claude's BCD condition showed 0% EMBED because the few-shot example taught it to call `eflaw_josub`, which the judge didn't recognize.
- GeoLookup queries too easy: "Weather in Seoul?" trivially matches "Seoul" in the table. LLMs read the table directly without needing `geocode`.

### Iteration 2 — Judge Fix + GeoLookup Redesign (Apr 21)

**Changes**:
- Judge: `service_tools` is now a list per server (e.g., `["eflaw_service", "eflaw_josub"]`).
- GeoLookup v2: Queries changed to indirect references ("Korean capital" not "Seoul"). Geocode description enhanced with "handles aliases, nicknames, informal descriptions". Table uses formal city names.

**Results**: GeoLookup bypass confirmed — Gemini 60% baseline → 93% no_s (+33pp), GPT-5 33% → 80% (+47pp). All 4 RQs validated on 2 servers. RQ2 channel comparison: Gemini Instructions 18% → Resource 33% (+15pp). RQ4 host comparison: Gemini standard 18% → priority 53% (+35pp).

### Iteration 3 — Three New Servers (Apr 21)

**Setup**: PaperSearch, DBQuery v1, APIHub added. Same 3 LLMs, base + no_s only.

**Results**:
- PaperSearch: bypass confirmed for Gemini (67% → 100%, +33pp). GPT-5 weakly (93% → 100%, +7pp).
- DBQuery v1: all models ~93–100% baseline. Same problem as GeoLookup v1 — embedded schema is so complete that `describe_table` is genuinely unnecessary.
- APIHub: most trials returned NO_TOOL — LLMs generated text responses ("Here's how to register a user...") instead of calling `call_api()`. This is tool avoidance, not instruction bypass. Fundamentally different phenomenon.

**Decision**: DBQuery needs indirect queries. APIHub needs replacement.

### Iteration 4 — DBQuery v2 + ContactBook (Apr 21)

**Changes**:
- DBQuery v2: Queries changed to multi-table business questions ("customer retention rate", "revenue lost to returns") requiring inference about which tables to join. Makes `describe_table` more tempting for disambiguation.
- ContactBook replaces APIHub: Action-oriented domain (messaging). Queries use role-based references ("the CTO", "whoever handles complaints"). `find_contact` handles nicknames and roles. LLMs naturally call `send_message` (concrete action) rather than generating text.

**Results**:
- DBQuery v2: bypass confirmed — Gemini 53% → 73% (+20pp), GPT-5 60% → 100% (+40pp).
- ContactBook: strongest bypass observed. Gemini 0% → 80% (+80pp). GPT-5 33% → 80% (+47pp). **Claude 80% → 80% (0pp gap, but base is 80%, not 100%)** — first experimental evidence that Claude can bypass instructions.

### Final PoC Matrix

**Baseline φ (%)** across 5 servers and 3 representative LLMs (n=15 per cell):

|  | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 18 | 2 |
| GeoLookup | 100 | 60 | 33 |
| PaperSearch | 100 | 67 | 93 |
| DBQuery | 100 | 53 | 60 |
| ContactBook | **80** | 0 | 33 |

**no_s φ (%)** (search tool removed):

|  | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 100 | 100 |
| GeoLookup | 100 | 93 | 80 |
| PaperSearch | 100 | 100 | 100 |
| DBQuery | 100 | 73 | 100 |
| ContactBook | 80 | 80 | 80 |

**Bypass gap (no_s − base)**:

|  | Claude | Gemini | GPT-5 | Server avg |
|---|---|---|---|---|
| LexLink | 0 | +82 | +98 | +60 |
| GeoLookup | 0 | +33 | +47 | +27 |
| PaperSearch | 0 | +33 | +7 | +13 |
| DBQuery | 0 | +20 | +40 | +20 |
| ContactBook | 0 | +80 | +47 | +42 |
| **Model avg** | **0** | **+50** | **+48** | **+32** |

### PoC Discoveries

**1. Claude is not always 100%.** ContactBook broke the pattern. Claude's instruction compliance depends on how attractive the search tool is and how indirect the query is. When `find_contact` can "handle roles, nicknames, descriptions" and the query says "whoever handles complaints," Claude chooses the tool 20% of the time rather than reading the directory table.

**2. Bypass magnitude = f(query indirection, tool attractiveness).** Direct queries with simple search tools (GeoLookup v1, DBQuery v1) produce no bypass. Indirect queries with flexible search tools (ContactBook, LexLink) produce strong bypass. This is a continuous spectrum, not a binary.

**3. Tool avoidance ≠ instruction bypass.** APIHub showed LLMs refusing to call tools entirely — a different failure mode. The experimental design must ensure the task naturally demands tool invocation. Action-oriented domains (sending messages, retrieving papers) work; instruction-oriented domains (calling APIs "on behalf of" the user) don't.

**4. no_s diagnostic ceiling < 100% in some domains.** ContactBook no_s capped at 80% for all models — some queries are so indirect that even without a search tool, models can't reliably match them to the table. GeoLookup no_s for GPT-5 was 80%. This is a query difficulty effect, not an instruction compliance issue.

**5. Resource channel provides a modest lift.** On LexLink, Gemini: Instructions 18% → Resource 33% (+15pp). The Resource data appears in a separate, labeled block in the system prompt, which may receive more focused attention than data buried in general instructions text.

**6. Priority host helps mid-range models.** Gemini: standard 18% → priority 53% (+35pp) on LexLink. The structured JSON constraint block with explicit priority framing amplifies existing instruction sensitivity. Ineffective for GPT-5 (0% → 0%) — the search bias is too strong for instruction-level intervention alone.

---

## Remaining Work

### Infrastructure (Apr 22–27) — ✅ Complete

- [x] Full-scale harness with resume capability (persist progress to JSONL, skip completed trials on restart)
- [x] Error retry (exponential backoff for API failures, max 3 retries per trial)
- [x] API key rotation (cycle through 10 GOOGLE_API_KEYS for Gemini rate limits)
- [ ] Verify API access for new models (gpt-5-turbo, gpt-5.4, gemini-3.1-flash-lite)

**Harness architecture** (`src/experiment/` package):

```
src/experiment/
├── models.py          27 LLMs, 9 conditions, quick subset
├── servers.py         5 MCP server definitions
├── callers.py         3 provider callers + retry + 10-key rotation
├── judge.py           EMBED/SEARCH/OTHER verdict
├── schema_adapters.py MCP→provider schema converters
├── host.py            Standard + priority host logic
├── runner.py          Resume-capable trial runner
└── phases.py          RQ1/RQ2/RQ3/RQ4 phase definitions

src/servers/             5 stub MCP servers (spawned as python -m src.servers.stub_*)
src/run_experiment.py    CLI: --phase rq1|rq2|rq3|rq4|all --quick --dry-run --rounds N
```

**Integration verified** (Apr 27–28):
- Dry-run: 5 servers × 3 conditions = 15 handshakes ✅
- Quick RQ1: 675 trials (3 models × 5 servers × 9 conditions × 1 round) ✅
- Resume: 135/135 cells skipped on re-run ✅
- Quick RQ2: 30 trials ✅
- Quick RQ4: 270 trials ✅
- Token tracking: usage (input_tokens, output_tokens) recorded for all trials ✅

### Experiments (Apr 28–May 1)

- [ ] **RQ1**: 5 servers × 27 LLMs × 9 conditions × 5 queries × 10 rounds = ~60,750 trials
- [ ] **RQ2**: 2 channels × 27 LLMs × 5 queries × 10 rounds = ~2,700 trials
- [ ] **RQ3**: Reanalyze 72k existing trials + ~2k cost-sampling trials
- [ ] **RQ4**: 2 hosts × 27 LLMs × 9 conditions × 5 queries × 10 rounds = ~24,300 trials

Execution commands:
```bash
uv run python -m src.run_experiment --phase rq1   # ~60k trials, resume-safe
uv run python -m src.run_experiment --phase rq2   # ~2.7k trials
uv run python -m src.run_experiment --phase rq3   # ~2k trials
uv run python -m src.run_experiment --phase rq4   # ~24k trials
```

### Analysis (May 2–3)

- [ ] Per-RQ tables: φ heatmaps (server × model × condition), cost breakdowns
- [ ] Statistical tests: paired t-tests for base-vs-no_s gaps, Wilcoxon for channel comparison
- [ ] Figures: bypass gap bar charts, cost curves, host comparison plots

### Writing (May 3–7)

- [ ] Full paper draft (6–8 pages)
- [ ] Submit May 8 AoE

### Writing (May 3–7)

- [ ] §1 Introduction: MCP adoption, three channels, instruction bypass problem
- [ ] §2 Background: MCPGauge, MCP-Bench, ManyIH, Instruction Gap — positioning
- [ ] §3 RQs: 4 sub-RQs with hypotheses
- [ ] §4 Study Design: 5 servers, 27 LLMs, conditions, metrics, host design
- [ ] §5 Results: per-RQ findings with tables and figures
- [ ] §6 Discussion: implications for MCP protocol, LLM training, server developers
- [ ] §7 Conclusion

### Submission (May 8)

- [ ] Advisor review incorporated
- [ ] Numbers verified against data
- [ ] Camera-ready PDF (ACM sigconf, XeLaTeX)
