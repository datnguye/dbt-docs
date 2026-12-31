"""The JSON payload a Claude Code hook receives on stdin."""

import json


def read_hook_input(text: str) -> dict:
    """The payload, or ``{}`` when stdin holds no JSON object."""
    try:
        payload = json.loads(text or "{}")
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}
