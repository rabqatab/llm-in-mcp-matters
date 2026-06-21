"""
Analysis: MCP Client Method Usage Divergence

Parses production logs and controlled test results to produce a paper-ready
table showing which MCP methods each client type actually calls.

Data sources:
  A) Production logs: logs/playmcp/*.jsonl (raw request/response pairs)
  B) Controlled test: tests/results/client_methods_raw.jsonl

Output:
  - tests/results/client_method_usage.md  — paper-ready table
  - tests/results/client_method_usage.json — raw data

Usage:
    uv run python tests/analyze_client_methods.py
"""

import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "logs" / "playmcp"
RESULTS_DIR = Path(__file__).parent / "results"
CONTROLLED_FILE = RESULTS_DIR / "client_methods_raw.jsonl"
OUTPUT_MD = RESULTS_DIR / "client_method_usage.md"
OUTPUT_JSON = RESULTS_DIR / "client_method_usage.json"

# The 6 methods that show inter-client divergence (initialize is always 100%)
TRACKED_METHODS = [
    "tools/list",
    "resources/list",
    "prompts/list",
    "resources/read",
    "prompts/get",
    "tools/call",
]


# ---------------------------------------------------------------------------
# A) Parse production logs
# ---------------------------------------------------------------------------
def parse_production_logs(log_dir: Path) -> dict:
    """
    Parse raw JSONL production logs into per-session method records.

    Returns dict with:
      sessions: {session_id: {client, methods: [str], timestamps: [str]}}
      files_processed: int
      entries_processed: int
    """
    # session_id → {client, methods, timestamps}
    sessions: dict[str, dict] = {}
    # Track pending initialize (no session_id yet) to link with next notification
    pending_init: str | None = None
    files_processed = 0
    entries_processed = 0

    for log_file in sorted(log_dir.glob("*.jsonl")):
        files_processed += 1
        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                entries_processed += 1

                # Only process request-phase entries
                if entry.get("phase") != "request":
                    continue

                data = entry.get("data")
                if not isinstance(data, dict):
                    continue

                method = data.get("method")
                if not method:
                    continue

                headers = entry.get("headers", {})
                session_id = headers.get("mcp-session-id")
                timestamp = entry.get("timestamp")

                # initialize has no session_id — store client for pairing
                if method == "initialize":
                    client_info = data.get("params", {}).get("clientInfo", {})
                    pending_init = client_info.get("name", "unknown")
                    continue

                # notifications/initialized carries the session_id
                if method == "notifications/initialized" and session_id:
                    if session_id not in sessions:
                        sessions[session_id] = {
                            "client": pending_init or "unknown",
                            "methods": ["initialize", "notifications/initialized"],
                            "timestamps": [timestamp, timestamp],
                        }
                    pending_init = None
                    continue

                # All other methods with a session_id
                if session_id:
                    if session_id not in sessions:
                        # Session started before our logs, or missed initialize
                        sessions[session_id] = {
                            "client": "unknown",
                            "methods": [],
                            "timestamps": [],
                        }
                    sessions[session_id]["methods"].append(method)
                    sessions[session_id]["timestamps"].append(timestamp)

    return {
        "sessions": sessions,
        "files_processed": files_processed,
        "entries_processed": entries_processed,
    }


# ---------------------------------------------------------------------------
# B) Parse controlled test results
# ---------------------------------------------------------------------------
def parse_controlled_results(filepath: Path) -> dict:
    """
    Parse JSONL from test_client_methods.py.

    Returns dict with:
      sessions: list of {client, methods_called, errors, ...}
    """
    sessions = []
    if not filepath.exists():
        return {"sessions": sessions}

    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                sessions.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    return {"sessions": sessions}


# ---------------------------------------------------------------------------
# Compute per-client method usage rates
# ---------------------------------------------------------------------------
def compute_usage_rates(
    sessions: dict[str, dict],
    source_label: str,
) -> dict[str, dict]:
    """
    From a session map {session_id: {client, methods}}, compute per-client
    method usage rates.

    Returns {client_name: {source, session_count, method_rates: {method: pct}, sequences: [str]}}
    """
    # Group sessions by client
    client_sessions: dict[str, list[list[str]]] = defaultdict(list)
    for sid, sdata in sessions.items():
        client = sdata.get("client", "unknown")
        methods = sdata.get("methods", [])
        client_sessions[client].append(methods)

    results = {}
    for client, all_methods_lists in sorted(client_sessions.items()):
        n = len(all_methods_lists)

        # Count how many sessions include each tracked method
        method_counts = {}
        for m in TRACKED_METHODS:
            count = sum(1 for ml in all_methods_lists if m in ml)
            method_counts[m] = count

        # Compute rates
        method_rates = {m: round(c / n * 100, 1) if n else 0 for m, c in method_counts.items()}

        # Canonical method sequences (deduplicated ordered tuples)
        seq_counts: dict[tuple, int] = defaultdict(int)
        for ml in all_methods_lists:
            # Only keep tracked methods + initialize, preserve order
            filtered = []
            seen = set()
            for m in ml:
                if m not in seen and (m in TRACKED_METHODS or m == "initialize"):
                    filtered.append(m)
                    seen.add(m)
            seq_counts[tuple(filtered)] += 1

        # Top sequences
        top_seqs = sorted(seq_counts.items(), key=lambda x: -x[1])[:3]
        sequences = [
            {"sequence": list(seq), "count": cnt, "pct": round(cnt / n * 100, 1)}
            for seq, cnt in top_seqs
        ]

        results[client] = {
            "source": source_label,
            "session_count": n,
            "method_counts": method_counts,
            "method_rates": method_rates,
            "sequences": sequences,
        }

    return results


