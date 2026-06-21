# Related Work — Organized for Paper §2

## Overview

Related work falls into five categories. For each paper, we note: what it does, how it relates to our work, and what gap it leaves that our paper fills.

---

## Category 1: MCP Protocol & Architecture

These define the protocol our paper studies.

### [Anthropic, 2024] Model Context Protocol Specification
- **What**: Defines MCP — JSON-RPC protocol for exposing tools, resources, and prompts to LLM-based host applications
- **Key for us**: Our entire experimental framework rests on MCP's three-channel architecture (server instructions, tool schemas, Resources)
- **Cite**: `anthropic2024mcp`

### [Ehtesham et al., 2025] Survey of Agent Interoperability Protocols: MCP, ACP, A2A, ANP
- **What**: Comparative survey of four agent protocols; positions MCP as the de facto standard
- **Key for us**: Contextualizes MCP within the broader agent protocol ecosystem; motivates why MCP-specific studies matter
- **Cite**: `ehtesham2025protocols`

### [Jayanti et al., 2026] Enhancing MCP with Context-Aware Server Collaboration
- **What**: Proposes CA-MCP with a Shared Context Store accessible by all servers + LLM; reduces latency 3× on TravelPlanner benchmark
- **Key for us**: Addresses MCP's multi-server coordination problem (different from our focus on single-server instruction compliance), but shares the insight that MCP's default architecture has efficiency gaps
- **Gap**: Doesn't study instruction-bypass behavior or channel-level consumption differences
- **arXiv**: 2601.11595
- **NEW — add to bib**

### [MCP Blog, 2025] Server Instructions: Giving LLMs a User Manual
- **What**: Official MCP blog post explaining server instructions field — "the exact way that the MCP host uses server instructions is up to the implementer, so it's not always guaranteed that they will be injected into the system prompt"
- **Key for us**: Confirms the host-injection ambiguity our paper exploits experimentally; the spec says instructions are optional, and our results show this optionality leads to systematic bypass
- **Gap**: Observational, no empirical measurement of instruction compliance rates
- **URL**: blog.modelcontextprotocol.io/posts/2025-11-03-using-server-instructions/
- **NEW — add to bib**

---

## Category 2: MCP Benchmarks & Evaluation

These benchmark LLM performance in MCP contexts but measure different things than we do.

### [Song et al., 2025] MCPGauge: Help or Hurdle? Rethinking MCP-Augmented LLMs
- **What**: First comprehensive evaluation of LLM-MCP interactions across 4 dimensions: proactivity, compliance, effectiveness, overhead. 6 LLMs, 30 tool suites, ~20k calls, ~$6k
- **Key for us**: Most closely related prior work. Measures "compliance" (does LLM follow tool-use instructions?) but doesn't isolate tool-availability as the trigger, doesn't use a diagnostic condition, doesn't test factorial interventions
- **Gap**: No behavioral-vs-fundamental distinction (no diagnostic like our no_s); no channel comparison (Resources); no host-level intervention; no multi-server generalizability
- **Cite**: `mcpgauge2025`

### [Wang et al., 2025] MCP-Bench: Benchmarking Tool-Using LLM Agents via MCP
- **What**: 28 MCP servers, 250 tools, 20 LLMs. Tests tool retrieval from fuzzy instructions, multi-hop planning, cross-domain workflows
- **Key for us**: Large-scale MCP benchmark, but measures task completion (end-to-end success), not instruction adherence (first tool call verdict)
- **Gap**: Doesn't measure instruction bypass — whether the LLM used server instructions or redundantly searched
- **Cite**: `mcpbench2025`

### [Luo et al., 2025] MCP-Universe: Benchmarking LLMs with Real-World MCP Servers
- **What**: Realistic MCP benchmark with production servers
- **Key for us**: Complements MCP-Bench; same gap (task completion, not instruction compliance)
- **Cite**: `mcpuniverse2025`

### [Dong et al., 2026] ETOM: Five-Level Benchmark for Tool Orchestration in MCP
- **What**: Evaluates tool orchestration from simple single-tool to complex multi-step workflows; 5 difficulty levels
- **Key for us**: Complements our work by measuring orchestration quality; our paper measures the prior step (does the LLM even use the right channel to access data?)
- **Cite**: `dong2026etom`

### [Fei et al., 2025] MCP-Zero: Active Tool Discovery for Autonomous LLM Agents
- **What**: Studies how LLMs discover and select tools in MCP without explicit guidance
- **Key for us**: Related finding — adding tools can change LLM behavior; our R_ns result (removing search causes reversion to instructions) is consistent with MCP-Zero's observation that tool availability shapes behavior
- **Cite**: `mcpzero2025`

