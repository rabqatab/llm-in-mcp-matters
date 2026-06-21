#!/bin/bash
# Quick experiment progress monitor
# Usage: bash tests/monitor_experiment.sh

echo "=== Experiment Status ==="
echo ""

# Process check
if ps aux | grep "run_experiment" | grep -v grep > /dev/null; then
    PID=$(ps aux | grep "run_experiment" | grep -v grep | head -1 | awk '{print $2}')
    echo "🟢 Running (PID: $PID)"
else
    echo "🔴 Not running"
fi
echo ""

# Trial counts per phase
echo "=== Trial Counts ==="
for f in tests/results/rq{1,2,3,4}_trials.jsonl; do
    if [ -f "$f" ]; then
        count=$(wc -l < "$f")
        name=$(basename "$f" .jsonl)
        echo "  $name: $count trials"
    fi
done
echo ""

# Latest trial
echo "=== Latest Trial ==="
for f in tests/results/rq{1,2,3,4}_trials.jsonl; do
    if [ -f "$f" ]; then
        tail -1 "$f" | python3 -c "
import json, sys
r = json.loads(sys.stdin.read())
print(f'  {r[\"server\"]}/{r[\"model_id\"]}/{r[\"condition\"]} → {r[\"verdict\"]} ({r[\"latency_ms\"]:.0f}ms)')
" 2>/dev/null
    fi
done
echo ""

# Per-server breakdown (RQ1 only)
if [ -f tests/results/rq1_trials.jsonl ]; then
    echo "=== RQ1 Per-Server ==="
    python3 -c "
import json
from collections import Counter
counts = Counter()
with open('tests/results/rq1_trials.jsonl') as f:
    for line in f:
        r = json.loads(line)
        counts[r['server']] += 1
total = sum(counts.values())
target = 60750
for s in ['lexlink','geolookup','papersearch','dbquery','contactbook']:
    c = counts.get(s, 0)
    print(f'  {s:<14} {c:>6} / 12150')
print(f'  {\"TOTAL\":<14} {total:>6} / {target}  ({100*total/target:.1f}%)')
" 2>/dev/null
fi

# Errors check
echo ""
echo "=== Error Count ==="
for f in tests/results/rq{1,2,3,4}_trials.jsonl; do
    if [ -f "$f" ]; then
        errors=$(grep -c '"verdict":"ERROR"' "$f" 2>/dev/null || echo 0)
        name=$(basename "$f" .jsonl)
        echo "  $name: $errors errors"
    fi
done
