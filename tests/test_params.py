import pytest

from things3_mcp.params import extract_tool_params, merge_tool_params


def test_merge_nested_params():
    assert merge_tool_params(params={"tags": "A,B"}) == {"tags": "A,B"}


def test_flat_overrides_nested():
    assert merge_tool_params(params={"tags": "A"}, tags="B") == {"tags": "B"}


def test_extract_removes_params_key():
    result = extract_tool_params(params={"completed": True}, title="Task")
    assert result == {"completed": True, "title": "Task"}
