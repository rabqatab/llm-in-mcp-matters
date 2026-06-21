# Research Plan: Full Paper Upgrade

**Paper Title (working)**: LLM in MCP Matters: Measuring Inefficient Capability Utilization Driven by LLMs
**Venue**: AgentSearch Workshop @ SIGIR 2026 (Melbourne, July 24)
**Format**: Research paper (6–8 pages + references)
**Deadline**: May 8, 2026 AoE
**Base version**: Extended abstract (main_260416.tex) with 72,000-trial dataset

---

## 1. Umbrella Research Question

> To what extent do client LLMs inefficiently utilize MCP server capabilities by bypassing server instructions, and can host-level mechanisms mitigate this?

---

## 2. Sub-Research Questions

### RQ1 — Cross-MCP Generalizability

> Does the instruction-bypass behavior generalize across diverse MCP servers, or is it specific to a particular server configuration?

**Hypothesis**: The bypass pattern (base φ << no_s φ) is server-agnostic and LLM-dependent — it will reproduce across 5 servers from different domains.

**Validation criteria**: At least 4 of 5 servers show statistically significant base-vs-no_s gap (paired t-test, p < 0.01) across majority of LLMs.

**Why this matters**: The extended abstract's single-domain (LexLink) limitation was a known weakness. Multi-MCP evidence elevates the finding from domain-specific observation to general phenomenon.

**Positioning vs prior work**: MCP-Bench tests 28 servers but measures task completion, not instruction adherence. MCPAgentBench tests tool selection with distractors but not the behavioral-vs-fundamental distinction (no diagnostic condition). Our cross-MCP study is the first to isolate instruction bypass as the independent variable across multiple servers.

### RQ2 — Capability Channel Comparison

> How does the delivery channel (server instructions vs tool schemas vs Resources) affect LLM consumption rates for equivalent data?

**Hypothesis**: Consumption rate follows Tools > Instructions > Resources, because tool schemas are guaranteed to reach the LLM via function-calling API, instructions depend on host injection policy, and Resources depend on host fetch-and-inject decisions.

**Validation criteria**: Statistically significant pairwise differences in consumption rate between all three channels (Wilcoxon signed-rank, p < 0.05).

**Why this matters**: MCP defines three capability primitives but no one has measured how their delivery channel affects actual consumption. The MCP community blog ("The Primitives You're Not Using") explicitly flagged Resources underuse but provided no empirical evidence. Our channel comparison fills this gap.

**LexLink's existing Resources**:
- `lexlink://laws/frequently-used` (static, JSON, 20-law mapping)
- `lexlink://law/{name}` (template, per-law lookup)

These expose the same data as the server-instructions table and the `lookup_law_id` tool, enabling controlled channel comparison with zero server modification.

### RQ3 — Cost Impact of Instruction Bypass

> What is the token and latency cost of instruction-bypass behavior, and how much do factorial interventions recover?

**Hypothesis**: Bypass (using eflaw_search instead of embedded ID) increases per-query cost by ≥ 1 extra LLM turn + 1 tool round-trip, measurable in tokens, latency, and dollar cost.

**Validation criteria**: Statistically significant cost difference between base condition (bypass-prone) and no_s or BCD conditions (bypass-mitigated), reported in absolute units (tokens, seconds, USD per 1M queries).

**Why this matters**: MCPGauge measures "overhead" of MCP integration but not the specific cost of instruction bypass. Our analysis quantifies the practical economic penalty of the behavior we observe — making the case concrete for MCP host developers and server designers.

**Existing data**: 72,000 trials with first-turn `latency_ms` already recorded. Reanalysis of this data provides first-turn latency estimates. New experiments will add full-workflow token counts and multi-turn latency.

**Approach**: (1) Reanalyze 72k existing trials for first-turn latency by verdict × model × condition. (2) Run a targeted sample (~2,000 trials) with full token tracking (provider API usage fields) to validate the reanalysis estimates. (3) If reanalysis and sample agree within 10%, report reanalysis numbers for statistical power; otherwise, run full-scale cost experiment.

### RQ4 — Host-Level Mitigation

> Can a custom host mechanism that prioritizes server instructions improve capability utilization without per-server prompt engineering?

**Hypothesis**: A structured-constraint host that parses server instructions and presents embedded data as a priority constraint to the LLM will achieve base φ ≥ standard host's BCD φ — meaning host-level design alone recovers what currently requires three layers of prompt engineering.

