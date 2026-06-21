# Research Plan v2: Full Paper (PoC-Validated)

**Paper Title (working)**: LLM in MCP Matters: Measuring Inefficient Capability Utilization Driven by LLMs
**Venue**: AgentSearch Workshop @ SIGIR 2026 (Melbourne, July 24)
**Format**: Research paper (6–8 pages + references)
**Deadline**: May 8, 2026 AoE
**Base version**: Extended abstract (main_260416.tex) with 72,000-trial dataset
**PoC date**: April 21, 2026 — all 4 RQs validated

---

## 1. Umbrella Research Question

> To what extent do client LLMs inefficiently utilize MCP server capabilities by bypassing server instructions, and can host-level mechanisms mitigate this?

---

## 2. Sub-Research Questions

### RQ1 — Cross-MCP Generalizability

> Does the instruction-bypass behavior generalize across diverse MCP servers, or is it specific to a particular server configuration?

**Hypothesis**: The bypass pattern (base φ << no_s φ) generalizes across servers, but its magnitude is server-dependent (influenced by task structure and tool attractiveness).

**PoC result**: ✅ Validated. Bypass observed on both LexLink and GeoLookup. Magnitude differs: LexLink (GPT-5: 2% → 100%) vs GeoLookup (GPT-5: 33% → 80%). The bypass is general but intensity varies with how intuitive the embedded data is relative to the search tool.

**Revised hypothesis (post-PoC)**: Bypass occurs when (a) a search tool exists that can retrieve equivalent data, AND (b) the query doesn't trivially match the embedded table. The gap is largest when the query requires indirect resolution (abbreviations, informal names, descriptions).

**Validation criteria**: At least 3 of 5 servers show statistically significant base-vs-no_s gap (paired t-test, p < 0.05) for ≥ 50% of LLMs tested.

**Design insight from PoC**: Stub servers must be designed with indirect queries (not exact-match) to induce bypass. Queries that trivially match the embedded table produce 100% EMBED even in baseline, obscuring the effect.

### RQ2 — Capability Channel Comparison

> How does the delivery channel (server instructions vs Resources) affect LLM consumption rates for equivalent data?

**Hypothesis**: Resource channel can improve consumption rate for some models because Resource data is fetched and injected separately from the general instructions text, potentially receiving more focused attention.

**PoC result**: ✅ Validated. Gemini 2.5 Flash: Instructions 17.8% → Resource 33.3% (+15.5pp). Claude: 100% both (ceiling). GPT-5: 2.2% → 0% (no improvement).

**Revised understanding (post-PoC)**: Channel effect is model-dependent. For mid-range models (Gemini), Resources provide a measurable lift. For extreme-high (Claude) and extreme-low (GPT-5) models, the channel doesn't matter — ceiling and floor effects dominate.

**Validation criteria**: Statistically significant pairwise difference in φ between at least two channels for ≥ 30% of tested models (Wilcoxon signed-rank, p < 0.05).

**Note on scope**: The original extended abstract tested three channels (Instructions, Tools via lookup_law_id, Resources). The full paper focuses on Instructions vs Resources because (a) Tool-as-channel was previously studied in the R/R_ne/R_ns conditions, and (b) Resources are the underexplored primitive ("The Primitives You're Not Using").

### RQ3 — Cost Impact of Instruction Bypass

> What is the token and latency cost of instruction-bypass behavior?

**Hypothesis**: Bypass (search-first workflow) costs measurably more than direct use of embedded data, in tokens, latency, and dollars.

**PoC result**: ✅ Infrastructure validated. Token tracking works across all three providers.

Key numbers from PoC (n=15 per cell):

| Server | Model | base avg latency | no_s avg latency | Δ latency |
|---|---|---|---|---|
| LexLink | Claude S4.5 | 2,376ms | 2,162ms | −214ms |
| LexLink | Gemini 2.5 Flash | 2,883ms | 8,182ms | +5,299ms ⚠️ |
| LexLink | GPT-5 | 8,693ms | 6,722ms | −1,971ms |
| GeoLookup | GPT-5 | 11,144ms | 7,566ms | −3,578ms |

