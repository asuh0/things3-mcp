import json
import re
import urllib.parse
from typing import Any

from things3_mcp.config import require_auth_token

AUTH_COMMANDS = frozenset({"update", "update-project", "json"})


def camel_to_kebab(name: str) -> str:
    return re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name).lower()


def normalize_params(params: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        kebab_key = camel_to_kebab(key) if key != "id" else key
        if isinstance(value, bool):
            normalized[kebab_key] = "true" if value else "false"
        elif isinstance(value, list):
            if kebab_key == "tags" or all(isinstance(item, str) for item in value):
                normalized[kebab_key] = ",".join(str(item) for item in value)
            else:
                normalized[kebab_key] = value
        else:
            normalized[kebab_key] = value
    return normalized


def build_url(command: str, uuid: str | None = None, **params: Any) -> str:
    query = normalize_params(params)
    if uuid is not None:
        query = {"id": uuid, **query}

    if command in AUTH_COMMANDS:
        token = require_auth_token()
        query["auth-token"] = token

    if command == "json" and "data" in query and not isinstance(query["data"], str):
        query["data"] = json.dumps(query["data"], separators=(",", ":"), ensure_ascii=False)

    query_string = urllib.parse.urlencode(query, quote_via=urllib.parse.quote)
    return f"things:///{command}?{query_string}" if query_string else f"things:///{command}"


def redact_url(url: str) -> str:
    """Remove auth-token from a things:/// URL before returning to clients."""
    parsed = urllib.parse.urlparse(url)
    if not parsed.query:
        return url
    pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    redacted = [(key, "***" if key == "auth-token" else value) for key, value in pairs]
    query_string = urllib.parse.urlencode(redacted, quote_via=urllib.parse.quote)
    return urllib.parse.urlunparse(parsed._replace(query=query_string))