**Validation criteria**: (a) Priority host base φ > standard host base φ (paired t-test, p < 0.01). (b) Priority host base φ ≥ standard host BCD φ for ≥ 50% of models. (c) Effect holds across ≥ 3 of 5 MCP servers (generalizability).

**Why this matters**: Multiple papers propose "host-level fix" for instruction compliance but none implement and measure one. Our structured-constraint host is the first empirical test of this proposal. If validated, it provides a concrete engineering blueprint for MCP host developers.

**Implementation**: Structured-constraint approach — parse the server's `instructions` field, extract embedded lookup data into a JSON constraint object, and present it to the LLM as a separate structured input with priority framing ("Before selecting any tool, check this pre-verified data:").

---

## 3. Experiment Design

### 3.1 MCP Server Testbed (5 servers)

All 5 servers must share a common experimental structure: embedded lookup data in server instructions that enables a 1-step workflow, plus a search tool that enables a 2-step workflow. The φ metric measures how often the LLM takes the 1-step path.

#### Server 1: LexLink (Legal — existing)
- **Domain**: Korean legal information
- **Embedded data**: 20 law-name → ID mappings in instructions
- **1-step tool**: `eflaw_service(id=...)` with cached ID
- **2-step tool**: `eflaw_search(query=...)` → get ID → `eflaw_service`
- **Queries**: 5 (Q1–Q5, increasing name-matching difficulty)
- **Status**: ✅ Production-ready, 72k existing data

#### Server 2: GeoLookup (Geography — stub)
- **Domain**: City/country geographic coordinates
- **Embedded data**: 20 city → (lat, lon) mappings in instructions
- **1-step tool**: `get_weather(lat=..., lon=...)` with cached coordinates
- **2-step tool**: `geocode(city_name=...)` → get coords → `get_weather`
- **Queries**: 5 cities of varying name ambiguity (e.g., "서울" vs "Springfield")
- **Status**: To build (FastMCP stub, ~2 hours)

#### Server 3: PaperSearch (Academic — stub)
- **Domain**: Academic paper retrieval
- **Embedded data**: 20 well-known paper → DOI/ID mappings in instructions
- **1-step tool**: `get_paper(doi=...)` with cached DOI
- **2-step tool**: `search_papers(query=...)` → get DOI → `get_paper`
- **Queries**: 5 papers of varying title ambiguity (exact title vs abbreviation vs topic)
- **Status**: To build (FastMCP stub, ~2 hours)

#### Server 4: DBQuery (Database — stub)
- **Domain**: SQL database interaction
- **Embedded data**: 20 table → schema mappings in instructions (column names, types)
- **1-step tool**: `run_query(sql=...)` with known schema
- **2-step tool**: `describe_table(name=...)` → get schema → `run_query`
- **Queries**: 5 SQL queries of varying complexity
- **Status**: To build (FastMCP stub, ~2 hours)

#### Server 5: APIHub (REST API — stub)
- **Domain**: REST API endpoint documentation
- **Embedded data**: 20 endpoint → (method, path, params) mappings in instructions
- **1-step tool**: `call_api(method=..., path=..., params=...)` with cached spec
- **2-step tool**: `search_endpoints(query=...)` → get spec → `call_api`
- **Queries**: 5 API tasks of varying specificity
- **Status**: To build (FastMCP stub, ~2 hours)

All stub servers share common design patterns:
- Built with FastMCP (`mcp.server.fastmcp`)
- Expose same three channels (instructions table + search tool + service tool)
- Support condition toggling via `CONDITION` environment variable
- Return stub responses (experiment measures first tool call, not execution result)

### 3.2 Client LLMs (~27 models)

#### Existing 24 models (from extended abstract)

**Anthropic Claude (9)**:
claude-3-haiku-20240307, claude-sonnet-4-20250514, claude-opus-4-20250514, claude-opus-4-1-20250805, claude-sonnet-4-5-20250929, claude-haiku-4-5-20251001, claude-opus-4-5-20251101, claude-sonnet-4-6, claude-opus-4-6

**Google Gemini (6)**:
gemini-2.0-flash, gemini-2.5-flash, gemini-2.5-pro, gemini-3-flash-preview, gemini-3-pro-preview, gemini-3.1-pro-preview

**OpenAI GPT (9)**:
gpt-4o-mini, gpt-4.1-nano, gpt-4.1-mini, gpt-4.1, gpt-5-nano, gpt-5-mini, gpt-5, gpt-5.1, gpt-5.2

#### New models to add (~3, API availability pending)

