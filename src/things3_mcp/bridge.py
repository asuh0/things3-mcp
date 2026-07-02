import httpx

from things3_mcp.config import get_url_bridge

BRIDGE_UNAVAILABLE = (
    "URL bridge is not reachable. Start it on the macOS host with: make bridge"
)


def execute_url(url: str, timeout: float = 10.0) -> dict:
    bridge = get_url_bridge()
    try:
        response = httpx.post(
            f"{bridge}/execute",
            json={"url": url},
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()
    except httpx.ConnectError as exc:
        raise RuntimeError(BRIDGE_UNAVAILABLE) from exc
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text
        raise RuntimeError(f"URL bridge error ({exc.response.status_code}): {detail}") from exc


def check_bridge_health(timeout: float = 2.0) -> dict:
    bridge = get_url_bridge()
    try:
        response = httpx.get(f"{bridge}/health", timeout=timeout)
        response.raise_for_status()
        return response.json()
    except httpx.ConnectError as exc:
        raise RuntimeError(BRIDGE_UNAVAILABLE) from exc