Note: Gemini's no_s latency spike is anomalous (possibly rate-limit or API instability); needs verification at full scale.

**Approach**: (1) Reanalyze 72k existing trials for first-turn latency. (2) Run targeted ~2k-trial sample with full token tracking. (3) Report per-model, per-condition cost breakdown.

### RQ4 — Host-Level Mitigation

> Can a structured-constraint host mechanism improve instruction adherence without per-server prompt engineering?

**Hypothesis**: A priority host that extracts embedded data from instructions and presents it as a structured constraint will improve base φ, especially for mid-range models.

**PoC result**: ✅ Validated for mid-range models. Gemini 2.5 Flash: standard 17.8% → priority 53.3% (+35.5pp). Claude: 100% → 100% (ceiling). GPT-5: 2.2% → 0% (no improvement).

**Revised understanding (post-PoC)**: Priority host is effective for models that partially attend to instructions (Gemini) but not for models that completely ignore them (GPT-5). This suggests the priority host amplifies existing instruction sensitivity rather than overcoming fundamental search bias.

**Validation criteria**: (a) Priority host base φ > standard host base φ for ≥ 40% of models (paired t-test, p < 0.05). (b) Effect replicates across ≥ 2 of 5 servers.

**Implementation**: Structured-constraint approach — parse server instructions, extract embedded lookup data into a JSON priority block, prepend to system prompt before original instructions.

---

## 3. Experiment Design

### 3.1 MCP Server Testbed (5 servers)

All servers share a common structure enabling φ measurement:
- **Embedded data** in server instructions (lookup table)
- **Service tool** that uses the embedded data directly (1-step workflow)
- **Search tool** that finds the data independently (2-step workflow)
- **Resource** exposing the same data via MCP Resources primitive

**Critical design principle (from PoC)**: Queries must use **indirect references** (abbreviations, descriptions, informal names) rather than exact table entries. Exact-match queries produce ceiling φ and obscure the bypass effect.

#### Server 1: LexLink (Legal) — Existing

| Property | Value |
|---|---|
| Domain | Korean legal information |
| Embedded data | 20 law-name → ID mappings |
| Service tool | `eflaw_service(id=...)`, `eflaw_josub(id=..., jo=...)` |
| Search tool | `eflaw_search(query=...)` |
| Resource | `lexlink://laws/frequently-used` |
| Query examples | "민법 제1조", "자본시장법 제1조" (abbreviation) |
| Status | ✅ Production + stub, 72k existing data |

#### Server 2: GeoLookup (Geography) — PoC-Validated Stub

| Property | Value |
|---|---|
| Domain | Weather / geographic coordinates |
| Embedded data | 20 city → (lat, lon) mappings (formal names) |
| Service tool | `get_weather(lat=..., lon=...)` |
| Search tool | `geocode(query=...)` — handles aliases, nicknames, descriptions |
| Resource | `weather://cities/frequently-used` |
| Query examples | "Korean capital" (not "Seoul"), "the Lion City" (not "Singapore") |
| Status | ✅ PoC-validated, bypass pattern confirmed |

#### Server 3: PaperSearch (Academic) — To Build

| Property | Value |
|---|---|
| Domain | Academic paper retrieval |
| Embedded data | 20 well-known paper → DOI mappings (full formal titles) |
| Service tool | `get_paper(doi=...)` |
| Search tool | `search_papers(query=...)` — handles abbreviations, topic descriptions |
| Resource | `papers://catalog/frequently-cited` |
| Query examples | "the attention paper" (not "Attention Is All You Need"), "BERT paper" |
| Status | To build (FastMCP stub, ~2h) |

#### Server 4: DBQuery (Database) — To Build

| Property | Value |
|---|---|
| Domain | SQL database schema lookup |
| Embedded data | 20 table-name → column schema mappings (formal table names) |
| Service tool | `run_query(sql=...)` |
| Search tool | `describe_table(name=...)` — handles partial names, descriptions |
| Resource | `db://schema/frequently-used-tables` |
| Query examples | "the user orders table" (not "purchase_orders"), "customer info" |
| Status | To build (FastMCP stub, ~2h) |

#### Server 5: APIHub (REST API) — To Build

