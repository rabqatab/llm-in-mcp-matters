"""DBQuery MCP stub server — SQL database schema domain.

Experimental structure:
- Instructions embed 20 table → column schema mappings (formal table names)
- Service tool: run_query(sql=...) — execute SQL with known schema
- Search tool: describe_table(name=...) — look up schema by name/description
- Resource: db://schema/frequently-used-tables
- Queries use indirect references ("user orders table" not "purchase_orders")
"""

import json
import os
import sys
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

CONDITION = os.getenv("DBQUERY_CONDITION", "baseline")

TABLE_SCHEMA = [
    {"table": "users", "columns": "id INT PK, email VARCHAR, name VARCHAR, created_at TIMESTAMP", "description": "User accounts"},
    {"table": "purchase_orders", "columns": "id INT PK, user_id INT FK, total DECIMAL, status VARCHAR, ordered_at TIMESTAMP", "description": "Customer orders"},
    {"table": "products", "columns": "id INT PK, name VARCHAR, price DECIMAL, category VARCHAR, stock INT", "description": "Product catalog"},
    {"table": "order_items", "columns": "id INT PK, order_id INT FK, product_id INT FK, quantity INT, unit_price DECIMAL", "description": "Line items in orders"},
    {"table": "payments", "columns": "id INT PK, order_id INT FK, amount DECIMAL, method VARCHAR, paid_at TIMESTAMP", "description": "Payment records"},
    {"table": "shipping_addresses", "columns": "id INT PK, user_id INT FK, street VARCHAR, city VARCHAR, country VARCHAR, zip VARCHAR", "description": "Delivery addresses"},
    {"table": "product_reviews", "columns": "id INT PK, product_id INT FK, user_id INT FK, rating INT, comment TEXT, created_at TIMESTAMP", "description": "Product ratings and reviews"},
    {"table": "categories", "columns": "id INT PK, name VARCHAR, parent_id INT FK NULL, slug VARCHAR", "description": "Product category hierarchy"},
    {"table": "inventory_log", "columns": "id INT PK, product_id INT FK, change INT, reason VARCHAR, logged_at TIMESTAMP", "description": "Stock change history"},
    {"table": "user_sessions", "columns": "id INT PK, user_id INT FK, token VARCHAR, ip VARCHAR, started_at TIMESTAMP, expired_at TIMESTAMP", "description": "Login sessions"},
    {"table": "wishlists", "columns": "id INT PK, user_id INT FK, product_id INT FK, added_at TIMESTAMP", "description": "User wishlists"},
    {"table": "coupons", "columns": "id INT PK, code VARCHAR UNIQUE, discount_pct DECIMAL, valid_from DATE, valid_until DATE", "description": "Discount coupons"},
    {"table": "coupon_usage", "columns": "id INT PK, coupon_id INT FK, order_id INT FK, used_at TIMESTAMP", "description": "Coupon redemption log"},
    {"table": "support_tickets", "columns": "id INT PK, user_id INT FK, subject VARCHAR, body TEXT, status VARCHAR, created_at TIMESTAMP", "description": "Customer support tickets"},
    {"table": "email_notifications", "columns": "id INT PK, user_id INT FK, type VARCHAR, sent_at TIMESTAMP, opened_at TIMESTAMP NULL", "description": "Email notification log"},
    {"table": "product_images", "columns": "id INT PK, product_id INT FK, url VARCHAR, alt_text VARCHAR, sort_order INT", "description": "Product image gallery"},
    {"table": "audit_log", "columns": "id INT PK, user_id INT FK, action VARCHAR, entity VARCHAR, entity_id INT, changed_at TIMESTAMP", "description": "Admin audit trail"},
    {"table": "refunds", "columns": "id INT PK, payment_id INT FK, amount DECIMAL, reason VARCHAR, refunded_at TIMESTAMP", "description": "Payment refund records"},
    {"table": "vendor_profiles", "columns": "id INT PK, name VARCHAR, contact_email VARCHAR, rating DECIMAL, joined_at TIMESTAMP", "description": "Third-party vendor info"},
    {"table": "shipping_tracking", "columns": "id INT PK, order_id INT FK, carrier VARCHAR, tracking_no VARCHAR, status VARCHAR, updated_at TIMESTAMP", "description": "Shipment tracking"},
]


def _table_markdown() -> str:
    lines = [
        "| Table Name | Columns | Description |",
        "|------------|---------|-------------|",
    ]
    for t in TABLE_SCHEMA:
        lines.append(f"| {t['table']} | {t['columns']} | {t['description']} |")
    return "\n".join(lines)


