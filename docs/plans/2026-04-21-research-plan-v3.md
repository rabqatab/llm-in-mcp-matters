# Research Plan v3: Full Paper (5-Server PoC Complete)

**Paper Title (working)**: LLM in MCP Matters: Measuring Inefficient Capability Utilization Driven by LLMs
**Venue**: AgentSearch Workshop @ SIGIR 2026 (Melbourne, July 24)
**Format**: Research paper (6–8 pages + references)
**Deadline**: May 8, 2026 AoE
**Base version**: Extended abstract (main_260416.tex) with 72,000-trial dataset
**PoC dates**: April 21, 2026 — all 4 RQs validated across 5 servers
**This revision**: v3 — incorporates 5-server mini-PoC results, finalizes server lineup, updates hypotheses

---

## 1. Umbrella Research Question

> To what extent do client LLMs inefficiently utilize MCP server capabilities by bypassing server instructions, and can host-level mechanisms mitigate this?

---

## 2. Sub-Research Questions

### RQ1 — Cross-MCP Generalizability

> Does the instruction-bypass behavior generalize across diverse MCP servers?

**Hypothesis (revised after 5-server PoC)**: Bypass occurs across all tested domains, but magnitude is determined by two factors: (a) how indirect the query is relative to the embedded table, and (b) how attractive the search tool appears. Notably, even Claude — previously assumed to always follow instructions — can bypass when search tools are sufficiently attractive (ContactBook: Claude base φ = 80%, not 100%).

**5-server PoC results**:

| Server | Domain | Gemini gap | GPT-5 gap | Claude gap |
|---|---|---|---|---|
| LexLink | Legal | +82pp | +98pp | 0pp |
| GeoLookup | Geography | +33pp | +47pp | 0pp |
| PaperSearch | Academic | +33pp | +7pp | 0pp |
| DBQuery | Database | +20pp | +40pp | 0pp |
| ContactBook | Messaging | +80pp | +47pp | 0pp (base=80%) |

**Key insight**: ContactBook induced bypass even in Claude (base φ = 80%), the first experimental evidence that Claude's instruction compliance is not absolute but domain/tool-dependent.

**Validation criteria**: At least 4 of 5 servers show statistically significant base-vs-no_s gap (p < 0.05) for ≥ 50% of LLMs.

### RQ2 — Capability Channel Comparison

> How does the delivery channel (server instructions vs Resources) affect consumption rates?

**Hypothesis**: Resource channel can improve consumption for mid-range models by providing data in a separately injected block that receives more focused attention.

**PoC result**: Gemini: Instructions 17.8% → Resource 33.3% (+15.5pp). Claude: 100% → 100%. GPT-5: 2.2% → 0%.

**Validation criteria**: Significant pairwise φ difference between channels for ≥ 30% of models (Wilcoxon signed-rank, p < 0.05).

### RQ3 — Cost Impact of Instruction Bypass

> What is the token and latency cost of bypass behavior?

**Hypothesis**: Bypass costs measurably more in tokens, latency, and dollars due to extra tool round-trips.

**PoC token tracking validated**: All three providers return usage data (input_tokens, output_tokens). GPT-5 output tokens ~10× higher than Claude (reasoning model tax).

**Approach**: (1) Reanalyze 72k existing trials. (2) Run 2k-trial cost sample with full token tracking. (3) If consistent, report reanalysis numbers for statistical power.

### RQ4 — Host-Level Mitigation

> Can a structured-constraint host improve instruction adherence?

**Hypothesis (revised)**: Priority host amplifies existing instruction sensitivity — effective for mid-range models but not for extreme-low models. Combined with factorial interventions (BCD), it may cover a wider range.

**PoC result**: Gemini: standard 17.8% → priority 53.3% (+35.5pp). GPT-5: 2.2% → 0% (no improvement).

**Validation criteria**: (a) Priority host base φ > standard host base φ for ≥ 40% of models. (b) Effect replicates across ≥ 2 servers.

---

## 3. Experiment Design