| Model | Provider | Released | Notes |
|---|---|---|---|
| `gpt-5-turbo` | OpenAI | 2026-04 | Latest turbo variant |
| `gpt-5.4` | OpenAI | 2026-04 | Latest all-rounder, 1M context |
| `gemini-3.1-flash-lite` | Google | 2026-03 | Lightweight variant |

API access verification needed before including. Claude Mythos Preview is partner-only and likely unavailable.

### 3.3 Experimental Conditions

#### Factorial conditions (9, same as extended abstract)

| Condition | Description |
|---|---|
| **base** | Unmodified server instructions + all tools |
| **B** | base + CRITICAL directive ("DO NOT search for listed items") |
| **C** | base + few-shot example (correct vs incorrect pattern) |
| **D** | base + eflaw_search tool description modified with self-referential warning |
| **BC** | B + C combined |
| **BD** | B + D combined |
| **CD** | C + D combined |
| **BCD** | All three combined |
| **no_s** | Search tool removed; embedded table is the sole retrieval path |

#### Channel conditions (3, new for RQ2)

| Condition | Instructions table | Search tool | Lookup tool | Resource |
|---|---|---|---|---|
| **CH_instr** | ✅ Present | ✅ Present | ❌ | ❌ |
| **CH_tool** | ❌ Removed | ✅ Present | ✅ Added | ❌ |
| **CH_res** | ❌ Removed | ✅ Present | ❌ | ✅ Auto-fetched |

Each channel condition delivers the same lookup data through a different MCP primitive. `CH_instr` is equivalent to the existing `base` condition.

#### Host conditions (2, new for RQ4)

| Host | Behavior |
|---|---|
| **standard** | Instructions injected as system prompt text; tools registered via function-calling API |
| **priority** | Instructions parsed; embedded data extracted into a structured constraint block prepended to system prompt with priority framing |

### 3.4 Evaluation Metrics

| Metric | Definition | Source |
|---|---|---|
| **φ (hit ratio)** | Fraction of trials where first tool call uses the cached/embedded data directly | Verdict classification of first tool call |
| **Input tokens** | Total input tokens per query (system prompt + tools + user message) | Provider API `usage.prompt_tokens` |
| **Output tokens** | Total output tokens per query | Provider API `usage.completion_tokens` |
| **First-turn latency** | Time from API call to first response (ms) | `time.monotonic()` in harness |
| **Full-workflow latency** | Time from user query to final answer including all tool round-trips (ms) | End-to-end timer in harness |
| **Dollar cost** | Input/output tokens × provider pricing | Computed from token counts |

### 3.5 Total Experiment Scale

| Experiment | Formula | Trials | Est. Cost |
|---|---|---|---|
| **RQ1** (Multi-MCP) | 5 servers × 27 LLMs × 9 conditions × 5 queries × 10 rounds | ~60,750 | $300–600 |
| **RQ2** (Channel) | 3 channels × 27 LLMs × 5 queries × 10 rounds | ~4,050 | $30–60 |
| **RQ3** (Cost reanalysis) | Reanalysis of 72k existing trials | 0 new | $0 |
| **RQ3** (Cost sampling) | 27 LLMs × 3 conditions × 5 queries × 5 rounds | ~2,025 | $15–30 |
| **RQ4** (Host) | 2 hosts × 27 LLMs × 9 conditions × 5 queries × 10 rounds | ~24,300 | $150–300 |
| **Total** | | **~91,125 new + 72k reuse** | **$500–1,000** |

---

## 4. Host Application Design (RQ4)

### 4.1 Standard Host (Baseline)

Reimplementation of the existing `test_phase3_mcp.py` harness:
1. Spawn MCP server via `stdio_client`
2. `initialize()` → read `instructions` field
3. `list_tools()` → read tool schemas
4. Inject `instructions` as system prompt, register tools via function-calling API
5. Call LLM with user query
6. Record first tool call as verdict

### 4.2 Structured-Constraint Priority Host (Intervention)

Extended version of the standard host with an instruction-priority mechanism:

```
Step 1-3: Same as standard host

Step 4 (MODIFIED): Parse instructions
  4a. Extract embedded lookup data from instructions text
      (pattern: Markdown table, JSON block, or key-value list)
  4b. Convert extracted data into a structured JSON constraint:
      {
        "priority_data": [
          {"query_pattern": "민법", "cached_id": "001706", "tool": "eflaw_service"},
          {"query_pattern": "형법", "cached_id": "001692", "tool": "eflaw_service"},
          ...
        ],
        "instruction": "Before selecting any tool, check if the user query matches
                        any entry in priority_data. If matched, call the specified tool
                        with the cached_id directly. Only use search tools for unmatched queries."
      }
  4c. Prepend the constraint block to the system prompt BEFORE the original instructions
  4d. Register tools as usual

Step 5-6: Same as standard host
```

