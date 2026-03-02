# src/nicehash_mcp/auth.py
import hashlib
import hmac
import time
import uuid
from typing import Generator
from urllib.parse import urlparse

import httpx


class NiceHashAuth(httpx.Auth):
    """HMAC-SHA256 authentication for NiceHash API."""

    def __init__(self, api_key: str, api_secret: str, org_id: str) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.org_id = org_id

    def sign(
        self,
        method: str,
        path: str,
        query: str,
        body: str,
        timestamp: int | None = None,
        nonce: str | None = None,
    ) -> dict[str, str]:
        """Generate NiceHash auth headers for a request."""
        if timestamp is None:
            timestamp = int(time.time() * 1000)
        if nonce is None:
            nonce = str(uuid.uuid4())

        message = bytearray(self.api_key, "utf-8")
        message += b"\x00"
        message += bytearray(str(timestamp), "utf-8")
        message += b"\x00"
        message += bytearray(nonce, "utf-8")
        message += b"\x00\x00"
        message += bytearray(self.org_id, "utf-8")
        message += b"\x00\x00"
        message += bytearray(method.upper(), "utf-8")
        message += b"\x00"
        message += bytearray(path, "utf-8")
        message += b"\x00"
        message += bytearray(query, "utf-8")

        if body:
            message += b"\x00"
            message += bytearray(body, "utf-8")

        digest = hmac.new(
            bytearray(self.api_secret, "utf-8"), message, hashlib.sha256
        ).hexdigest()

        return {
            "X-Time": str(timestamp),
            "X-Nonce": nonce,
            "X-Organization-Id": self.org_id,
            "X-Auth": f"{self.api_key}:{digest}",
            "X-Request-Id": str(uuid.uuid4()),
        }

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response, None]:
        """httpx Auth hook - signs outgoing requests."""
        parsed = urlparse(str(request.url))
        body = request.content.decode("utf-8") if request.content else ""
        query = parsed.query or ""
        path = parsed.path

        headers = self.sign(
            method=request.method,
            path=path,
            query=query,
            body=body,
        )
        for key, value in headers.items():
            request.headers[key] = value

        yield request
