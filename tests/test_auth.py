# tests/test_auth.py
import httpx
from nicehash_mcp.auth import NiceHashAuth


def test_sign_request_get():
    """Test HMAC signature generation for a GET request."""
    auth = NiceHashAuth(
        api_key="test-key",
        api_secret="test-secret",
        org_id="test-org-id",
    )
    headers = auth.sign(
        method="GET",
        path="/main/api/v2/accounting/accounts2",
        query="fiat=EUR",
        body="",
        timestamp=1234567890000,
        nonce="test-nonce-uuid",
    )
    assert headers["X-Time"] == "1234567890000"
    assert headers["X-Nonce"] == "test-nonce-uuid"
    assert headers["X-Organization-Id"] == "test-org-id"
    assert headers["X-Auth"].startswith("test-key:")
    signature = headers["X-Auth"].split(":")[1]
    assert len(signature) == 64
    assert all(c in "0123456789abcdef" for c in signature)


def test_sign_request_post_with_body():
    """Test HMAC signature includes body for POST requests."""
    auth = NiceHashAuth(
        api_key="test-key",
        api_secret="test-secret",
        org_id="test-org-id",
    )
    headers_no_body = auth.sign(
        method="POST",
        path="/main/api/v2/mining/rigs/status2",
        query="",
        body="",
        timestamp=1234567890000,
        nonce="test-nonce-uuid",
    )
    headers_with_body = auth.sign(
        method="POST",
        path="/main/api/v2/mining/rigs/status2",
        query="",
        body='{"rigId":"rig1","action":"START"}',
        timestamp=1234567890000,
        nonce="test-nonce-uuid",
    )
    sig_no_body = headers_no_body["X-Auth"].split(":")[1]
    sig_with_body = headers_with_body["X-Auth"].split(":")[1]
    assert sig_no_body != sig_with_body


def test_sign_deterministic():
    """Same inputs produce same signature."""
    auth = NiceHashAuth(
        api_key="key",
        api_secret="secret",
        org_id="org",
    )
    h1 = auth.sign("GET", "/path", "", "", 1000, "nonce")
    h2 = auth.sign("GET", "/path", "", "", 1000, "nonce")
    assert h1["X-Auth"] == h2["X-Auth"]


def test_auth_flow_sets_headers():
    """auth_flow should set all required headers on the request."""
    auth = NiceHashAuth(api_key="key", api_secret="secret", org_id="org")
    request = httpx.Request("GET", "https://api2.nicehash.com/main/api/v2/time")
    flow = auth.auth_flow(request)
    signed_request = next(flow)
    assert "X-Auth" in signed_request.headers
    assert "X-Time" in signed_request.headers
    assert "X-Nonce" in signed_request.headers
    assert "X-Organization-Id" in signed_request.headers
    assert "X-Request-Id" in signed_request.headers