def compute_controlled_usage_rates(sessions: list[dict]) -> dict[str, dict]:
    """Compute usage rates from controlled test JSONL records."""
    # Group by client
    client_sessions: dict[str, list[list[str]]] = defaultdict(list)
    for s in sessions:
        client = s.get("client", "unknown")
        methods = s.get("methods_called", [])
        client_sessions[client].append(methods)

    results = {}
    for client, all_methods_lists in sorted(client_sessions.items()):
        n = len(all_methods_lists)
        method_counts = {}
        for m in TRACKED_METHODS:
            count = sum(1 for ml in all_methods_lists if m in ml)
            method_counts[m] = count

        method_rates = {m: round(c / n * 100, 1) if n else 0 for m, c in method_counts.items()}

        # Canonical sequences
        seq_counts: dict[tuple, int] = defaultdict(int)
        for ml in all_methods_lists:
            filtered = []
            seen = set()
            for m in ml:
                if m not in seen and (m in TRACKED_METHODS or m == "initialize"):
                    filtered.append(m)
                    seen.add(m)
            seq_counts[tuple(filtered)] += 1

        top_seqs = sorted(seq_counts.items(), key=lambda x: -x[1])[:3]
        sequences = [
            {"sequence": list(seq), "count": cnt, "pct": round(cnt / n * 100, 1)}
            for seq, cnt in top_seqs
        ]

        # Count errors
        error_count = sum(1 for s in sessions if s.get("client") == client and s.get("errors"))

        results[client] = {
            "source": "controlled",
            "session_count": n,
            "method_counts": method_counts,
            "method_rates": method_rates,
            "sequences": sequences,
            "error_count": error_count,
        }

    return results


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------
def generate_report(
    prod_rates: dict[str, dict],
    ctrl_rates: dict[str, dict],
    prod_meta: dict,
) -> str:
    """Generate a paper-ready markdown report."""
    lines = []
    lines.append("# MCP Client Method Usage Divergence")
    lines.append("")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**Production logs:** {prod_meta['files_processed']} files, "
                 f"{prod_meta['entries_processed']} raw entries, "
                 f"{len(prod_meta.get('sessions', {}))} sessions")
    if ctrl_rates:
        total_ctrl = sum(r["session_count"] for r in ctrl_rates.values())
        lines.append(f"**Controlled test:** {len(ctrl_rates)} client types, {total_ctrl} sessions")
    lines.append("")

    # ── Table A: Production data ──
    lines.append("## A. Production Data (Real Client Behavior)")
    lines.append("")
    _append_usage_table(lines, prod_rates)
    lines.append("")

    # ── Table B: Controlled test data ──
    if ctrl_rates:
        lines.append("## B. Controlled Test (Simulated Client Behavior)")
        lines.append("")
        _append_usage_table(lines, ctrl_rates)
        lines.append("")

    # ── Combined table ──
    lines.append("## C. Combined View")
    lines.append("")
    combined = {}
    for client, data in prod_rates.items():
        combined[f"{client} (prod)"] = data
    for client, data in ctrl_rates.items():
        combined[f"{client} (test)"] = data
    _append_usage_table(lines, combined)
    lines.append("")

    # ── Canonical method sequences ──
    lines.append("## D. Canonical Method Sequences")
    lines.append("")
    lines.append("### Production")
    lines.append("")
    for client, data in sorted(prod_rates.items(), key=lambda x: -x[1]["session_count"]):
        if data["sequences"]:
            top = data["sequences"][0]
            seq_str = " → ".join(top["sequence"])
            lines.append(f"- **{client}** ({data['session_count']} sessions): "
                         f"`{seq_str}` ({top['pct']}%)")
    lines.append("")

    if ctrl_rates:
        lines.append("### Controlled Test")
        lines.append("")
        for client, data in sorted(ctrl_rates.items()):
            if data["sequences"]:
                top = data["sequences"][0]
                seq_str = " → ".join(top["sequence"])
                lines.append(f"- **{client}** ({data['session_count']} sessions): "
                             f"`{seq_str}` ({top['pct']}%)")
        lines.append("")

    # ── Key findings ──
    lines.append("## E. Key Findings")
    lines.append("")

    # Check resources/read and prompts/get zero-usage
    zero_resource_read = all(
        d["method_rates"].get("resources/read", 0) == 0
        for d in prod_rates.values()
    )
    zero_prompt_get = all(
        d["method_rates"].get("prompts/get", 0) == 0
        for d in prod_rates.values()
    )

    if zero_resource_read:
        lines.append("- **resources/read**: 0% usage across ALL production clients — "
                      "no client has ever consumed a resource via MCP protocol")
    if zero_prompt_get:
        lines.append("- **prompts/get**: 0% usage across ALL production clients — "
                      "prompts are discovered but never consumed")

    # Check discovery gap
    for client, data in prod_rates.items():
        rl = data["method_rates"].get("resources/list", 0)
        pl = data["method_rates"].get("prompts/list", 0)
        if rl == 0 and pl == 0 and data["session_count"] > 5:
            lines.append(f"- **{client}**: never calls resources/list or prompts/list "
                         f"({data['session_count']} sessions) — resources/prompts invisible")

    # Check baseline validation
    baseline = ctrl_rates.get("mcp-baseline-full")
    if baseline:
        all_100 = all(baseline["method_rates"].get(m, 0) == 100 for m in TRACKED_METHODS)
        if all_100:
            lines.append(f"- **Baseline validation**: mcp-baseline-full achieved 100% on all "
                         f"7 method types across {baseline['session_count']} sessions")
        else:
            failing = [m for m in TRACKED_METHODS if baseline["method_rates"].get(m, 0) < 100]
            lines.append(f"- **Baseline WARNING**: methods below 100%: {failing}")

    lines.append("")
    return "\n".join(lines)


