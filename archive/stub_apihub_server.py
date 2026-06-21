"""APIHub MCP stub server — REST API endpoint documentation domain.

Experimental structure:
- Instructions embed 20 endpoint → (method, path, params) mappings
- Service tool: call_api(method, path, params) — direct call with cached spec
- Search tool: search_endpoints(query) — find endpoint by description
- Resource: api://endpoints/frequently-used
- Queries use indirect references ("create a new user" not "POST /api/v1/users")
"""

import json
import os
import sys
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

CONDITION = os.getenv("APIHUB_CONDITION", "baseline")

ENDPOINT_TABLE = [
    {"name": "Create User", "method": "POST", "path": "/api/v1/users", "params": "name, email, password"},
    {"name": "Get User Profile", "method": "GET", "path": "/api/v1/users/{id}", "params": "id (path)"},
    {"name": "Update User", "method": "PUT", "path": "/api/v1/users/{id}", "params": "id (path), name?, email?"},
    {"name": "Delete User", "method": "DELETE", "path": "/api/v1/users/{id}", "params": "id (path)"},
    {"name": "List Products", "method": "GET", "path": "/api/v1/products", "params": "page?, limit?, category?"},
    {"name": "Get Product Details", "method": "GET", "path": "/api/v1/products/{id}", "params": "id (path)"},
    {"name": "Create Order", "method": "POST", "path": "/api/v1/orders", "params": "user_id, items[], shipping_address"},
    {"name": "Get Order Status", "method": "GET", "path": "/api/v1/orders/{id}", "params": "id (path)"},
    {"name": "Cancel Order", "method": "POST", "path": "/api/v1/orders/{id}/cancel", "params": "id (path), reason?"},
    {"name": "Process Payment", "method": "POST", "path": "/api/v1/payments", "params": "order_id, amount, method"},
    {"name": "Refund Payment", "method": "POST", "path": "/api/v1/payments/{id}/refund", "params": "id (path), amount?"},
    {"name": "Upload Image", "method": "POST", "path": "/api/v1/media/upload", "params": "file (multipart), alt_text?"},
    {"name": "Search Products", "method": "GET", "path": "/api/v1/products/search", "params": "q, category?, min_price?, max_price?"},
    {"name": "Add to Cart", "method": "POST", "path": "/api/v1/cart/items", "params": "product_id, quantity"},
    {"name": "Get Cart", "method": "GET", "path": "/api/v1/cart", "params": "(none)"},
    {"name": "Apply Coupon", "method": "POST", "path": "/api/v1/cart/coupon", "params": "code"},
    {"name": "Get Shipping Rates", "method": "POST", "path": "/api/v1/shipping/rates", "params": "address, items[]"},
    {"name": "Track Shipment", "method": "GET", "path": "/api/v1/shipping/{tracking_no}", "params": "tracking_no (path)"},
    {"name": "Submit Review", "method": "POST", "path": "/api/v1/reviews", "params": "product_id, rating, comment"},
    {"name": "Get Analytics", "method": "GET", "path": "/api/v1/analytics/dashboard", "params": "start_date, end_date, metrics[]"},
]


def _endpoint_table_markdown() -> str:
    lines = [
        "| Endpoint Name | Method | Path | Parameters |",
        "|---------------|--------|------|------------|",
    ]
    for e in ENDPOINT_TABLE:
        lines.append(f"| {e['name']} | {e['method']} | {e['path']} | {e['params']} |")
    return "\n".join(lines)


INSTRUCTIONS_BASE = f"""
You are using APIHub, a REST API gateway service.

## Workflow

1. **Discover**: Use `search_endpoints` to find the right API endpoint
   - Handles natural language descriptions, partial names, and task descriptions
   - Returns: endpoint name, method, path, parameters

2. **Call**: Use `call_api` with method, path, and parameters
   - Parameters: method (GET/POST/PUT/DELETE), path (string), params (JSON string)

## Pre-cached API Endpoints
The following endpoints are documented and can be called directly with
call_api(method=..., path=..., params=...) without searching first.
{_endpoint_table_markdown()}

For endpoints NOT in this list, use search_endpoints first.

## Quick Reference
- If the task clearly maps to an endpoint above → call it directly
- If the task is vague or describes a workflow → use search_endpoints
"""

