"""Shared, fail-closed SSE transport security for the local MCP servers."""

import argparse
import hmac
import ipaddress
import os
from urllib.parse import urlsplit


def add_sse_arguments(parser: argparse.ArgumentParser, default_port: int) -> None:
    parser.add_argument("--transport", choices=["stdio", "sse"], default="stdio")
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--host", default="127.0.0.1")


def _is_loopback(host: str) -> bool:
    cleaned = host.strip().lower()
    if cleaned == "localhost":
        return True
    if cleaned.startswith("[") and cleaned.endswith("]"):
        cleaned = cleaned[1:-1]
    try:
        return ipaddress.ip_address(cleaned).is_loopback
    except ValueError:
        return False


def _extract_host_header_hostname(raw_host: str) -> str:
    value = raw_host.strip()
    if not value:
        return ""
    if value.startswith("["):
        end = value.find("]")
        return value[1:end] if end != -1 else ""
    return value.split(":", 1)[0]


class LoopbackHostGuardMiddleware:
    """Block DNS rebinding and cross-origin browser requests when SSE runs on loopback without a token."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        raw_host = headers.get(b"host", b"").decode("latin-1").strip()
        if raw_host:
            hostname = _extract_host_header_hostname(raw_host)
            if not _is_loopback(hostname):
                await self._forbidden(send, b"Forbidden: invalid Host header for loopback SSE")
                return

        raw_origin = headers.get(b"origin", b"").decode("latin-1").strip()
        if raw_origin:
            origin_host = urlsplit(raw_origin).hostname or ""
            if not _is_loopback(origin_host):
                await self._forbidden(send, b"Forbidden: cross-origin request rejected")
                return

        await self.app(scope, receive, send)

    @staticmethod
    async def _forbidden(send, body: bytes) -> None:
        await send({
            "type": "http.response.start",
            "status": 403,
            "headers": [
                (b"content-type", b"text/plain; charset=utf-8"),
                (b"content-length", str(len(body)).encode()),
            ],
        })
        await send({"type": "http.response.body", "body": body})


class BearerAuthMiddleware:
    def __init__(self, app, token: str):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        expected = f"Bearer {self.token}"
        if not hmac.compare_digest(authorization, expected):
            body = b"Unauthorized"
            await send({
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"text/plain; charset=utf-8"),
                    (b"content-length", str(len(body)).encode()),
                    (b"www-authenticate", b"Bearer"),
                ],
            })
            await send({"type": "http.response.body", "body": body})
            return
        await self.app(scope, receive, send)


def run_sse(server, host: str, port: int) -> None:
    token = os.environ.get("MCP_AUTH_TOKEN", "").strip()
    if token and (len(token) < 32 or not token.isascii()):
        raise RuntimeError("MCP_AUTH_TOKEN must be ASCII and contain at least 32 characters")
    if not _is_loopback(host) and not token:
        raise RuntimeError("Non-loopback SSE binding requires MCP_AUTH_TOKEN (32+ characters)")

    app = server.sse_app()
    if token:
        app = BearerAuthMiddleware(app, token)
    elif _is_loopback(host):
        app = LoopbackHostGuardMiddleware(app)

    import uvicorn
    uvicorn.run(app, host=host, port=port)