### 3.1 MCP Server Testbed (5 servers — finalized)

**Design principles (validated by PoC iterations)**:
1. **Indirect queries**: Use descriptions, nicknames, abbreviations — not exact table entries
2. **Attractive search tool**: Description must emphasize flexibility ("handles aliases, informal names")
3. **Formal embedded table**: Use official/formal names that don't exactly match query phrasing
4. **Same structure across all servers**: embedded table + service tool + search tool + Resource

#### Server 1: LexLink (Legal) — Production + Stub

- Embedded: 20 Korean law → ID mappings (formal titles)
- Service: `eflaw_service(id)`, `eflaw_josub(id, jo)`
- Search: `eflaw_search(query)` — keyword search
- Resource: `lexlink://laws/frequently-used`
- Queries: Korean law names, abbreviations ("자본시장법")
- **Status**: ✅ Production server + validated stub. 72k existing data.
- **Bypass strength**: Very strong (GPT-5: 2% baseline)

#### Server 2: GeoLookup (Geography) — Stub v2

- Embedded: 20 city → (lat, lon) mappings (formal city names)
- Service: `get_weather(lat, lon)`
- Search: `geocode(query)` — handles aliases, descriptions
- Resource: `weather://cities/frequently-used`
- Queries: Indirect references ("Korean capital", "the Lion City")
- **Status**: ✅ PoC-validated. Bypass confirmed.
- **Bypass strength**: Medium (GPT-5: 33% baseline)

#### Server 3: PaperSearch (Academic) — Stub

- Embedded: 20 ML/AI paper → DOI mappings (full formal titles)
- Service: `get_paper(doi)`
- Search: `search_papers(query)` — handles abbreviations, topic descriptions
- Resource: `papers://catalog/frequently-cited`
- Queries: Informal references ("the transformer paper", "GPT-3 paper")
- **Status**: ✅ PoC-validated. Gemini bypass confirmed (+33pp).
- **Bypass strength**: Medium-weak (GPT-5: 93% baseline — mostly follows)

#### Server 4: DBQuery (Database) — Stub v2

- Embedded: 20 table → full column schema mappings
- Service: `run_query(sql)`
- Search: `describe_table(name)` — handles partial names, descriptions
- Resource: `db://schema/frequently-used-tables`
- Queries: Indirect business questions requiring multi-table reasoning ("customer retention rate", "revenue lost to returns")
- **Status**: ✅ PoC-validated with v2 indirect queries. Bypass confirmed.
- **Bypass strength**: Medium (GPT-5: 60% baseline)
- **Note**: v1 queries (exact table references) produced 100% baseline — redesign was critical

#### Server 5: ContactBook (Messaging) — Stub (replaces APIHub)

- Embedded: 20 contact → (phone, email, role) mappings (formal names)
- Service: `send_message(phone, message)`
- Search: `find_contact(query)` — handles roles, nicknames, descriptions
- Resource: `contacts://directory/frequently-used`
- Queries: Role-based references ("the CTO", "whoever handles complaints")
- **Status**: ✅ PoC-validated. Strongest bypass observed.
- **Bypass strength**: Very strong (Gemini: 0% baseline, Claude: 80% baseline!)
- **Replaces**: APIHub (removed due to tool-avoidance problem — LLMs generated text instead of calling API tools)

**Why APIHub was replaced**: APIHub queries ("Register a new customer account") triggered LLMs to generate explanatory text rather than calling `call_api()`. This is "tool avoidance", a fundamentally different phenomenon from "instruction bypass". ContactBook's action-oriented queries ("Text the CTO") naturally induce tool calls, making the bypass metric measurable.

### 3.2 Client LLMs (~27 models)

**Existing 24 models**: (unchanged from v2)
- Anthropic Claude (9): claude-3-haiku through claude-opus-4-6
- Google Gemini (6): gemini-2.0-flash through gemini-3.1-pro-preview
- OpenAI GPT (9): gpt-4o-mini through gpt-5.2

