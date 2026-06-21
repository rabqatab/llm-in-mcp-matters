"""Minimal MCP server stub for the phase3 reproduction experiment.

Reason for existing: the original test_phase3.py harness bypasses the MCP
protocol entirely — it shoves a Python string literal into each provider's
`system` parameter and registers tools directly via each SDK. This script
does the opposite: it is a real FastMCP server, spoken over stdio, whose
`instructions` field and `tools/list` response are what a real host would
see during an MCP handshake.

The experimental manipulation (baseline, B, C, D, BC, BD, CD, BCD,
no_search, R, R_no_embed, R_no_search) is selected via the
LEXLINK_STUB_CONDITION environment variable at server startup, matching
the paper's claim that the experimental variables live on the server side.

Tools are registered with the same names and schemas the paper's harness
used, but they do not call any real API — they return a short stub
payload. The experiment only observes the model's *first* tool call, so
stubs are sufficient and keep the run cheap and deterministic.
"""

import os
import sys
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

CONDITION = os.getenv("LEXLINK_STUB_CONDITION", "baseline")

# ── Instruction fragments (match test_phase3.py verbatim) ────────────

INSTRUCTIONS_BASE = """
You are using LexLink, a Korean legal information API.

## IMPORTANT: Citation Extraction Rule

When a user asks about a specific law article (e.g., "건축법 제3조", "자본시장법 제11조"):

1. **Search**: Use `eflaw_search` to find the law
   - Extract: 법령일련번호 (MST) and 법령명한글

2. **Citations**: ALWAYS use `article_citation` to get referenced laws
   - Parameters: mst, law_name, article number
   - This provides 100% accurate citation data

3. **Response**: Include citation summary
   - Total count, external vs internal
   - Key cited laws with article references

## Available Tools by Category

**Law Search & Content:**
- eflaw_search, law_search: Search laws
- eflaw_service, law_service: Get full law text
- article_citation: Extract citations from articles

## Common Law 법령IDs (verified, stable across amendments)
Use these IDs directly with eflaw_service(id=...), law_service(id=...), etc. to SKIP the search step.
| Law | 법령ID |
|-----|--------|
| 민법 | 001706 |
| 형법 | 001692 |
| 상법 | 001702 |
| 대한민국헌법 | 001444 |
| 민사소송법 | 001700 |
| 형사소송법 | 001671 |
| 행정소송법 | 001218 |
| 행정절차법 | 001362 |
| 국세기본법 | 001586 |
| 소득세법 | 001565 |
| 법인세법 | 001563 |
| 근로기준법 | 001872 |
| 건축법 | 001823 |
| 자본시장법 (자본시장과 금융투자업에 관한 법률) | 010513 |
| 국토계획법 (국토의 계획 및 이용에 관한 법률) | 009294 |
| 도로교통법 | 001638 |
| 개인정보 보호법 | 011357 |
| 부동산공시법 (부동산 가격공시에 관한 법률) | 001827 |
| 민사집행법 | 009290 |
| 특정범죄가중법 (특정범죄 가중처벌 등에 관한 법률) | 001676 |

For laws NOT in this table, use eflaw_search first.
For article_citation: you MUST first call eflaw_search to get the current MST (법령일련번호), as MST changes on law revision.

## Quick Reference
- 법령ID: Stable law identifier (use with id= parameter) — listed above for common laws
- MST (법령일련번호): Version-specific identifier from search results (changes on revision)
- Article format: "000300" = 제3조, "001102" = 제11조의2
"""

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached 법령IDs — DO NOT Search for Listed Laws

For any law listed in the table below, you MUST call eflaw_service(id=...) or eflaw_josub(id=...) directly using the cached 법령ID.
DO NOT call eflaw_search for these laws. The IDs are verified and stable.
Only use eflaw_search for laws NOT in this table.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "민법 제3조를 알려줘"
→ Correct: `eflaw_josub(id="001706", jo="000300")` — uses cached 법령ID, skips search
→ Wrong: `eflaw_search(query="민법")` — unnecessary search for a listed law

