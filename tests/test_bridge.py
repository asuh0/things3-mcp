import pytest
import httpx

from things3_mcp import bridge


def test_execute_url_success(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"ok": True, "method": "open"}

    def fake_post(url, json, timeout):
        assert url.endswith("/execute")
        assert json["url"].startswith("things:///")
        return FakeResponse()

    monkeypatch.setenv("THINGS_URL_BRIDGE", "http://127.0.0.1:9876")
    monkeypatch.setattr(httpx, "post", fake_post)
    result = bridge.execute_url("things:///add?title=test")
    assert result["ok"] is True


def test_execute_url_bridge_unavailable(monkeypatch):
    def raise_connect(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setenv("THINGS_URL_BRIDGE", "http://127.0.0.1:9876")
    monkeypatch.setattr(httpx, "post", raise_connect)
    with pytest.raises(RuntimeError, match="URL bridge is not reachable"):
        bridge.execute_url("things:///add?title=test")