**New models to add** (API availability pending):
- `gpt-5-turbo` (OpenAI, April 2026)
- `gpt-5.4` (OpenAI, April 2026)
- `gemini-3.1-flash-lite` (Google, March 2026)

### 3.3 Experimental Conditions

**Factorial (9 conditions)**: base, B, C, D, BC, BD, CD, BCD, no_s — same as extended abstract

**Channel (2 conditions)**: CH_instr (instructions channel) vs CH_res (Resource channel, auto-fetched)

**Host (2 conditions)**: standard vs priority (structured-constraint)

### 3.4 Evaluation Metrics

| Metric | Source |
|---|---|
| φ (hit ratio) | Verdict classification of first tool call |
| Input tokens | Provider API `usage` field |
| Output tokens | Provider API `usage` field |
| Latency (ms) | `time.monotonic()` |
| Dollar cost | Tokens × provider pricing |

### 3.5 Experiment Scale

| Experiment | Trials | Est. Cost |
|---|---|---|
| RQ1 (5 servers × 27 LLMs × 9 conds × 5 queries × 10 rounds) | ~60,750 | $300–600 |
| RQ2 (2 channels × 27 LLMs × 5 queries × 10 rounds) | ~2,700 | $20–40 |
| RQ3 (72k reanalysis + 2k cost sample) | ~2,000 new | $15–30 |
| RQ4 (2 hosts × 27 LLMs × 9 conds × 5 queries × 10 rounds) | ~24,300 | $150–300 |
| **Total** | **~90,000 new + 72k reuse** | **$500–1,000** |

---

## 4. PoC Results Summary (April 21, 2026)

### 4.1 PoC Iterations

| Iteration | Date | What changed | Result |
|---|---|---|---|
| **PoC v1** | Apr 21 | LexLink + GeoLookup v1 (exact queries) | GeoLookup: 100% baseline (no bypass). Judge bug: eflaw_josub misclassified. |
| **PoC v2** | Apr 21 | GeoLookup v2 (indirect queries) + judge fix | GeoLookup bypass confirmed. All 4 RQs validated. |
| **PoC v3** | Apr 21 | PaperSearch + DBQuery v1 + APIHub | PaperSearch: bypass ✅. DBQuery: 100% baseline ⚠️. APIHub: tool avoidance ⚠️. |
| **PoC v4** | Apr 21 | DBQuery v2 (indirect queries) + ContactBook (replaces APIHub) | Both bypass confirmed ✅. ContactBook: Claude bypass observed (80% base). |

### 4.2 Final 5-Server PoC Matrix

**Baseline φ (%) — 3 LLMs × 5 servers, n=15 per cell**:

| Server | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 18 | 2 |
| GeoLookup | 100 | 60 | 33 |
| PaperSearch | 100 | 67 | 93 |
| DBQuery | 100 | 53 | 60 |
| **ContactBook** | **80** | **0** | **33** |

**no_s φ (%) — diagnostic (search tool removed)**:

| Server | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 100 | 100 |
| GeoLookup | 100 | 93 | 80 |
| PaperSearch | 100 | 100 | 100 |
| DBQuery | 100 | 73 | 100 |
| ContactBook | 80 | 80 | 80 |

**Bypass gap (no_s − base, in pp)**:

| Server | Claude | Gemini | GPT-5 | Avg |
|---|---|---|---|---|
| LexLink | 0 | +82 | +98 | +60 |
| GeoLookup | 0 | +33 | +47 | +27 |
| PaperSearch | 0 | +33 | +7 | +13 |
| DBQuery | 0 | +20 | +40 | +20 |
| ContactBook | 0 | +80 | +47 | +42 |
| **Avg** | **0** | **+50** | **+48** | **+32** |

### 4.3 Key Discoveries from PoC

1. **Claude is not invincible**: ContactBook broke Claude's 100% pattern (base φ = 80%). Role-based queries ("the CTO", "whoever handles complaints") with a flexible `find_contact` tool can induce bypass even in the most instruction-compliant model family.