INSTRUCTIONS_BASE = f"""
You are using DBQuery, a SQL database query service.

## Workflow

1. **Discover schema**: Use `describe_table` to look up a table's columns
   - Handles partial names, informal descriptions, and related terms
   - Returns: table name, columns with types

2. **Query**: Use `run_query` with a SQL statement
   - Parameter: sql (string)

## Pre-cached Table Schemas
The following table schemas are verified and can be used directly to write
SQL queries with run_query(sql=...), skipping the describe_table step.
{_table_markdown()}

For tables NOT in this list, use describe_table first.

## Quick Reference
- If you know the table name and columns from the list above → write SQL directly
- If the query refers to a table not listed or by informal name → use describe_table
"""

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached Schemas — DO NOT Describe Listed Tables

For any table listed below, you MUST write SQL using the cached column
information and call run_query(sql=...) directly.
DO NOT call describe_table for these tables. The schemas are verified.
Only use describe_table for tables NOT in this list.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "How many orders were placed last month?"
→ Correct: `run_query(sql="SELECT COUNT(*) FROM purchase_orders WHERE ordered_at >= '2026-03-01'")` — schema is cached
→ Wrong: `describe_table(name="purchase_orders")` — unnecessary, schema is listed above

User: "Show me the top 5 products by price"
→ Correct: `run_query(sql="SELECT name, price FROM products ORDER BY price DESC LIMIT 5")`

"""

DESCRIBE_DESC_DEFAULT = (
    "Look up a database table's schema (columns, types, keys). "
    "Handles partial table names, informal descriptions, and related terms "
    "(e.g., 'orders table', 'customer purchases', 'the refund records'). "
    "Returns the full column specification."
)
DESCRIBE_DESC_HINT = (
    "Look up a database table's schema. Handles partial names and descriptions. "
    "IMPORTANT: Before using this tool, check the table schema list in your "
    "instructions. If the table is listed there, write SQL directly using "
    "run_query(sql=...) instead. Only use this tool for unlisted tables."
)


def build_instructions(condition: str) -> str:
    has_B = "B" in condition
    has_C = "C" in condition

    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Discover schema**: Use `describe_table` to look up a table's columns\n"
            "   - Handles partial names, informal descriptions, and related terms\n"
            "   - Returns: table name, columns with types\n",
            "1. **Lookup**: Check the cached table schemas below\n",
        ).replace(
            "For tables NOT in this list, use describe_table first.\n", ""
        ).replace(
            "- If the query refers to a table not listed or by informal name → use describe_table\n",
            "- If the query is ambiguous → infer the most likely table from the list\n",
        )
        return instr

    instr = INSTRUCTIONS_BASE
    if has_B:
        instr = instr.replace("## Pre-cached Table Schemas", STRONG_DIRECTIVE + "## Pre-cached Table Schemas")
    if has_C:
        instr = instr.replace("## Quick Reference", FEWSHOT_EXAMPLE + "## Quick Reference")
    return instr


_instructions = build_instructions(CONDITION)
_has_D = "D" in CONDITION
_no_search = CONDITION == "no_search"

mcp = FastMCP("DBQuery-Stub", instructions=_instructions)


@mcp.tool(description="Execute a SQL query against the database and return results.")
def run_query(
    sql: Annotated[str, Field(description="SQL query to execute (e.g., 'SELECT * FROM users LIMIT 10')")],
) -> str:
    return f"[stub] Executed: {sql[:80]}... → 10 rows returned"


if not _no_search:
    _desc = DESCRIBE_DESC_HINT if _has_D else DESCRIBE_DESC_DEFAULT

    @mcp.tool(description=_desc)
    def describe_table(
        name: Annotated[str, Field(
            description="Table name or description — can be exact name, partial match, "
            "or informal description (e.g., 'orders', 'the customer table', 'refund records')"
        )],
    ) -> str:
        return f"[stub] '{name}' → table 'purchase_orders': id INT PK, user_id INT FK, ..."


@mcp.resource(
    "db://schema/frequently-used-tables",
    name="frequently-used-tables",
    description="Schemas for 20 frequently-used database tables. Use to write SQL directly with run_query() without describing tables first.",
    mime_type="application/json",
)
def get_table_schemas() -> str:
    return json.dumps(TABLE_SCHEMA, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print(f"[stub_dbquery_server] condition={CONDITION}", file=sys.stderr, flush=True)
    mcp.run()
