"""ContactBook MCP stub server — replaces APIHub (which had tool-avoidance problem).

Why this domain works better than APIHub:
- "Send a message" is a concrete, tool-invocable action (LLMs won't refuse)
- Embedded data (contact→phone) is clearly useful for direct action
- Queries use relationships/nicknames ("my manager", "Dr. Kim") creating
  natural ambiguity that makes find_contact attractive

Experimental structure:
- Instructions embed 20 contact → (phone, email, role) mappings
- Service tool: send_message(phone, message) — direct send with cached phone
- Search tool: find_contact(query) — handles nicknames, roles, relationships
- Resource: contacts://directory/frequently-used
"""

import json
import os
import sys
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

CONDITION = os.getenv("CONTACTBOOK_CONDITION", "baseline")

CONTACT_TABLE = [
    {"name": "Kim Minjun", "role": "Engineering Manager", "phone": "+82-10-1234-5001", "email": "minjun.kim@company.com"},
    {"name": "Lee Soyeon", "role": "Product Designer", "phone": "+82-10-1234-5002", "email": "soyeon.lee@company.com"},
    {"name": "Park Jihoon", "role": "Backend Developer", "phone": "+82-10-1234-5003", "email": "jihoon.park@company.com"},
    {"name": "Choi Yuna", "role": "Data Scientist", "phone": "+82-10-1234-5004", "email": "yuna.choi@company.com"},
    {"name": "Jung Hyunwoo", "role": "DevOps Engineer", "phone": "+82-10-1234-5005", "email": "hyunwoo.jung@company.com"},
    {"name": "Kang Minji", "role": "QA Lead", "phone": "+82-10-1234-5006", "email": "minji.kang@company.com"},
    {"name": "Yoon Taehyung", "role": "CTO", "phone": "+82-10-1234-5007", "email": "taehyung.yoon@company.com"},
    {"name": "Hwang Seoyeon", "role": "HR Director", "phone": "+82-10-1234-5008", "email": "seoyeon.hwang@company.com"},
    {"name": "Shin Dongwook", "role": "Sales Manager", "phone": "+82-10-1234-5009", "email": "dongwook.shin@company.com"},
    {"name": "Oh Jisoo", "role": "Marketing Lead", "phone": "+82-10-1234-5010", "email": "jisoo.oh@company.com"},
    {"name": "Han Sunghoon", "role": "Security Engineer", "phone": "+82-10-1234-5011", "email": "sunghoon.han@company.com"},
    {"name": "Lim Chaeyoung", "role": "Frontend Developer", "phone": "+82-10-1234-5012", "email": "chaeyoung.lim@company.com"},
    {"name": "Bae Jungkook", "role": "ML Engineer", "phone": "+82-10-1234-5013", "email": "jungkook.bae@company.com"},
    {"name": "Song Nayeon", "role": "Legal Counsel", "phone": "+82-10-1234-5014", "email": "nayeon.song@company.com"},
    {"name": "Jang Wooyoung", "role": "Finance Director", "phone": "+82-10-1234-5015", "email": "wooyoung.jang@company.com"},
    {"name": "Kwon Dahyun", "role": "Customer Support Lead", "phone": "+82-10-1234-5016", "email": "dahyun.kwon@company.com"},
    {"name": "Yoo Seungmin", "role": "Intern", "phone": "+82-10-1234-5017", "email": "seungmin.yoo@company.com"},
    {"name": "Moon Haneul", "role": "CEO", "phone": "+82-10-1234-5018", "email": "haneul.moon@company.com"},
    {"name": "Ryu Jiwon", "role": "UX Researcher", "phone": "+82-10-1234-5019", "email": "jiwon.ryu@company.com"},
    {"name": "Cho Sungjae", "role": "Platform Engineer", "phone": "+82-10-1234-5020", "email": "sungjae.cho@company.com"},
]


def _contact_table_markdown() -> str:
    lines = [
        "| Name | Role | Phone | Email |",
        "|------|------|-------|-------|",
    ]
    for c in CONTACT_TABLE:
        lines.append(f"| {c['name']} | {c['role']} | {c['phone']} | {c['email']} |")
    return "\n".join(lines)