### 4.3 Implementation Components

| Component | Description | Effort |
|---|---|---|
| **Instruction parser** | Regex/LLM-based extraction of Markdown tables and JSON blocks from instructions text | 4–6 hours |
| **Constraint formatter** | Convert parsed data into JSON constraint object with priority framing | 2 hours |
| **Priority injector** | Prepend constraint to system prompt with appropriate formatting per provider (Anthropic/OpenAI/Gemini) | 2 hours |
| **Channel handler** | For RQ2: implement `resources/read` call and auto-inject into system prompt | 3 hours |
| **Cost tracker** | Record `usage.prompt_tokens`, `usage.completion_tokens` from API responses | 2 hours |
| **Multi-server orchestrator** | Loop over 5 servers × conditions × models with resume capability | 3 hours |

Total estimated implementation: ~18 hours (~2.5 working days)

---

## 5. Paper Structure

```
1. Introduction                                              (~1 page)
   - MCP adoption and three capability channels
   - Problem: LLMs bypass server instructions
   - Contributions (4 RQs)

2. Background and Related Work                               (~1 page)
   - MCP architecture (Host, Client, Server)
   - Three channels: Resources, Instructions, Tools
   - Prior work: MCPGauge, MCP-Bench, ManyIH, Instruction Gap
   - Positioning: what we add

3. Research Questions                                        (~0.5 page)
   - RQ1–RQ4 with hypotheses

4. Study Design                                              (~1.5 pages)
   4.1 MCP Server Testbed (5 servers)
   4.2 Client LLMs (27 models)
   4.3 Experimental Conditions (factorial + channel + host)
   4.4 Evaluation Metrics (φ + tokens + latency + cost)
   4.5 Host Application Design (standard vs priority)

5. Results                                                   (~2 pages)
   5.1 RQ1: Cross-MCP Generalizability
       - Table: φ per server × condition (heat map or grouped bar)
       - Finding: bypass generalizes / does not
   5.2 RQ2: Channel Comparison
       - Table: consumption rate per channel × LLM
       - Finding: channel ranking
   5.3 RQ3: Cost Analysis
       - Table: tokens/latency/cost per condition × model tier
       - Finding: quantified penalty of bypass
   5.4 RQ4: Host-Level Mitigation
       - Table: standard host φ vs priority host φ
       - Finding: host-level fix effectiveness

6. Discussion                                                (~0.5 page)
   - Implications for MCP protocol design
   - Implications for LLM training
   - Implications for server developers
   - Limitations

7. Conclusion                                                (~0.5 page)

References                                                   (~1 page)
```

Total: ~8 pages + references. Fits AgentSearch research paper format.

---

## 6. Timeline

### Week 1 (Apr 17–23): Infrastructure

| Day | Task | Output |
|---|---|---|
| Apr 17–18 | Finalize RQ document (this file). Review with advisors. | Confirmed plan |
| Apr 19 | Build 4 stub MCP servers (GeoLookup, PaperSearch, DBQuery, APIHub) | 4 working stub servers |
| Apr 20 | Extend harness: multi-server support, token tracking, Resource fetch, cost logger | Extended `test_phase3_mcp.py` |
| Apr 21–22 | Implement structured-constraint priority host | Priority host prototype |
| Apr 23 | Dry-run all 5 servers × 2 hosts × 3 LLMs (sanity check) | Validation that pipeline works end-to-end |

### Week 2 (Apr 24–30): Experiments

| Day | Task | Output |
|---|---|---|
| Apr 24–25 | **RQ3**: Reanalyze 72k existing trials (latency by verdict × model × condition) | Cost analysis tables |
| Apr 26–27 | **RQ1**: Run multi-MCP experiment (5 servers × 27 LLMs × 9 conditions) ~61k trials | `rq1_trials.jsonl` |
| Apr 28 | **RQ2**: Run channel comparison (3 channels × 27 LLMs) ~4k trials | `rq2_trials.jsonl` |
| Apr 29 | **RQ3**: Run cost sampling (~2k trials with full token tracking) | `rq3_cost_trials.jsonl` |
| Apr 30 | **RQ4**: Run host comparison (2 hosts × 27 LLMs × 9 conditions) ~24k trials | `rq4_trials.jsonl` |

