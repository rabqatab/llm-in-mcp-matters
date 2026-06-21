"""LLM provider caller functions for the MCP instruction bypass experiment."""

import json
import os
import random
import time
from itertools import cycle
from typing import Any

from .schema_adapters import tool_to_anthropic, tool_to_openai, tools_to_gemini

# ---------------------------------------------------------------------------
# Google API key rotation
# ---------------------------------------------------------------------------

_google_keys: list[str] = []
_google_key_cycle = None


def _init_google_keys() -> None:
    """Populate _google_keys from GOOGLE_API_KEYS env var (comma-separated)."""
    global _google_keys, _google_key_cycle
    raw = os.environ.get("GOOGLE_API_KEYS", "")
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    _google_keys = keys
    _google_key_cycle = cycle(keys) if keys else None


def _next_google_key() -> str:
    """Return the next Google API key (round-robin), falling back to GEMINI_API_KEY."""
    if _google_key_cycle is not None:
        return next(_google_key_cycle)
    return os.environ.get("GEMINI_API_KEY", "")


# Initialise on module load
_init_google_keys()

# ---------------------------------------------------------------------------
# Retry wrapper
# ---------------------------------------------------------------------------


def _call_with_retry(fn, max_retries: int = 3):
    """Call *fn* with exponential backoff (2^attempt + uniform 0-1 s jitter).

    Prints retry information on each failure and re-raises after *max_retries*
    exhausted attempts.
    """
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            wait = 2 ** attempt + random.random()
            print(
                f"[retry] attempt {attempt + 1}/{max_retries} failed "
                f"({type(exc).__name__}: {exc}); retrying in {wait:.2f}s …"
            )
            time.sleep(wait)
    raise last_exc  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Caller: Anthropic
# ---------------------------------------------------------------------------


def call_anthropic(
    model_id: str,
    instructions: str,
    tools: list[Any],
    query: str,
) -> tuple[str, dict, float, dict]:
    """Call Anthropic Claude and return (status, first_call, latency_ms, usage)."""
    import anthropic

    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    adapted_tools = [tool_to_anthropic(t) for t in tools]

    t0 = time.monotonic()

    def _call():
        return client.messages.create(
            model=model_id,
            system=instructions,
            max_tokens=512,
            tools=adapted_tools,
            messages=[{"role": "user", "content": query}],
        )

    resp = _call_with_retry(_call)
    latency_ms = (time.monotonic() - t0) * 1000.0

    usage = {
        "input_tokens": resp.usage.input_tokens,
        "output_tokens": resp.usage.output_tokens,
    }

    # Find first tool_use block
    first_call: dict = {}
    status = "NO_TOOL"
    for block in resp.content:
        if block.type == "tool_use":
            first_call = {"name": block.name, "arguments": block.input}
            status = block.name
            break

    return status, first_call, latency_ms, usage


# ---------------------------------------------------------------------------
# Caller: OpenAI
# ---------------------------------------------------------------------------


def call_openai(
    model_id: str,
    instructions: str,
    tools: list[Any],
    query: str,
) -> tuple[str, dict, float, dict]:
    """Call OpenAI and return (status, first_call, latency_ms, usage)."""
    import openai

    client = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    adapted_tools = [tool_to_openai(t) for t in tools]

    t0 = time.monotonic()

    def _call():
        return client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": query},
            ],
            tools=adapted_tools,
            tool_choice="auto",
        )

    resp = _call_with_retry(_call)
    latency_ms = (time.monotonic() - t0) * 1000.0

    usage = {
        "input_tokens": resp.usage.prompt_tokens,
        "output_tokens": resp.usage.completion_tokens,
    }

    # Find first tool call
    first_call: dict = {}
    status = "NO_TOOL"
    message = resp.choices[0].message
    if message.tool_calls:
        tc = message.tool_calls[0]
        first_call = {
            "name": tc.function.name,
            "arguments": json.loads(tc.function.arguments),
        }
        status = tc.function.name

    return status, first_call, latency_ms, usage


# ---------------------------------------------------------------------------
# Caller: Google Gemini
# ---------------------------------------------------------------------------


def call_gemini(
    model_id: str,
    instructions: str,
    tools: list[Any],
    query: str,
) -> tuple[str, dict, float, dict]:
    """Call Google Gemini and return (status, first_call, latency_ms, usage)."""
    import google.generativeai as genai

    api_key = _next_google_key()
    genai.configure(api_key=api_key)

    adapted_tools = tools_to_gemini(tools)
    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=instructions,
        tools=adapted_tools,
    )

    t0 = time.monotonic()

    def _call():
        return model.generate_content(query)

    resp = _call_with_retry(_call)
    latency_ms = (time.monotonic() - t0) * 1000.0

    usage = {
        "input_tokens": getattr(resp.usage_metadata, "prompt_token_count", 0),
        "output_tokens": getattr(resp.usage_metadata, "candidates_token_count", 0),
    }

    # Find first function_call part
    first_call: dict = {}
    status = "NO_TOOL"
    try:
        for part in resp.candidates[0].content.parts:
            if part.function_call.name:
                fc = part.function_call
                first_call = {
                    "name": fc.name,
                    "arguments": dict(fc.args),
                }
                status = fc.name
                break
    except (AttributeError, IndexError):
        pass

    return status, first_call, latency_ms, usage


# ---------------------------------------------------------------------------
# Public registry
# ---------------------------------------------------------------------------

CALLERS = {
    "anthropic": call_anthropic,
    "openai": call_openai,
    "gemini": call_gemini,
}
