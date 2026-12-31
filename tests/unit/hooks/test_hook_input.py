import pytest
from hook_input import read_hook_input, tool_field


@pytest.mark.parametrize(
    ("text", "expected"),
    [('{"a": 1}', {"a": 1}), ("", {}), ("not json", {}), ("[1]", {})],
)
def test_read_hook_input(text, expected):
    assert read_hook_input(text) == expected


@pytest.mark.parametrize(
    ("stdin", "value"),
    [
        ('{"tool_input": {"command": "ls"}}', "ls"),
        ('{"tool_input": {"command": null}}', ""),
        ('{"tool_input": null}', ""),
        ('{"tool_input": []}', ""),
        ("nope", ""),
    ],
)
def test_tool_field_is_always_text(stdin, value):
    assert tool_field(stdin, "command") == value
