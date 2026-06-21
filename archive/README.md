# archive/

Superseded research scripts, kept for provenance. **Nothing here is on the import
path or run by the current pipeline** — the live harness is in [`../src/`](../src).
These are recoverable from git history too; they live here so the working tree
stays readable without losing the trail of how the study evolved.

## What's here

| File(s) | What it was | Superseded by |
|---|---|---|
| `test_phase3*.py`, `test_llm_instructions*.py`, `test_instruction_variants.py`, `test_resource_preference.py`, `test_client_methods.py` | Early single-script experiment phases (named `test_*` but **not** pytest tests — each has a `__main__` and makes live API calls) | `src/run_experiment.py` + `src/experiment/` |
| `poc_multi_mcp.py`, `stub_apihub_server.py` | Proof-of-concept multi-server runner and a 6th stub that didn't make the final 5 | `src/experiment/` + the 5 stubs in `src/servers/` |
| `analyze_factorial.py`, `analyze_f2_f3.py`, `analyze_client_methods.py`, `analyze_latency_savings.py`, `analyze_mcp_vs_paper.py` | One-off analyses for intermediate cuts of the data | `src/analyze_results.py` |
| `inspect_tool_schemas.py`, `validate_f2_f3.py`, `reclassify_existing_trials.py` | One-off utilities tied to the scripts above | — |
| `instruction_variants_results.json`, `resource_preference_raw.json`, `resource_preference_report.md` | Outputs produced by the archived scripts | — |
| `results/poc_*.jsonl` | Proof-of-concept trial data | `src/results/rq*_trials.jsonl` |

These reference the old flat `tests/` package layout (`sys.path.insert(0, "tests")`,
`tests.stub_*`), so they will not run as-is against the current `src/` layout.