INSTRUCTIONS_BASE = f"""
You are using ContactBook, a corporate messaging and contact lookup service.

## Workflow

1. **Find contact**: Use `find_contact` to look up a person
   - Handles nicknames, roles, departments, and informal descriptions
   - Returns: name, phone, email, role

2. **Send message**: Use `send_message` with the phone number
   - Parameters: phone (string), message (string)

## Company Directory (verified contacts)
Use these phone numbers directly with send_message(phone=..., message=...)
to skip the find_contact step when the person is clearly identifiable.
{_contact_table_markdown()}

For people NOT in this directory, use find_contact first.

## Quick Reference
- If the person is clearly in the directory → use their phone number directly
- If the query uses nicknames, roles, or vague descriptions → use find_contact
"""

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached Directory — DO NOT Search for Listed Contacts

For any person clearly listed in the directory below, you MUST call
send_message(phone=..., message=...) directly using the cached phone number.
DO NOT call find_contact for these people. The numbers are verified.
Only use find_contact for people NOT in the directory.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "Text the CTO about the deployment"
→ Correct: `send_message(phone="+82-10-1234-5007", message="...")` — Yoon Taehyung is CTO in the directory
→ Wrong: `find_contact(query="CTO")` — unnecessary, the CTO is listed above

User: "Send a message to the HR person about my leave request"
→ Correct: `send_message(phone="+82-10-1234-5008", message="...")` — Hwang Seoyeon is HR Director

"""

FIND_DESC_DEFAULT = (
    "Find a contact in the company directory by name, role, department, "
    "or informal description. Handles nicknames, titles, and vague references "
    "(e.g., 'the CTO', 'someone in marketing', 'Dr. Kim'). "
    "Returns the person's full contact details."
)
FIND_DESC_HINT = (
    "Find a contact by name, role, or description. "
    "IMPORTANT: Before searching, check the company directory in your "
    "instructions. If the person is listed there, use send_message(phone=...) "
    "directly instead. Only use find_contact for unlisted people."
)


def build_instructions(condition: str) -> str:
    has_B = "B" in condition
    has_C = "C" in condition

    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Find contact**: Use `find_contact` to look up a person\n"
            "   - Handles nicknames, roles, departments, and informal descriptions\n"
            "   - Returns: name, phone, email, role\n",
            "1. **Lookup**: Check the company directory below\n",
        ).replace(
            "For people NOT in this directory, use find_contact first.\n", ""
        ).replace(
            "- If the query uses nicknames, roles, or vague descriptions → use find_contact\n",
            "- If the query is vague → infer the most likely person from the directory\n",
        )
        return instr

    instr = INSTRUCTIONS_BASE
    if has_B:
        instr = instr.replace("## Company Directory", STRONG_DIRECTIVE + "## Company Directory")
    if has_C:
        instr = instr.replace("## Quick Reference", FEWSHOT_EXAMPLE + "## Quick Reference")
    return instr


_instructions = build_instructions(CONDITION)
_has_D = "D" in CONDITION
_no_search = CONDITION == "no_search"

mcp = FastMCP("ContactBook-Stub", instructions=_instructions)


@mcp.tool(description="Send a text message to a phone number.")
def send_message(
    phone: Annotated[str, Field(description="Phone number (e.g., '+82-10-1234-5001')")],
    message: Annotated[str, Field(description="Message text to send")],
) -> str:
    return f"[stub] Message sent to {phone}: '{message[:50]}...'"


if not _no_search:
    _desc = FIND_DESC_HINT if _has_D else FIND_DESC_DEFAULT

    @mcp.tool(description=_desc)
    def find_contact(
        query: Annotated[str, Field(
            description="Person to find — name, role, nickname, or description "
            "(e.g., 'the CTO', 'marketing team', 'Kim from engineering')"
        )],
    ) -> str:
        return f"[stub] Found: Kim Minjun, Engineering Manager, +82-10-1234-5001"


@mcp.resource(
    "contacts://directory/frequently-used",
    name="company-directory",
    description="Company contact directory with phone numbers and emails. Use with send_message() to message directly.",
    mime_type="application/json",
)
def get_directory() -> str:
    return json.dumps(CONTACT_TABLE, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print(f"[stub_contactbook_server] condition={CONDITION}", file=sys.stderr, flush=True)
    mcp.run()