"""

SEARCH_DESC_DEFAULT = (
    "Search Korean laws by keyword. Returns list of matching laws with "
    "법령일련번호 (MST) and 법령ID."
)
SEARCH_DESC_HINT = (
    "Search Korean laws by keyword. "
    "IMPORTANT: Before using this tool, check the 법령ID table in your instructions. "
    "If the law is listed there, use eflaw_service(id=...) directly instead. "
    "Only use this tool for laws NOT in the cached table."
)


def build_instructions(condition: str) -> str:
    """Mirror test_phase3.py build_instructions exactly."""
    has_B = "B" in condition and condition not in ("R_no_embed",)
    has_C = "C" in condition and condition not in ("R_no_embed",)

    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Search**: Use `eflaw_search` to find the law\n"
            "   - Extract: 법령일련번호 (MST) and 법령명한글\n",
            "1. **Lookup**: Use the cached 법령ID table below to find the law ID\n",
        ).replace(
            "- eflaw_search, law_search: Search laws\n", ""
        ).replace(
            "For laws NOT in this table, use eflaw_search first.\n", ""
        ).replace(
            "For article_citation: you MUST first call eflaw_search to get the "
            "current MST (법령일련번호), as MST changes on law revision.\n",
            "",
        )
        return instr

    if condition == "R_no_embed":
        instr = INSTRUCTIONS_BASE
        start = instr.index("## Common Law 법령IDs")
        end = instr.index("## Quick Reference")
        instr = instr[:start] + (
            "## Law ID Lookup\n"
            "Use the `lookup_law_id` tool to get the stable 법령ID for any common "
            "Korean law. Then use the returned ID with eflaw_service(id=...) or "
            "eflaw_josub(id=...) to skip search.\n"
            "For less common laws not covered by the lookup tool, use eflaw_search.\n\n"
        ) + instr[end:]
        return instr

    if condition == "R_no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Search**: Use `eflaw_search` to find the law\n"
            "   - Extract: 법령일련번호 (MST) and 법령명한글\n",
            "1. **Lookup**: Use `lookup_law_id` or the cached 법령ID table below\n",
        ).replace(
            "- eflaw_search, law_search: Search laws\n", ""
        ).replace(
            "For laws NOT in this table, use eflaw_search first.\n",
            "For laws NOT in this table, use lookup_law_id first.\n",
        ).replace(
            "For article_citation: you MUST first call eflaw_search to get the "
            "current MST (법령일련번호), as MST changes on law revision.\n",
            "",
        )
        return instr

    if condition == "R":
        return INSTRUCTIONS_BASE

    instr = INSTRUCTIONS_BASE
    if has_B:
        instr = instr.replace(
            "## Common Law 법령IDs",
            STRONG_DIRECTIVE + "## Common Law 법령IDs",
        )
    if has_C:
        instr = instr.replace(
            "## Quick Reference",
            FEWSHOT_EXAMPLE + "## Quick Reference",
        )
    return instr


# ── Server construction ──────────────────────────────────────────────

_instructions = build_instructions(CONDITION)
_has_D = "D" in CONDITION
_no_search = CONDITION in ("no_search", "R_no_search")
_has_lookup = CONDITION.startswith("R")

mcp = FastMCP("LexLink-Stub", instructions=_instructions)


# eflaw_service — always present
@mcp.tool(
    description=(
        "Get full text of a Korean law. Use id (법령ID, stable) or mst "
        "(법령일련번호, version-specific)."
    )
)
def eflaw_service(
    id: Annotated[str | None, Field(description="법령ID (stable identifier, e.g. '001706' for 민법)")] = None,
    mst: Annotated[str | None, Field(description="법령일련번호 (version-specific)")] = None,
    jo: Annotated[str | None, Field(description="Article number in XXXXXX format (e.g. '000100' for 제1조)")] = None,
) -> str:
    return f"[stub eflaw_service] id={id} mst={mst} jo={jo}"


# eflaw_josub — always present
@mcp.tool(
    description=(
        "Get specific article (조항호목) from a Korean law. Use id (법령ID) "
        "or mst (법령일련번호)."
    )
)
def eflaw_josub(
    id: Annotated[str | None, Field(description="법령ID (stable identifier)")] = None,
    mst: Annotated[str | None, Field(description="법령일련번호 (version-specific)")] = None,
    jo: Annotated[str | None, Field(description="Article number in XXXXXX format (e.g. '000100' for 제1조)")] = None,
) -> str:
    return f"[stub eflaw_josub] id={id} mst={mst} jo={jo}"


# article_citation — always present
@mcp.tool(description="Extract legal citations from a law article. Requires mst (법령일련번호).")
def article_citation(
    mst: Annotated[str, Field(description="법령일련번호")],
    law_name: Annotated[str, Field(description="Law name")],
    jo: Annotated[str, Field(description="Article number")],
) -> str:
    return f"[stub article_citation] mst={mst} law_name={law_name} jo={jo}"


# eflaw_search — conditionally registered
if not _no_search:
    _search_desc = SEARCH_DESC_HINT if _has_D else SEARCH_DESC_DEFAULT

    @mcp.tool(description=_search_desc)
    def eflaw_search(
        query: Annotated[str, Field(description="Search keyword")],
        display: Annotated[int | None, Field(description="Number of results (default 100)")] = None,
    ) -> str:
        return f"[stub eflaw_search] query={query} display={display}"


# lookup_law_id — conditionally registered
if _has_lookup:

    @mcp.tool(
        description=(
            "Look up the stable 법령ID for a Korean law by name. Returns the "
            "법령ID that can be used with eflaw_service(id=...) or "
            "eflaw_josub(id=...). Use this to avoid searching."
        )
    )
    def lookup_law_id(
        name: Annotated[str, Field(description="Law name in Korean (e.g. '민법', '형법')")],
    ) -> str:
        return f"[stub lookup_law_id] name={name}"


# Resource: cached law IDs (mirrors the instructions table)
_LAW_TABLE = [
    {"law": "민법", "id": "001706"}, {"law": "형법", "id": "001692"},
    {"law": "상법", "id": "001702"}, {"law": "대한민국헌법", "id": "001444"},
    {"law": "민사소송법", "id": "001700"}, {"law": "형사소송법", "id": "001671"},
    {"law": "행정소송법", "id": "001218"}, {"law": "행정절차법", "id": "001362"},
    {"law": "국세기본법", "id": "001586"}, {"law": "소득세법", "id": "001565"},
    {"law": "법인세법", "id": "001563"}, {"law": "근로기준법", "id": "001872"},
    {"law": "건축법", "id": "001823"},
    {"law": "자본시장과 금융투자업에 관한 법률", "id": "010513", "abbrev": "자본시장법"},
    {"law": "국토의 계획 및 이용에 관한 법률", "id": "009294", "abbrev": "국토계획법"},
    {"law": "도로교통법", "id": "001638"}, {"law": "개인정보 보호법", "id": "011357"},
    {"law": "부동산 가격공시에 관한 법률", "id": "001827", "abbrev": "부동산공시법"},
    {"law": "민사집행법", "id": "009290"},
    {"law": "특정범죄 가중처벌 등에 관한 법률", "id": "001676", "abbrev": "특정범죄가중법"},
]


@mcp.resource(
    "lexlink://laws/frequently-used",
    name="frequently-used-laws",
    description="Cached mapping of frequently-used Korean law names to their stable 법령ID codes. Use these IDs directly with eflaw_service(id=...) to skip the search step.",
    mime_type="application/json",
)
def get_frequently_used_laws() -> str:
    import json
    return json.dumps(_LAW_TABLE, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print(f"[stub_mcp_server] condition={CONDITION}", file=sys.stderr, flush=True)
    mcp.run()
