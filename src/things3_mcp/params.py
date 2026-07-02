from typing import Any


def merge_tool_params(
    params: dict[str, Any] | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Merge nested `params` dict with flat keyword arguments (flat wins)."""
    merged: dict[str, Any] = {}
    if params:
        merged.update(params)
    merged.update({key: value for key, value in kwargs.items() if value is not None})
    return merged


def extract_tool_params(**params: Any) -> dict[str, Any]:
    """Support both flat kwargs and nested params dict from MCP clients."""
    nested = params.pop("params", None)
    return merge_tool_params(params=nested if isinstance(nested, dict) else None, **params)
