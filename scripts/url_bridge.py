#!/usr/bin/env python3
"""Host-side URL bridge for Things 3 URL scheme commands."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.parse
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
import uvicorn

HOST = "127.0.0.1"
PORT = int(os.environ.get("URL_BRIDGE_PORT", "9876"))


def _find_xcall() -> str | None:
    return shutil.which("xcall")


def _execute_with_open(url: str) -> dict[str, Any]:
    subprocess.run(["open", url], check=True)
    return {"ok": True, "method": "open", "url": url}


def _execute_with_xcall(url: str) -> dict[str, Any]:
    xcall = _find_xcall()
    if not xcall:
        return _execute_with_open(url)

    parsed = urllib.parse.urlparse(url)
    command = parsed.path.lstrip("/") or parsed.netloc
    params = dict(urllib.parse.parse_qsl(parsed.query))

    callback_url = "things3-mcp://callback"
    xcall_url = urllib.parse.urlunparse(
        (
            "x-things3-mcp",
            "",
            f"/{command}",
            "",
            urllib.parse.urlencode({**params, "x-success": callback_url, "x-error": callback_url}),
            "",
        )
    )

    try:
        result = subprocess.run(
            [xcall, xcall_url],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if result.returncode != 0:
            return _execute_with_open(url)

        stdout = result.stdout.strip()
        if not stdout:
            return {"ok": True, "method": "xcall", "url": url}

        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            payload = {"raw": stdout}
        return {"ok": True, "method": "xcall", "url": url, "callback": payload}
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return _execute_with_open(url)


async def health(_: Request) -> JSONResponse:
    return JSONResponse(
        {
            "ok": True,
            "service": "things3-url-bridge",
            "xcall_available": _find_xcall() is not None,
        }
    )


async def execute(request: Request) -> JSONResponse:
    body = await request.json()
    url = body.get("url")
    if not url or not isinstance(url, str):
        return JSONResponse({"ok": False, "error": "Missing or invalid 'url' field"}, status_code=400)
    if not url.startswith("things:///"):
        return JSONResponse({"ok": False, "error": "URL must start with things:///"}, status_code=400)

    try:
        result = _execute_with_xcall(url)
        return JSONResponse(result)
    except subprocess.CalledProcessError as exc:
        return JSONResponse(
            {"ok": False, "error": f"Failed to execute URL: {exc}"},
            status_code=500,
        )


app = Starlette(
    routes=[
        Route("/health", health, methods=["GET"]),
        Route("/execute", execute, methods=["POST"]),
    ],
)


def main() -> None:
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")


if __name__ == "__main__":
    main()