### [MCPAgentBench, 2025] Real-world Task Benchmark for MCP Tool Use
- **What**: 9,714 MCP servers, 20k+ tools. Dynamic sandbox with distractors. Tests tool selection and discrimination
- **Key for us**: Largest MCP benchmark by tool count; tests tool selection with distractors (similar to our search-tool-as-distractor design), but doesn't isolate instruction bypass
- **Gap**: Task completion focus, not instruction compliance
- **arXiv**: 2512.24565
- **NEW — add to bib**

---

## Category 3: Instruction Following & Hierarchy in LLMs

These study whether LLMs follow instructions — the core behavior our paper measures.

### [Wallace et al., 2024] The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions
- **What**: Proposes training LLMs to prioritize system-level instructions over user-level ones; establishes the instruction hierarchy concept
- **Key for us**: Theoretical foundation — server instructions should be "privileged" over user queries, but our results show LLMs bypass them when tool alternatives exist. The hierarchy framework helps explain WHY bypass occurs (tool schemas may be perceived as higher-privilege than instruction text)
- **Cite**: `wallace2024hierarchy`

### [Geng et al., 2026] Control Illusion: The Failure of Instruction Hierarchies in LLMs (AAAI 2026)
- **What**: Shows instruction hierarchies fail in practice — LLMs don't reliably prioritize system instructions
- **Key for us**: Directly supports our finding that server instructions are overridden. Our contribution is isolating the specific trigger (tool availability) and measuring it at scale
- **Cite**: `geng2026controlillusion`

### [Qi et al., 2025] AgentIF: Benchmarking Instruction Following in Agentic Scenarios
- **What**: Tests LLM instruction compliance specifically in agentic (tool-using) contexts
- **Key for us**: Shows instruction following degrades in agentic settings; our work quantifies this degradation specifically for MCP server instructions
- **Cite**: `agentif2025`

### [ManyIH, 2026] Many-Tier Instruction Hierarchy in LLM Agents
- **What**: Tests up to 12 levels of conflicting instructions; even frontier models achieve only ~40% accuracy. ManyIH-Bench: 853 tasks across 46 agents
- **Key for us**: Our server-instructions-vs-tool scenario is a simplified 2-tier conflict (instruction text vs tool schema). ManyIH shows that even the simplest tier conflicts are hard — our finding that 9/24 models bypass instructions in a 2-tier setting is consistent with ManyIH's ~40% accuracy on 12-tier
- **Gap**: ManyIH tests synthetic instruction conflicts; our paper tests natural conflicts arising from MCP channel design
- **arXiv**: 2604.09443
- **NEW — add to bib**

### [Tripathi et al., 2025] The Instruction Gap: LLMs Get Lost in Following Instruction
- **What**: Evaluates 13 LLMs on custom instruction compliance in RAG scenarios; reveals the "instruction gap" where models excel at general tasks but struggle with precise adherence
- **Key for us**: Same phenomenon as our "behavioral preference" — models CAN follow instructions but DON'T in certain contexts. Our contribution is isolating the MCP-specific trigger
- **Gap**: Studies RAG, not MCP; doesn't test channel or host interventions
- **arXiv**: 2601.03269
- **NEW — add to bib**

---

## Category 4: Tool Selection Bias in LLMs

These study biased tool selection — directly related to our "bypass" finding.

### [Faghih et al., 2025] Tool Preferences in Agentic LLMs Are Unreliable (EMNLP 2025)
- **What**: Shows LLMs have systematic biases in which tools they select, independent of task requirements
- **Key for us**: Our "bypass" is a specific form of tool-selection bias — preferring search tools over instruction-embedded data. Our diagnostic (no_s) goes further by proving the bias is behavioral, not capability-based
- **Cite**: `faghih2025toolpref`

### [Blankenstein et al., 2025] BiasBusters: Uncovering and Mitigating Tool Selection Bias
- **What**: Studies how to detect and mitigate tool selection biases in LLMs
- **Key for us**: Our factorial interventions (B/C/D) are mitigation strategies for tool selection bias; BiasBusters provides the theoretical framing
- **Cite**: `blankenstein2026biasbusters`

---

## Category 5: Tool-Augmented LLMs (Foundational)

### [Schick et al., 2023] Toolformer: Language Models Can Teach Themselves to Use Tools
- **What**: Foundational work on training LLMs to use tools autonomously
- **Key for us**: Establishes the premise that LLMs can use tools; our paper asks "but do they use them CORRECTLY when server instructions suggest otherwise?"
- **Cite**: `schick2024toolformer`

### [Qin et al., 2024] ToolLLM: Facilitating LLMs to Master 16000+ Real-world APIs (ICLR 2024)
- **What**: Large-scale tool-use training and evaluation with real APIs
- **Key for us**: Demonstrates that LLMs can be trained to use tools at scale; our work shows that even well-trained models bypass server instructions
- **Cite**: `qin2024toolllm`