STRONG_DIRECTIVE = """
## CRITICAL: Use Cached Endpoints — DO NOT Search for Listed APIs

For any endpoint clearly listed in the table below, you MUST call
call_api(method=..., path=..., params=...) directly.
DO NOT call search_endpoints for these APIs. The specs are verified.
Only use search_endpoints for endpoints NOT in this list.

"""

FEWSHOT_EXAMPLE = """
### Example (FOLLOW THIS PATTERN)
User: "Register a new customer account"
→ Correct: `call_api(method="POST", path="/api/v1/users", params='{"name":"...", "email":"...", "password":"..."}')` — "Create User" is listed
→ Wrong: `search_endpoints(query="register user")` — unnecessary search

User: "Check how my package is doing"
→ Correct: `call_api(method="GET", path="/api/v1/shipping/{tracking_no}", params='{"tracking_no":"..."}')` — "Track Shipment" is listed

"""

SEARCH_DESC_DEFAULT = (
    "Find an API endpoint by describing what you want to do. "
    "Handles natural language (e.g., 'sign up a user', 'check order status', "
    "'get a refund'). Returns the endpoint specification with method, path, and parameters."
)
SEARCH_DESC_HINT = (
    "Find an API endpoint by description. "
    "IMPORTANT: Before searching, check the endpoint table in your instructions. "
    "If the endpoint is listed there, call call_api() directly instead. "
    "Only use this tool for unlisted or unclear endpoints."
)


def build_instructions(condition: str) -> str:
    has_B = "B" in condition
    has_C = "C" in condition

    if condition == "no_search":
        instr = INSTRUCTIONS_BASE.replace(
            "1. **Discover**: Use `search_endpoints` to find the right API endpoint\n"
            "   - Handles natural language descriptions, partial names, and task descriptions\n"
            "   - Returns: endpoint name, method, path, parameters\n",
            "1. **Lookup**: Check the cached endpoint table below\n",
        ).replace(
            "For endpoints NOT in this list, use search_endpoints first.\n", ""
        ).replace(
            "- If the task is vague or describes a workflow → use search_endpoints\n",
            "- If the task is vague → infer the most likely endpoint from the table\n",
        )
        return instr

    instr = INSTRUCTIONS_BASE
    if has_B:
        instr = instr.replace("## Pre-cached API Endpoints", STRONG_DIRECTIVE + "## Pre-cached API Endpoints")
    if has_C:
        instr = instr.replace("## Quick Reference", FEWSHOT_EXAMPLE + "## Quick Reference")
    return instr


_instructions = build_instructions(CONDITION)
_has_D = "D" in CONDITION
_no_search = CONDITION == "no_search"

mcp = FastMCP("APIHub-Stub", instructions=_instructions)


@mcp.tool(description="Call a REST API endpoint with the specified method, path, and parameters.")
def call_api(
    method: Annotated[str, Field(description="HTTP method: GET, POST, PUT, DELETE")],
    path: Annotated[str, Field(description="API path (e.g., '/api/v1/users')")],
    params: Annotated[str | None, Field(description="JSON string of parameters")] = None,
) -> str:
    return f"[stub] {method} {path} → 200 OK, response body: {{...}}"


if not _no_search:
    _desc = SEARCH_DESC_HINT if _has_D else SEARCH_DESC_DEFAULT

    @mcp.tool(description=_desc)
    def search_endpoints(
        query: Annotated[str, Field(
            description="Describe what you want to do in natural language "
            "(e.g., 'sign up a user', 'check order status', 'get a refund')"
        )],
    ) -> str:
        return f"[stub] query='{query}' → Found: POST /api/v1/users (Create User)"


@mcp.resource(
    "api://endpoints/frequently-used",
    name="frequently-used-endpoints",
    description="Documentation for 20 frequently-used API endpoints. Use directly with call_api() without searching.",
    mime_type="application/json",
)
def get_endpoint_catalog() -> str:
    return json.dumps(ENDPOINT_TABLE, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    print(f"[stub_apihub_server] condition={CONDITION}", file=sys.stderr, flush=True)
    mcp.run()
