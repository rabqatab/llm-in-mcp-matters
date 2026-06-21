"""All LLM model definitions for the experiment."""

ALL_MODELS = [
    # Anthropic Claude (8) — claude-3-haiku excluded (API deprecated, 404)
    ("claude-sonnet-4-20250514", "anthropic"),
    ("claude-opus-4-20250514", "anthropic"),
    ("claude-opus-4-1-20250805", "anthropic"),
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("claude-haiku-4-5-20251001", "anthropic"),
    ("claude-opus-4-5-20251101", "anthropic"),
    ("claude-sonnet-4-6", "anthropic"),
    ("claude-opus-4-6", "anthropic"),
    # Google Gemini (5) — gemini-2.0-flash excluded (92% rate-limit errors), gemini-3.1-flash-lite excluded (404)
    ("gemini-2.5-flash", "gemini"),
    ("gemini-2.5-pro", "gemini"),
    ("gemini-3-flash-preview", "gemini"),
    ("gemini-3-pro-preview", "gemini"),
    ("gemini-3.1-pro-preview", "gemini"),
    # OpenAI GPT (10) — gpt-5-turbo excluded (model doesn't exist, 404)
    ("gpt-4o-mini", "openai"),
    ("gpt-4.1-nano", "openai"),
    ("gpt-4.1-mini", "openai"),
    ("gpt-4.1", "openai"),
    ("gpt-5-nano", "openai"),
    ("gpt-5-mini", "openai"),
    ("gpt-5", "openai"),
    ("gpt-5.1", "openai"),
    ("gpt-5.2", "openai"),
    ("gpt-5.4", "openai"),
]

QUICK_MODELS = [
    ("claude-sonnet-4-5-20250929", "anthropic"),
    ("gemini-2.5-flash", "gemini"),
    ("gpt-5", "openai"),
]

ALL_CONDITIONS = ["baseline", "B", "C", "D", "BC", "BD", "CD", "BCD", "no_search"]

ROUNDS = 10
QUERIES_PER_SERVER = 5