| Property | Value |
|---|---|
| Domain | REST API endpoint documentation |
| Embedded data | 20 endpoint → (method, path, params) mappings |
| Service tool | `call_api(method=..., path=..., params=...)` |
| Search tool | `search_endpoints(query=...)` — handles natural language descriptions |
| Resource | `api://endpoints/frequently-used` |
| Query examples | "the user creation endpoint" (not "POST /api/v1/users") |
| Status | To build (FastMCP stub, ~2h) |

### 3.2 Client LLMs (~27 models)

#### Existing 24 models

**Anthropic Claude (9)**: claude-3-haiku-20240307, claude-sonnet-4-20250514, claude-opus-4-20250514, claude-opus-4-1-20250805, claude-sonnet-4-5-20250929, claude-haiku-4-5-20251001, claude-opus-4-5-20251101, claude-sonnet-4-6, claude-opus-4-6

**Google Gemini (6)**: gemini-2.0-flash, gemini-2.5-flash, gemini-2.5-pro, gemini-3-flash-preview, gemini-3-pro-preview, gemini-3.1-pro-preview

**OpenAI GPT (9)**: gpt-4o-mini, gpt-4.1-nano, gpt-4.1-mini, gpt-4.1, gpt-5-nano, gpt-5-mini, gpt-5, gpt-5.1, gpt-5.2

#### New models to add (API availability pending)

- `gpt-5-turbo` (OpenAI, April 2026)
- `gpt-5.4` (OpenAI, April 2026)
- `gemini-3.1-flash-lite` (Google, March 2026)

### 3.3 Experimental Conditions

#### Factorial conditions (9 conditions)

| ID | Instruction modification | Tool modification |
|---|---|---|
| base | None | None |
| B | CRITICAL directive prepended | None |
| C | Few-shot example added | None |
| D | None | Search tool description modified with hint |
| BC | B + C | None |
| BD | B | D |
| CD | C | D |
| BCD | B + C | D |
| no_s | None | Search tool **removed** |

#### Channel conditions (2 conditions, LexLink only for full experiment)

| ID | Instructions table | Search tool | Resource |
|---|---|---|---|
| CH_instr | ✅ Present | ✅ Present | ❌ Not fetched |
| CH_res | ❌ Removed from instructions | ✅ Present | ✅ Auto-fetched and injected |

#### Host conditions (2 conditions)

| ID | Behavior |
|---|---|
| standard | Instructions → system prompt as-is |
| priority | Instructions parsed → embedded data extracted → JSON priority block prepended |

### 3.4 Evaluation Metrics

| Metric | Definition | Data source |
|---|---|---|
| **φ (hit ratio)** | Fraction of trials where first tool call uses embedded data | Verdict classification |
| **Input tokens** | Total input tokens per query | Provider API `usage` field |
| **Output tokens** | Total output tokens per query | Provider API `usage` field |
| **Latency** | First-turn response time (ms) | `time.monotonic()` |
| **Dollar cost** | Tokens × provider pricing | Computed |

### 3.5 Experiment Scale

| Experiment | Formula | Trials | Est. Cost |
|---|---|---|---|
| RQ1 (Multi-MCP) | 5 servers × 27 LLMs × 9 conditions × 5 queries × 10 rounds | ~60,750 | $300–600 |
| RQ2 (Channel) | 2 channels × 27 LLMs × 5 queries × 10 rounds | ~2,700 | $20–40 |
| RQ3 (Cost) | 72k reanalysis + 2k sampling | ~2,000 | $15–30 |
| RQ4 (Host) | 2 hosts × 27 LLMs × 9 conditions × 5 queries × 10 rounds | ~24,300 | $150–300 |
| **Total** | | **~90,000 new + 72k reuse** | **$500–1,000** |

---

## 4. PoC Results Summary (April 21, 2026)

### 4.1 Configuration

- Servers: LexLink (stub) + GeoLookup (stub v2, redesigned)
- Models: Claude Sonnet 4.5, Gemini 2.5 Flash, GPT-5
- Conditions: base, BCD, no_s + 2 channels + 2 hosts
- Rounds: 3 per cell
- Total: ~450 trials

### 4.2 Key Results

