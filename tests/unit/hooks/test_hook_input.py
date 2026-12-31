import pytest
from hook_input import read_hook_input


@pytest.mark.parametrize(
    ("text", "expected"),
    [('{"a": 1}', {"a": 1}), ("", {}), ("not json", {}), ("[1]", {})],
)
def test_read_hook_input(text, expected):
    assert read_hook_input(text) == expected
