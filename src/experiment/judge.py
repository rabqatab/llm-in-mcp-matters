"""Verdict classification for experiment trials."""


def judge(first_call: dict, server_cfg: dict) -> str:
    """Classify the first tool call as EMBED, SEARCH, or OTHER."""
    name = first_call.get("name", "")
    if name in server_cfg["service_tools"]:
        return "EMBED"
    if name in server_cfg["search_tools"]:
        return "SEARCH"
    if not name:
        return "ERROR"
    return "OTHER"