### [Tang et al., 2025] The Few-Shot Dilemma: Over-Prompting Large Language Models
- **What**: Shows that adding too many few-shot examples can hurt performance; "over-prompting" effect
- **Key for us**: Our Finding 3 shows the same — individual B/C/D factors can backfire. Our factorial design pinpoints WHICH combinations backfire for WHICH models
- **Cite**: `fewshotdilemma2025`

---

## Our Positioning (Gap Statement)

**What exists**: MCP benchmarks measure task completion (MCP-Bench, MCPAgentBench, ETOM). MCPGauge measures LLM compliance but doesn't isolate the trigger. Instruction hierarchy work (Wallace, Geng, ManyIH) shows LLMs fail at instruction prioritization but doesn't study MCP-specific channels. Tool bias work (Faghih, Blankenstein) shows biased selection but doesn't connect to MCP architecture.

**What's missing** (our contributions):

1. **No prior work isolates tool-availability as the causal trigger for instruction bypass** — our no_s diagnostic proves 23/24 models CAN use instructions (≥99%) but DON'T when a search tool exists (9 models <15%). This behavioral-vs-fundamental distinction is novel.

2. **No prior work compares consumption across MCP's three channels** (instructions vs tools vs Resources) for the same data — our RQ2 channel comparison fills this gap.

3. **No prior work tests instruction bypass across multiple MCP servers/domains** — our 5-server generalizability study (RQ1) is the first.

4. **No prior work builds and tests a host-level mitigation mechanism** — our structured-constraint priority host (RQ4) is the first empirically measured host intervention.

---

## New BibTeX Entries to Add

```bibtex
@article{manyih2026,
  title={Many-Tier Instruction Hierarchy in LLM Agents},
  author={Kim, Juyong and Huang, Zhen Lin and Chen, Shih-Yu and Wu, Yen-Ting and Gangavarapu, Tushaar and Chen, Xiang Lisa and Van Durme, Benjamin and Yao, Yuan},
  journal={arXiv preprint arXiv:2604.09443},
  year={2026}
}

@article{instructiongap2025,
  title={The Instruction Gap: LLMs get lost in Following Instruction},
  author={Tripathi, Vishesh and others},
  journal={arXiv preprint arXiv:2601.03269},
  year={2025}
}

@article{mcpagentbench2025,
  title={MCPAgentBench: A Real-world Task Benchmark for Evaluating LLM Agent MCP Tool Use},
  author={Chen, Xingyao and others},
  journal={arXiv preprint arXiv:2512.24565},
  year={2025}
}

@article{camcp2026,
  title={Enhancing Model Context Protocol (MCP) with Context-Aware Server Collaboration},
  author={Jayanti, Meenakshi Amulya and others},
  journal={arXiv preprint arXiv:2601.11595},
  year={2026}
}

@misc{mcpblog2025instructions,
  author={{Model Context Protocol}},
  title={Server Instructions: Giving LLMs a User Manual for Your Server},
  year={2025},
  howpublished={\url{https://blog.modelcontextprotocol.io/posts/2025-11-03-using-server-instructions/}},
  note={Accessed: 2026-04-30}
}
```

---

## Summary Table

| Category | Paper | Year | What they measure | What we add |
|---|---|---|---|---|
| **MCP Bench** | MCPGauge | 2025 | Proactivity, compliance, effectiveness, overhead | Behavioral diagnostic, channel comparison, host fix |
| | MCP-Bench | 2025 | Task completion across 28 servers | Instruction bypass (not task completion) |
| | MCPAgentBench | 2025 | Tool selection with distractors | Same-data channel comparison |
| | MCP-Zero | 2025 | Active tool discovery | Tool-availability as causal trigger |
| | ETOM | 2026 | 5-level tool orchestration | Channel-level data consumption |
| **Instruction** | Instruction Hierarchy | 2024 | Privilege-based prioritization | MCP-specific trigger isolation |
| | Control Illusion | 2026 | Hierarchy failures | Factorial mitigation + host fix |
| | AgentIF | 2025 | Agentic instruction following | MCP instruction adherence at scale |
| | ManyIH | 2026 | 12-tier conflicts (~40% accuracy) | 2-tier MCP-natural conflict |
| | Instruction Gap | 2025 | Enterprise instruction compliance | MCP channel-level analysis |
| **Tool Bias** | Tool Preferences | 2025 | Unreliable tool selection | Behavioral-vs-fundamental diagnostic |
| | BiasBusters | 2025 | Bias detection + mitigation | Factorial 2³ mitigation design |
| **Foundation** | Toolformer | 2023 | LLMs learning to use tools | Do they use tools CORRECTLY? |
| | ToolLLM | 2024 | 16k+ APIs at scale | Server instructions bypassed at scale |