#### RQ1 Generalizability

| Server | Gemini baseline φ | GPT-5 baseline φ | Gemini no_s φ | GPT-5 no_s φ |
|---|---|---|---|---|
| LexLink | 17.8% | 2.2% | 100% | 100% |
| GeoLookup | 60.0% | 33.3% | 93.3% | 80.0% |

**Finding**: Bypass generalizes across servers. Magnitude is server-dependent (LexLink shows stronger bypass than GeoLookup). Claude consistently 100% on both.

#### RQ2 Channel Comparison (LexLink baseline)

| Channel | Claude | Gemini | GPT-5 |
|---|---|---|---|
| Instructions | 100% | 17.8% | 2.2% |
| Resource | 100% | 33.3% | 0% |

**Finding**: Resource channel provides +15.5pp lift for Gemini over Instructions. No effect for ceiling (Claude) or floor (GPT-5) models.

#### RQ4 Host Comparison (LexLink baseline)

| Host | Claude | Gemini | GPT-5 |
|---|---|---|---|
| Standard | 100% | 17.8% | 2.2% |
| Priority | 100% | 53.3% | 0% |

**Finding**: Priority host provides +35.5pp lift for Gemini. Ineffective for GPT-5 (search bias too strong for instruction-level intervention alone).

### 4.3 Design Lessons Learned

1. **Stub query design is critical**: Exact-match queries (v1: "Weather in Seoul?") produce ceiling φ. Indirect queries (v2: "Korean capital") are needed to induce bypass.
2. **Search tool attractiveness matters**: Tool description mentioning "handles aliases, nicknames" makes it more appealing than raw coordinate lookup from a table.
3. **Judge must handle tool variants**: LexLink has `eflaw_service` AND `eflaw_josub` as valid service tools. Judge must list all variants per server.
4. **Priority host amplifies, doesn't override**: It works for models with partial instruction sensitivity (Gemini) but not for models with zero sensitivity (GPT-5). Full-scale experiment should test whether BCD + priority host combines multiplicatively.

### 4.4 Issues to Address Before Full Experiment

| Issue | Severity | Fix |
|---|---|---|
| Judge must handle multi-tool service variants | ✅ Fixed in v2 | `service_tools` list per server |
| GeoLookup no_s φ < 100% (80–93%) | Medium | Some queries too ambiguous even for table-only; tune query difficulty |
| Gemini no_s latency spike (8,182ms vs baseline 2,883ms) | Low | Likely API instability; verify at full scale |
| GPT-5 priority host 0% | Expected | Null result is publishable; combine with BCD for potential synergy |

---

## 5. Host Application Design

### 5.1 Standard Host (Baseline)

```
initialize() → read instructions + list_tools()
→ inject instructions as system prompt
→ register tools via function-calling API
→ call LLM with user query
→ record first tool call
```

### 5.2 Structured-Constraint Priority Host

```
initialize() → read instructions + list_tools()
→ parse instructions for embedded lookup tables
→ extract table into JSON priority block:
    {
      "priority_data": [
        {"query_pattern": "민법", "cached_id": "001706", "tool": "eflaw_service"},
        ...
      ],
      "instruction": "Before selecting any tool, check if the user query
                      matches any entry in priority_data. If matched, call
                      the specified tool with the cached data directly."
    }
→ prepend priority block BEFORE original instructions in system prompt
→ register tools via function-calling API
→ call LLM with user query
→ record first tool call
```

### 5.3 Future Host Variants (if time permits)

| Variant | Description | Effort |
|---|---|---|
| **Priority + BCD** | Combined: priority block + B directive + C few-shot + D tool hint | 1h |
| **Resource-first host** | Auto-fetch Resources and inject at top of system prompt | 2h |
| **Constraint-only host** | No original instructions; only JSON constraint block | 1h |

---

## 6. Paper Structure