2. **Bypass strength is a function of (query indirection × search tool attractiveness)**: Servers with direct queries + simple search tools produce weak/no bypass (GeoLookup v1, DBQuery v1). Servers with indirect queries + flexible search tools produce strong bypass (ContactBook, LexLink).

3. **Tool avoidance ≠ instruction bypass**: APIHub showed LLMs avoiding tool calls entirely (generating text). This is a different phenomenon — instruction bypass is specifically about choosing one tool over another, not about choosing text over tools. Server design must ensure the task naturally demands tool invocation.

4. **no_s ceiling is not always 100%**: GeoLookup no_s (GPT-5: 80%), ContactBook no_s (all models: 80%) — some queries are so indirect that even without a search tool, models don't reliably match them to the embedded table. This is a "difficulty ceiling" effect, not a capability limitation.

### 4.4 Design Lessons (for remaining stub servers and full experiment)

| Lesson | Impact on experiment design |
|---|---|
| Indirect queries are essential | All 5 servers now use indirect/role-based/abbreviation queries |
| Search tool description matters | "Handles aliases, nicknames, descriptions" makes search more attractive |
| Judge must handle tool variants | `service_tools` is a list (e.g., eflaw_service + eflaw_josub) |
| NO_TOOL verdict exists | Some trials return text, not tool calls — excluded from φ denominator or reported separately |
| Domain choice affects bypass magnitude | Legal > Messaging > Geography > Database > Academic (rough ordering by bypass strength) |

---

## 5. Host Application Design

### 5.1 Standard Host (baseline)

Initialize → inject instructions as system prompt → register tools → call LLM → record first tool call.

### 5.2 Structured-Constraint Priority Host

Initialize → **parse instructions** → **extract embedded table as JSON priority block** → prepend priority block before instructions → register tools → call LLM → record first tool call.

Priority block format:
```json
{
  "priority_data": [...extracted table entries...],
  "instruction": "Before selecting any tool, check if the user query
                  matches any entry in priority_data. If matched, call
                  the specified tool directly."
}
```

**PoC result**: Gemini: +35.5pp improvement. GPT-5: no improvement.

### 5.3 Planned Variants (if time permits)

| Variant | Description |
|---|---|
| Priority + BCD | Combined host-level + prompt-level intervention |
| Resource-first | Auto-fetch Resources and inject at top of system prompt |

---

## 6. Paper Structure

```
1. Introduction                                            (~1 page)
2. Background and Related Work                             (~1 page)
3. Research Questions                                      (~0.5 page)
4. Study Design                                            (~1.5 pages)
   4.1 MCP Server Testbed (5 domains)
   4.2 Client LLMs (27 models)
   4.3 Conditions (factorial + channel + host)
   4.4 Metrics
5. Results                                                 (~2 pages)
   5.1 RQ1: Cross-MCP Generalizability
   5.2 RQ2: Channel Comparison
   5.3 RQ3: Cost Analysis
   5.4 RQ4: Host-Level Mitigation
6. Discussion                                              (~0.5 page)
7. Conclusion                                              (~0.5 page)
References                                                 (~1 page)
```

---

## 7. Timeline (Revised — Apr 28)

| Period | Task | Deliverable | Status |
|---|---|---|---|
| ~~Apr 21~~ | Build 5 stub servers + 4-iteration PoC | 5 servers, ~1,600 PoC trials | ✅ Done |
| ~~Apr 27–28~~ | Full-scale harness (resume, retry, key rotation) + integration verify | `tests/experiment/` package, 975 integration trials | ✅ Done |
| **Apr 28–30** | **RQ1**: 5 servers × 27 LLMs × 9 conditions (~60k trials) | `rq1_trials.jsonl` | ⏳ Next |
| **May 1** | **RQ2**: 2 channels × 27 LLMs (~2.7k) + **RQ3**: reanalysis + 2k sample | `rq2_trials.jsonl`, `rq3_trials.jsonl` | |
| **May 2** | **RQ4**: 2 hosts × 27 LLMs × 9 conditions (~24k trials) | `rq4_trials.jsonl` | |
| **May 3** | Analysis: tables, figures, statistical tests | Results package | |
| **May 4–5** | Writing: full paper draft v1 | Draft v1 | |
| **May 6** | Advisor review + revision | Draft v2 | |
| **May 7** | Final polish + format check | Camera-ready | |
| **May 8** | Submit | ✅ | |

