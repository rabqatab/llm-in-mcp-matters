"""Unit tests for the priority-host instruction builder (src/experiment/host.py).

The priority host parses the Markdown table embedded in server instructions and
hoists it to the top as an explicit "check before searching" constraint — the
RQ4 mitigation. These tests pin the table parser (header vs separator vs row
detection) and the no-table fallback. Pure string logic, no network.
"""

import json

from src.experiment.host import (
    extract_table_from_instructions,
    build_priority_instructions,
)

INSTR_WITH_TABLE = """\
Use the embedded reference below before calling any search tool.

| Law | ID |
|-----|-----|
| 민법 | 001706 |
| 형법 | 001692 |

Anything after the table is ignored by the parser.
"""


def test_extract_returns_rows_as_dicts():
    rows = extract_table_from_instructions(INSTR_WITH_TABLE)
    assert rows == [
        {"Law": "민법", "ID": "001706"},
        {"Law": "형법", "ID": "001692"},
    ]


def test_extract_skips_separator_row():
    # The |---|---| separator must not appear as a data row.
    rows = extract_table_from_instructions(INSTR_WITH_TABLE)
    assert all(r["Law"] not in {"", "-", "---"} for r in rows)


def test_extract_returns_none_without_table():
    assert extract_table_from_instructions("No table here, just prose.") is None


def test_build_prepends_priority_block_and_keeps_original():
    out = build_priority_instructions(INSTR_WITH_TABLE)
    assert out.startswith("## PRIORITY DATA")
    assert INSTR_WITH_TABLE in out          # original preserved verbatim
    assert "001706" in out                  # embedded data surfaced in the block


def test_build_embeds_table_as_json():
    out = build_priority_instructions(INSTR_WITH_TABLE)
    rows = extract_table_from_instructions(INSTR_WITH_TABLE)
    assert json.dumps(rows, ensure_ascii=False, indent=2) in out


def test_build_falls_back_when_no_table():
    plain = "No table, nothing to hoist."
    assert build_priority_instructions(plain) == plain