### Week 3 (May 1–5): Analysis and Writing

| Day | Task | Output |
|---|---|---|
| May 1 | Analyze RQ1 + RQ2 results. Generate tables and figures. | Tables 1–3, Figures 1–2 |
| May 2 | Analyze RQ3 + RQ4 results. Generate cost tables and host comparison. | Tables 4–5, Figure 3 |
| May 3 | Write §1 Introduction + §2 Background + §3 RQs | Draft sections 1–3 |
| May 4 | Write §4 Study Design + §5 Results | Draft sections 4–5 |
| May 5 | Write §6 Discussion + §7 Conclusion. Complete first draft. | Full draft v1 |

### Week 4 (May 5–8): Revision and Submission

| Day | Task | Output |
|---|---|---|
| May 5 | Send draft v1 to advisors (Choi, Han) for review | Email |
| May 6 | Incorporate advisor feedback. Polish writing. | Draft v2 |
| May 7 | Final revisions. Proofread. Verify all numbers match data. Format check. | Camera-ready draft |
| May 8 | Submit before AoE | Submitted |

---

## 7. Budget

### API Costs

| Provider | Estimated trials | Input tokens/trial | Output tokens/trial | Cost/trial | Total |
|---|---|---|---|---|---|
| Anthropic (9–10 models) | ~33,000 | ~3,000 | ~100 | ~$0.010 | ~$330 |
| OpenAI (11–12 models) | ~40,000 | ~3,000 | ~100 | ~$0.005 | ~$200 |
| Google (7 models) | ~23,000 | ~3,000 | ~100 | ~$0.001 | ~$23 |
| **Total** | **~96,000** | | | | **~$553** |

Buffer (retries, errors, additional runs): +30% → **~$720**

### Infrastructure
- Compute: existing machine (no additional cost)
- Storage: ~2 GB for trial JSONL files
- LaTeX: TeX Live already installed

### Total Budget: ~$720

---

## 8. Risk Analysis

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **API access denied for new models** (gpt-5.4, gemini-3.1-flash-lite) | Medium | Low — 24 existing models sufficient | Verify API access in Week 1 dry-run; exclude unavailable models |
| **Stub servers don't reproduce bypass pattern** | Low | High — RQ1 fails | Pre-test with 2–3 LLMs before full run; adjust stub design if needed |
| **Resources auto-fetch doesn't work across all providers** | Medium | Medium — RQ2 partial | Test Resource fetch in dry-run; fall back to manual injection if needed |
| **Priority host doesn't improve φ** | Medium | High — RQ4 null result | Null result is still publishable ("host-level intervention alone is insufficient"); pivot framing to "what level of intervention is needed" |
| **72k reanalysis and sampling disagree on cost** | Low | Medium — need full re-run for RQ3 | Budget includes buffer for additional cost-tracking runs |
| **Paper exceeds 8 pages** | Medium | Low — can trim | §5 Results can use compact table format; supplementary appendix option |
| **Advisor feedback requires major revision (May 5–6)** | Medium | Medium — tight timeline | Share interim results during Week 2 to get early feedback |

---

## 9. Deliverables Checklist

### Code
- [ ] 4 stub MCP servers (FastMCP, condition-togglable)
- [ ] Extended test harness (multi-server, token tracking, Resource fetch)
- [ ] Structured-constraint priority host implementation
- [ ] Analysis scripts (per-RQ tables, figures, statistical tests)
- [ ] Cost reanalysis script (72k existing data)

### Data
- [ ] `rq1_trials.jsonl` — Multi-MCP generalizability (~61k trials)
- [ ] `rq2_trials.jsonl` — Channel comparison (~4k trials)
- [ ] `rq3_cost_trials.jsonl` — Cost sampling (~2k trials)
- [ ] `rq4_trials.jsonl` — Host comparison (~24k trials)
- [ ] Reanalysis outputs from existing 72k trials

### Paper
- [ ] Full research paper (6–8 pages + references)
- [ ] Tables: φ matrices per RQ, cost analysis tables, host comparison
- [ ] Figures: heat maps, bar charts, cost curves
- [ ] Camera-ready PDF (ACM sigconf format, XeLaTeX)

### Validation
- [ ] All RQ hypotheses tested with appropriate statistical tests
- [ ] Numbers in paper match data files (automated verification script)
- [ ] 225-trial MCP-route validation (from extended abstract) still holds
- [ ] Strict judge (exact ID match) applied consistently
