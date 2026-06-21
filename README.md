# LLM in MCP Matters

**Measuring Inefficient Capability Utilization Driven by LLMs**

Research code, experiment harness, and paper sources for our study of *instruction
bypass* in the Model Context Protocol (MCP): client LLMs systematically ignore data
embedded in MCP **server instructions** and call a **search tool** instead — even when
the embedded data makes search redundant.

- **Venue:** AgentSearch Workshop @ SIGIR 2026 (extended abstract accepted)
- **Seed testbed:** [LexLink](https://github.com/rabqatab/LexLink-ko-mcp), a Korean
  National Law Information MCP server. Pulled in as a pip dependency (`lexlink`); the
  extended-abstract study ran against the live server, while the expanded study uses
  reproducible stub servers that replicate its design.

## Core idea

Each MCP server exposes the *same* lookup data through an embedded table (1-step
workflow) **and** a search tool (2-step workflow). The hit ratio **φ** measures how
often the LLM takes the 1-step path. The `no_s` condition (search tool removed) proves
that bypass is a *preference*, not a capability limit. We extend to **5 servers × 23
LLMs** and test a host-level mitigation.

See [`docs/research-design.md`](docs/research-design.md) and
[`docs/paper-outline.md`](docs/paper-outline.md) for the full design.

## Layout

Committed to the repo:

```
tests/                       experiment harness
├── experiment/              runner, callers, judge, host, servers, models
├── stub_*_server.py         5 stub MCP servers (LexLink/GeoLookup/PaperSearch/DBQuery/ContactBook)
├── analyze_*.py             result analysis
└── results/                 trial data
docs/                        research design, plans, related work, reports
lexlink-log-analyst-workspace/   skill-evaluation workspace
```

Local working material, **git-ignored** (paper-writer skill convention — the clean
submission is committed to a venue repo by the author, not here):

```
paperwork/
├── extended-abstract/       accepted version (ACM)
├── long-form/               ACL-format expansion
├── short-research-paper/    short-paper variant
├── figures/                 figure generation (matplotlib + tikz)
├── progress/                staged-writing logs (STATUS.md, 0-validity … 5-polish)
└── private/                 sensitive raw-log analysis reports
```

## Setup

```bash
uv sync            # installs deps incl. lexlink from GitHub
cp .env.example .env   # add ANTHROPIC_API_KEY / GOOGLE_API_KEY / OPENAI_API_KEY
```

## Running the experiment

```bash
python tests/run_experiment.py        # run trials -> tests/results/
python tests/analyze_results.py        # all RQs
python tests/analyze_results.py --rq rq1 --csv
```

## Relationship to LexLink

This repo was split out of the LexLink MCP server repo. LexLink remains a standalone
production MCP server; this repo contains only the research built on top of it and
depends on it as an external package (`lexlink @ git+...`).
