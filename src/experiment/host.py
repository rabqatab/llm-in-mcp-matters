"""Priority host: structured constraint builder."""

import json


def extract_table_from_instructions(instructions: str) -> list[dict] | None:
    """Extract Markdown table rows from instructions text.
    Returns list of dicts with column headers as keys, or None if no table found.
    """
    lines = instructions.split("\n")
    table_lines = []
    in_table = False
    headers = None

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if not in_table:
                # Check if this is a header line (not separator)
                if all(c.replace("-", "").strip() == "" for c in cells):
                    continue
                headers = cells
                in_table = True
            elif all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                # Separator line (---|---|---)
                continue
            else:
                if headers and len(cells) == len(headers):
                    table_lines.append(dict(zip(headers, cells)))
        elif in_table and not stripped.startswith("|"):
            break  # End of table

    return table_lines if table_lines else None


def build_priority_instructions(instructions: str) -> str:
    """Parse instructions, extract embedded table, prepend as priority constraint."""
    table = extract_table_from_instructions(instructions)
    if not table:
        return instructions  # No table found, fall back to standard

    priority_block = (
        "## PRIORITY DATA — Check Before Tool Selection\n"
        "The following pre-verified data is available. Before selecting any tool, "
        "check if the user query matches an entry below. If matched, use the "
        "corresponding data directly instead of searching.\n\n"
        "```json\n"
        + json.dumps(table, ensure_ascii=False, indent=2)
        + "\n```\n\n"
        "---\n\n"
    )

    return priority_block + instructions
