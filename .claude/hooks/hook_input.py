"""The JSON payload a Claude Code hook receives on stdin."""

import json


def read_hook_input(text: str) -> dict:
    """The payload, or ``{}`` when stdin holds no JSON object."""
    try:
        payload = json.loads(text or "{}")
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def tool_field(text: str, name: str) -> str:
    """One text field of the payload's ``tool_input``, empty when it isn't there."""
    tool_input = read_hook_input(text).get("tool_input")
    value = tool_input.get(name) if isinstance(tool_input, dict) else None
    return value if isinstance(value, str) else ""