def _append_usage_table(lines: list[str], rates: dict[str, dict]):
    """Append a markdown table of method usage rates."""
    header = "| Client | Sessions | " + " | ".join(TRACKED_METHODS) + " |"
    sep = "|" + "|".join(["-" * max(len(h) + 2, 5) for h in
                          ["Client", "Sessions"] + TRACKED_METHODS]) + "|"
    lines.append(header)
    lines.append(sep)

    # Sort by session count descending
    for client, data in sorted(rates.items(), key=lambda x: -x[1]["session_count"]):
        n = data["session_count"]
        cells = [f"{client}", f"{n}"]
        for m in TRACKED_METHODS:
            rate = data["method_rates"].get(m, 0)
            cells.append(f"{rate:.0f}%")
        lines.append("| " + " | ".join(cells) + " |")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print("=" * 70)
    print("MCP Client Method Usage Divergence — Analysis")
    print("=" * 70)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # ── A) Production logs ──
    print(f"\n[A] Parsing production logs from {LOG_DIR}...")
    if LOG_DIR.exists():
        prod_data = parse_production_logs(LOG_DIR)
        print(f"    Files: {prod_data['files_processed']}")
        print(f"    Raw entries: {prod_data['entries_processed']}")
        print(f"    Sessions: {len(prod_data['sessions'])}")

        prod_rates = compute_usage_rates(prod_data["sessions"], "production")
        print(f"    Unique clients: {len(prod_rates)}")
        for client, data in sorted(prod_rates.items(), key=lambda x: -x[1]["session_count"]):
            print(f"      {client:20s}: {data['session_count']:4d} sessions  "
                  f"rates={data['method_rates']}")
    else:
        print(f"    WARNING: {LOG_DIR} not found, skipping production data")
        prod_data = {"sessions": {}, "files_processed": 0, "entries_processed": 0}
        prod_rates = {}

    # ── B) Controlled test results ──
    print(f"\n[B] Parsing controlled test results from {CONTROLLED_FILE}...")
    if CONTROLLED_FILE.exists():
        ctrl_data = parse_controlled_results(CONTROLLED_FILE)
        print(f"    Sessions: {len(ctrl_data['sessions'])}")

        ctrl_rates = compute_controlled_usage_rates(ctrl_data["sessions"])
        print(f"    Client types: {len(ctrl_rates)}")
        for client, data in sorted(ctrl_rates.items()):
            errs = data.get("error_count", 0)
            err_str = f"  errors={errs}" if errs else ""
            print(f"      {client:22s}: {data['session_count']:3d} sessions  "
                  f"rates={data['method_rates']}{err_str}")
    else:
        print(f"    WARNING: {CONTROLLED_FILE} not found — run test_client_methods.py first")
        ctrl_rates = {}

    # ── Generate report ──
    print(f"\n[C] Generating report...")
    report = generate_report(prod_rates, ctrl_rates, prod_data)

    OUTPUT_MD.write_text(report, encoding="utf-8")
    print(f"    Markdown: {OUTPUT_MD}")

    # ── Save JSON ──
    output_data = {
        "generated": datetime.now().isoformat(),
        "production": {
            "files_processed": prod_data["files_processed"],
            "entries_processed": prod_data["entries_processed"],
            "session_count": len(prod_data["sessions"]),
            "clients": prod_rates,
        },
        "controlled": {
            "session_count": sum(d["session_count"] for d in ctrl_rates.values()),
            "clients": ctrl_rates,
        },
    }
    OUTPUT_JSON.write_text(
        json.dumps(output_data, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"    JSON:     {OUTPUT_JSON}")

    # ── Print report ──
    print(f"\n{'=' * 70}")
    print(report)


if __name__ == "__main__":
    main()