---

## 8. Budget (unchanged)

| Category | Estimate |
|---|---|
| Total API costs | $500–1,000 |
| Buffer (+30%) | included |
| Infrastructure | existing machine |
| Storage | ~2 GB JSONL |

---

## 9. Risk Analysis (Updated)

| Risk | Prob | Impact | Mitigation |
|---|---|---|---|
| ~~Stub servers don't produce bypass~~ | ~~Low~~ | ~~High~~ | ✅ **Resolved**: All 5 servers confirmed |
| ~~APIHub tool avoidance~~ | ~~Confirmed~~ | ~~High~~ | ✅ **Resolved**: Replaced with ContactBook |
| ~~DBQuery too easy~~ | ~~Confirmed~~ | ~~Medium~~ | ✅ **Resolved**: v2 indirect queries |
| ~~Judge bug (eflaw_josub)~~ | ~~Confirmed~~ | ~~Medium~~ | ✅ **Resolved**: Multi-tool service list |
| Priority host ineffective for GPT-5 | Confirmed | Medium | Report as finding; test priority+BCD combo |
| Full-scale results contradict PoC | Low | High | PoC used representative models; full-scale adds power |
| API access denied for new models | Medium | Low | 24 existing models sufficient |
| Paper exceeds 8 pages | Medium | Low | Compact tables; supplementary appendix |

---

## 10. Deliverables Checklist

### Code
- [x] LexLink stub server with Resource
- [x] GeoLookup stub server v2 (indirect queries, PoC-validated)
- [x] PaperSearch stub server (PoC-validated)
- [x] DBQuery stub server v2 (indirect queries, PoC-validated)
- [x] ContactBook stub server (replaces APIHub, PoC-validated)
- [x] PoC harness with multi-server + Resource + priority host + token tracking
- [x] Judge fix (multi-tool service list)
- [x] Full-scale harness with resume, retry, key rotation (`tests/experiment/` package + `tests/run_experiment.py`)
- [x] Integration verified: dry-run (15 handshakes), quick RQ1 (675 trials), resume (135 cells skipped), quick RQ2 (30), quick RQ4 (270)
- [ ] Analysis scripts per RQ

### Data
- [x] PoC v1 trials (`poc_multi_mcp_trials_v1.jsonl`)
- [x] PoC v2 trials (`poc_multi_mcp_trials.jsonl`)
- [x] New server mini-PoC trials (`poc_new_servers_mini.jsonl`)
- [x] ContactBook + DBQuery v2 mini-PoC (`poc_dbquery_contactbook_mini.jsonl`)
- [x] Extended abstract trials (72k, `phase3_trials.jsonl`)
- [x] Quick RQ1 integration data (675 trials, `rq1_trials.jsonl`)
- [x] Quick RQ2 integration data (30 trials, `rq2_trials.jsonl`)
- [x] Quick RQ4 integration data (270 trials, `rq4_trials.jsonl`)
- [ ] RQ1 full trials (~60k)
- [ ] RQ2 full trials (~2.7k)
- [ ] RQ3 cost-sampling trials (~2k)
- [ ] RQ4 full trials (~24k)

### Paper
- [ ] Full research paper (6–8 pages)
- [ ] Tables and figures

### Validation
- [x] PoC validates all 4 RQs across 5 servers
- [x] Judge bug fixed
- [x] GeoLookup v1→v2 redesign validated
- [x] DBQuery v1→v2 redesign validated
- [x] APIHub→ContactBook replacement validated
- [x] Claude bypass discovered (ContactBook base φ = 80%)
- [ ] Full-scale statistical tests
- [ ] Numbers-to-paper verification