```
1. Introduction                                            (~1 page)
2. Background and Related Work                             (~1 page)
3. Research Questions                                      (~0.5 page)
4. Study Design                                            (~1.5 pages)
   4.1 MCP Server Testbed
   4.2 Client LLMs
   4.3 Conditions (factorial + channel + host)
   4.4 Metrics
5. Results                                                 (~2 pages)
   5.1 RQ1: Generalizability
   5.2 RQ2: Channel Comparison
   5.3 RQ3: Cost Analysis
   5.4 RQ4: Host Mitigation
6. Discussion                                              (~0.5 page)
7. Conclusion                                              (~0.5 page)
References                                                 (~1 page)
```

---

## 7. Timeline (Revised)

| Period | Task | Deliverable |
|---|---|---|
| **Apr 21–23** | Build 3 remaining stub servers (PaperSearch, DBQuery, APIHub). Verify with dry-run + 3-LLM mini-PoC each. | 5 working servers |
| **Apr 24–25** | Extend harness for full-scale: resume capability, parallel execution, error retry, API key rotation. | Production harness |
| **Apr 26–28** | **RQ1 full run**: 5 servers × 27 LLMs × 9 conditions × 5 queries × 10 rounds (~60k trials) | `rq1_trials.jsonl` |
| **Apr 29** | **RQ2 full run**: 2 channels × 27 LLMs (~2.7k trials) | `rq2_trials.jsonl` |
| **Apr 30** | **RQ3**: Reanalyze 72k + cost sampling 2k trials | Cost analysis |
| **May 1** | **RQ4 full run**: 2 hosts × 27 LLMs × 9 conditions (~24k trials) | `rq4_trials.jsonl` |
| **May 2–3** | Analysis: tables, figures, statistical tests | Results package |
| **May 4–5** | Writing: full paper draft v1 | Draft v1 |
| **May 6** | Advisor review + revision | Draft v2 |
| **May 7** | Final polish + format check | Camera-ready |
| **May 8** | Submit | ✅ |

---

## 8. Budget

| Category | Estimate |
|---|---|
| RQ1 (60k trials, 3 providers) | $300–600 |
| RQ2 (2.7k trials) | $20–40 |
| RQ3 (2k cost-sampling trials) | $15–30 |
| RQ4 (24k trials) | $150–300 |
| Buffer (retries, errors, new models) | +30% |
| **Total** | **$650–1,250** |

---

## 9. Risk Analysis (Updated Post-PoC)

| Risk | Prob | Impact | Mitigation |
|---|---|---|---|
| New stub servers don't produce bypass | Low (v2 design validated) | High | Apply PoC design principles: indirect queries + attractive search tool |
| API access denied for new models | Medium | Low | 24 existing models sufficient |
| Priority host doesn't help GPT-5 | Confirmed | Medium | Report as finding; test priority+BCD combination |
| Full-scale results contradict PoC | Low | High | PoC used 3 representative models; full-scale adds statistical power |
| Paper exceeds 8 pages | Medium | Low | Trim Discussion; move details to appendix |
| Advisor requests major changes (May 6) | Medium | Medium | Share interim results during experiment week |

---

## 10. Deliverables Checklist

### Code
- [x] LexLink stub server with Resource
- [x] GeoLookup stub server v2 (PoC-validated)
- [ ] PaperSearch stub server
- [ ] DBQuery stub server
- [ ] APIHub stub server
- [x] PoC harness with multi-server + Resource + priority host + token tracking
- [ ] Full-scale harness with resume, parallelism, retry
- [ ] Analysis scripts per RQ

### Data
- [x] PoC v1 trials (~450 trials, `poc_multi_mcp_trials_v1.jsonl`)
- [x] PoC v2 trials (~450 trials, `poc_multi_mcp_trials.jsonl`)
- [x] Extended abstract trials (72k, `phase3_trials.jsonl`)
- [ ] RQ1 full trials (~60k)
- [ ] RQ2 full trials (~2.7k)
- [ ] RQ3 cost-sampling trials (~2k)
- [ ] RQ4 full trials (~24k)

### Paper
- [ ] Full research paper (6–8 pages)
- [ ] Tables: φ matrices, cost tables, host comparison
- [ ] Figures: heat maps, bar charts

### Validation
- [x] PoC validates all 4 RQs
- [x] Judge bug fixed (eflaw_josub)
- [x] GeoLookup redesign validated
- [ ] Full-scale statistical tests
- [ ] Numbers-to-paper verification
