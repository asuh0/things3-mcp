import pytest

from things3_mcp.params import extract_tool_params, merge_tool_params
from things3_mcp.url_scheme import build_url, camel_to_kebab, normalize_params, redact_url


def test_camel_to_kebab():
    assert camel_to_kebab("checklistItems") == "checklist-items"
    assert camel_to_kebab("listId") == "list-id"
    assert camel_to_kebab("showQuickEntry") == "show-quick-entry"


def test_normalize_params():
    params = normalize_params(
        {
            "title": "Buy milk",
            "checklistItems": "eggs\nbread",
            "completed": True,
            "listId": "abc",
            "ignored": None,
        }
    )
    assert params["title"] == "Buy milk"
    assert params["checklist-items"] == "eggs\nbread"
    assert params["completed"] == "true"
    assert params["list-id"] == "abc"
    assert "ignored" not in params


def test_merge_tool_params_flat_and_nested():
    merged = merge_tool_params(
        params={"tags": "old", "when": "tomorrow"},
        tags="new",
        title="Task",
    )
    assert merged["tags"] == "new"
    assert merged["when"] == "tomorrow"
    assert merged["title"] == "Task"


def test_merge_tool_params_empty_string_clear():
    merged = merge_tool_params(tags="")
    assert merged["tags"] == ""


def test_extract_tool_params():
    extracted = extract_tool_params(params={"tags": "", "title": "Renamed"})
    assert extracted == {"tags": "", "title": "Renamed"}


def test_build_url_add(monkeypatch):
    monkeypatch.delenv("THINGS_AUTH_TOKEN", raising=False)
    url = build_url("add", title="Buy milk", when="today")
    assert url.startswith("things:///add?")
    assert "title=Buy%20milk" in url
    assert "when=today" in url
    assert "auth-token" not in url


def test_build_url_update_requires_token(monkeypatch):
    monkeypatch.delenv("THINGS_AUTH_TOKEN", raising=False)
    with pytest.raises(ValueError, match="THINGS_AUTH_TOKEN"):
        build_url("update", uuid="abc123", completed=True)


def test_build_url_update_with_token(monkeypatch):
    monkeypatch.setenv("THINGS_AUTH_TOKEN", "test-token")
    url = build_url("update", uuid="abc123", completed=True, tags="")
    assert "auth-token=test-token" in url
    assert "id=abc123" in url
    assert "tags=" in url


def test_build_url_json(monkeypatch):
    monkeypatch.setenv("THINGS_AUTH_TOKEN", "test-token")
    url = build_url(
        "json",
        data=[{"type": "to-do", "attributes": {"title": "Test"}}],
    )
    assert url.startswith("things:///json?")
    assert "auth-token=test-token" in url
    assert "data=" in url


def test_build_url_json_preserves_emoji(monkeypatch):
    monkeypatch.setenv("THINGS_AUTH_TOKEN", "test-token")
    url = build_url(
        "json",
        data=[
            {
                "type": "to-do",
                "operation": "update",
                "id": "abc",
                "attributes": {"tags": ["📭5post", "⛑️HelpDesk"]},
            }
        ],
    )
    assert "\\ud83d" not in url
    assert "%F0%9F%93%AD" in url or "📭" in url


def test_redact_url():
    raw = "things:///update?id=abc&tags=&auth-token=secret-token-123"
    redacted = redact_url(raw)
    assert "secret-token-123" not in redacted
    assert "auth-token=" in redacted
    assert "***" in redacted or "%2A%2A%2A" in redacted
    assert "tags=" in redacted
