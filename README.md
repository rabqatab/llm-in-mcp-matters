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
src/                         experiment harness (run as a module: python -m src.…)
├── experiment/              runner, callers, judge, host, phases, servers, models
├── servers/                 5 stub MCP servers (LexLink/GeoLookup/PaperSearch/DBQuery/ContactBook)
├── run_experiment.py        CLI entry point (RQ1–RQ4)
├── analyze_results.py       result analysis
├── verify_*.py              offline handshake / seed-ID sanity checks
├── monitor_experiment.sh    live progress monitor
└── results/                 aggregated trial data (*.jsonl/.json/.csv; raw stdout logs git-ignored)
tests/                       real offline unit tests (pytest): judge, schema adapters, host
archive/                     superseded scripts & POC data (not on the import path; see archive/README.md)
docs/                        research design, plans, related work, reports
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

Run from the repo root so `src` resolves as a package:

```bash
python -m src.run_experiment --dry-run   # probe server handshakes, no API calls
python -m src.run_experiment --phase rq1 # run trials -> src/results/
python -m src.analyze_results            # all RQs
python -m src.analyze_results --rq rq1 --csv
uv run pytest                            # offline unit tests
```

## Relationship to LexLink

This repo was split out of the LexLink MCP server repo. LexLink remains a standalone
production MCP server; this repo contains only the research built on top of it and
depends on it as an external package (`lexlink @ git+...`).
