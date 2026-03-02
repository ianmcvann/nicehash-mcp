# NiceHash MCP Server Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an MCP server that exposes ~63 NiceHash miner-focused REST API endpoints as MCP tools using FastMCP's OpenAPI auto-generation.

**Architecture:** Load 4 OpenAPI spec JSON files, filter out non-miner endpoints, create authenticated httpx clients per spec, auto-generate MCP tools via `FastMCP.from_openapi()`, compose into a single server.

**Tech Stack:** Python 3.11+, FastMCP, httpx, HMAC-SHA256 auth

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/nicehash_mcp/__init__.py`
- Create: `.env.example`

**Step 1: Create pyproject.toml**

```toml
[project]
name = "nicehash-mcp"
version = "0.1.0"
description = "MCP server for NiceHash miner API"
requires-python = ">=3.11"
dependencies = [
    "fastmcp>=2.0.0",
    "httpx>=0.27.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**Step 2: Create package init**

```python
# src/nicehash_mcp/__init__.py
```

**Step 3: Create .env.example**

```
NICEHASH_API_KEY=your-api-key
NICEHASH_API_SECRET=your-api-secret
NICEHASH_ORG_ID=your-org-id
```

**Step 4: Install dependencies**

Run: `cd /home/ianmcvann/nicehash-mcp && pip install -e ".[dev]"`
Expected: Successfully installed fastmcp, httpx, etc.

**Step 5: Commit**

```bash
git init
git add pyproject.toml src/nicehash_mcp/__init__.py .env.example
git commit -m "feat: project scaffolding with fastmcp dependency"
```

---

### Task 2: HMAC-SHA256 Auth Module

**Files:**
- Create: `src/nicehash_mcp/auth.py`
- Create: `tests/test_auth.py`

**Step 1: Write the failing test**

Test the signing logic against known inputs. The NiceHash demo client signing format is well-documented.

```python
# tests/test_auth.py
import pytest
from nicehash_mcp.auth import NiceHashAuth


def test_sign_request_get():
    """Test HMAC signature generation for a GET request."""
    auth = NiceHashAuth(
        api_key="test-key",
        api_secret="test-secret",
        org_id="test-org-id",
    )
    # Sign a known request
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
    # Verify the signature is a 64-char hex string (SHA256)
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
```

**Step 2: Run test to verify it fails**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_auth.py -v`
Expected: FAIL with ImportError (module doesn't exist yet)

**Step 3: Write the auth module**

```python
# src/nicehash_mcp/auth.py
import hashlib
import hmac
import time
import uuid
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

    def auth_flow(self, request: httpx.Request):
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
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_auth.py -v`
Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/nicehash_mcp/auth.py tests/test_auth.py
git commit -m "feat: HMAC-SHA256 auth module for NiceHash API"
```

---

### Task 3: Filter OpenAPI Specs

**Files:**
- Create: `src/nicehash_mcp/specs.py`
- Create: `tests/test_specs.py`

**Step 1: Write the failing test**

```python
# tests/test_specs.py
import json
from pathlib import Path

import pytest
from nicehash_mcp.specs import load_filtered_specs

SPECS_DIR = Path(__file__).parent.parent / "openapi-specs"


def test_main_spec_excludes_exchange_trades():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/exchange/{id}/trades" not in main_paths


def test_main_spec_excludes_travel_rule():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    travel_paths = [p for p in main_paths if "travelrule" in p]
    assert travel_paths == []


def test_main_spec_excludes_virgin_utxo():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/list/virginUtxo" not in main_paths
    assert "/api/v2/accounting/select/virginUtxo" not in main_paths


def test_main_spec_keeps_balances():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/accounts2" in main_paths


def test_front_spec_excludes_enums():
    specs = load_filtered_specs(SPECS_DIR)
    front_paths = specs["front"]["paths"]
    assert "/api/v2/enum/countries" not in front_paths
    assert "/api/v2/enum/permissions" not in front_paths


def test_front_spec_keeps_time():
    specs = load_filtered_specs(SPECS_DIR)
    front_paths = specs["front"]["paths"]
    assert "/api/v2/time" in front_paths


def test_rig_spec_loaded_fully():
    specs = load_filtered_specs(SPECS_DIR)
    rig_paths = specs["rig"]["paths"]
    assert "/api/v2/mining/rigs2" in rig_paths
    assert "/api/v2/mining/rigs/activeWorkers" in rig_paths


def test_all_four_specs_loaded():
    specs = load_filtered_specs(SPECS_DIR)
    assert set(specs.keys()) == {"main", "front", "rig", "rigmanagement"}
```

**Step 2: Run test to verify it fails**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_specs.py -v`
Expected: FAIL with ImportError

**Step 3: Write the spec loader**

```python
# src/nicehash_mcp/specs.py
import json
from copy import deepcopy
from pathlib import Path

# Paths to exclude from Main API (non-miner endpoints)
MAIN_EXCLUDE = {
    "/api/v2/accounting/depositAddress/ln",
    "/api/v2/accounting/easymining/withdrawal",
    "/api/v2/accounting/exchange/{id}/trades",
    "/api/v2/accounting/hashpower/{id}/transactions",
    "/api/v2/accounting/individual/balance",
    "/api/v2/accounting/list/virginUtxo",
    "/api/v2/accounting/select/virginUtxo",
    "/api/v2/accounting/transition/consolidation",
    "/api/v2/accounting/travelrule/transaction/data",
    "/api/v2/accounting/travelrule/vasps",
    "/api/v2/accounting/travelrule/withheldDeposit/resolve/{id}",
    "/api/v2/accounting/travelrule/withheldDeposit/resolveLightningSHW/{id}",
    "/api/v2/accounting/travelrule/withheldDeposit/resolveSHW/{id}",
    "/api/v2/public/22155d5c/42f7/11ec/81d3/0242ac130003",
    "/api/v2/public/admServiceFee/getInvoice",
    "/media",
}

# Paths to exclude from Front API
FRONT_EXCLUDE = {
    "/api/v2/enum/countries",
    "/api/v2/enum/organisationIndustry",
    "/api/v2/enum/permissions",
    "/api/v2/enum/xchCountries",
    "/api/v2/system/flags",
}

SPEC_FILES = {
    "main": "main-rest-openapi.json",
    "front": "api-front-rest-openapi.json",
    "rig": "rig-rest-openapi.json",
    "rigmanagement": "rigmanagement-rest-openapi.json",
}

EXCLUDE_MAP = {
    "main": MAIN_EXCLUDE,
    "front": FRONT_EXCLUDE,
}


def load_filtered_specs(specs_dir: Path) -> dict[str, dict]:
    """Load OpenAPI specs and filter out non-miner endpoints."""
    result = {}
    for name, filename in SPEC_FILES.items():
        with open(specs_dir / filename) as f:
            spec = json.load(f)

        excludes = EXCLUDE_MAP.get(name, set())
        if excludes:
            spec = deepcopy(spec)
            spec["paths"] = {
                path: ops
                for path, ops in spec["paths"].items()
                if path not in excludes
            }

        result[name] = spec
    return result
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_specs.py -v`
Expected: All 8 tests PASS

**Step 5: Commit**

```bash
git add src/nicehash_mcp/specs.py tests/test_specs.py
git commit -m "feat: OpenAPI spec loader with miner-only endpoint filtering"
```

---

### Task 4: MCP Server Module

**Files:**
- Create: `src/nicehash_mcp/server.py`
- Create: `tests/test_server.py`

**Step 1: Write the failing test**

```python
# tests/test_server.py
import pytest
from nicehash_mcp.server import create_server


@pytest.mark.asyncio
async def test_server_has_tools():
    """Server should have tools generated from OpenAPI specs."""
    server = create_server()
    async with server.client.session.client_session as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools.tools]
    assert len(tool_names) > 0


@pytest.mark.asyncio
async def test_server_has_accounting_tools():
    """Server should have accounting-related tools."""
    server = create_server()
    async with server.client.session.client_session as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools.tools]
    # Check for balance-related tool (operationId from spec)
    has_balance = any("balance" in name.lower() or "accounts" in name.lower() for name in tool_names)
    assert has_balance, f"No balance tool found in: {tool_names[:10]}..."


@pytest.mark.asyncio
async def test_server_has_mining_tools():
    """Server should have mining rig tools."""
    server = create_server()
    async with server.client.session.client_session as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools.tools]
    has_mining = any("mining" in name.lower() or "rig" in name.lower() for name in tool_names)
    assert has_mining, f"No mining tool found in: {tool_names[:10]}..."


@pytest.mark.asyncio
async def test_server_excludes_exchange_tools():
    """Server should NOT have exchange trading tools."""
    server = create_server()
    async with server.client.session.client_session as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools.tools]
    exchange_tools = [n for n in tool_names if "exchange" in n.lower() and "rate" not in n.lower()]
    assert exchange_tools == [], f"Unexpected exchange tools: {exchange_tools}"
```

**Step 2: Run test to verify it fails**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_server.py -v`
Expected: FAIL with ImportError

**Step 3: Write the server module**

```python
# src/nicehash_mcp/server.py
import os
from pathlib import Path

import httpx
from fastmcp import FastMCP

from nicehash_mcp.auth import NiceHashAuth
from nicehash_mcp.specs import load_filtered_specs

# Base URLs per spec (from the OpenAPI servers[0].url field)
SPEC_BASE_URLS = {
    "main": "https://api2.nicehash.com/main",
    "rig": "https://api2.nicehash.com/main",
    "rigmanagement": "https://api2.nicehash.com/main",
    "front": "https://api2.nicehash.com",
}

SPECS_DIR = Path(__file__).parent.parent.parent / "openapi-specs"


def _get_auth() -> NiceHashAuth | None:
    """Create auth from env vars, or None if not configured."""
    api_key = os.environ.get("NICEHASH_API_KEY")
    api_secret = os.environ.get("NICEHASH_API_SECRET")
    org_id = os.environ.get("NICEHASH_ORG_ID")
    if api_key and api_secret and org_id:
        return NiceHashAuth(api_key, api_secret, org_id)
    return None


def create_server() -> FastMCP:
    """Create the NiceHash MCP server with all miner tools."""
    auth = _get_auth()
    specs = load_filtered_specs(SPECS_DIR)

    main_server = FastMCP("NiceHash Miner")

    for name, spec in specs.items():
        base_url = SPEC_BASE_URLS[name]
        client = httpx.AsyncClient(
            base_url=base_url,
            auth=auth,
            headers={"Content-Type": "application/json"},
            timeout=30.0,
        )
        sub_server = FastMCP.from_openapi(
            openapi_spec=spec,
            client=client,
            name=f"NiceHash {name.title()}",
        )
        main_server.mount(sub_server)

    return main_server


def main():
    server = create_server()
    server.run()


if __name__ == "__main__":
    main()
```

**Step 4: Run tests to verify they pass**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/test_server.py -v`
Expected: All 4 tests PASS

**Step 5: Commit**

```bash
git add src/nicehash_mcp/server.py tests/test_server.py
git commit -m "feat: MCP server composing 4 OpenAPI specs into miner tools"
```

---

### Task 5: Entry Point and Configuration

**Files:**
- Modify: `pyproject.toml` (add entry point)
- Modify: `src/nicehash_mcp/__init__.py` (export create_server)

**Step 1: Add console script entry point to pyproject.toml**

Add to `pyproject.toml`:

```toml
[project.scripts]
nicehash-mcp = "nicehash_mcp.server:main"
```

**Step 2: Update __init__.py**

```python
# src/nicehash_mcp/__init__.py
from nicehash_mcp.server import create_server

__all__ = ["create_server"]
```

**Step 3: Reinstall package**

Run: `cd /home/ianmcvann/nicehash-mcp && pip install -e ".[dev]"`
Expected: Successfully installed

**Step 4: Verify entry point works**

Run: `cd /home/ianmcvann/nicehash-mcp && timeout 3 nicehash-mcp 2>&1 || true`
Expected: Server starts (or fails gracefully if no stdin MCP transport)

**Step 5: Commit**

```bash
git add pyproject.toml src/nicehash_mcp/__init__.py
git commit -m "feat: add nicehash-mcp entry point"
```

---

### Task 6: Run Full Test Suite and Verify

**Step 1: Run all tests**

Run: `cd /home/ianmcvann/nicehash-mcp && python -m pytest tests/ -v`
Expected: All tests PASS

**Step 2: List generated tools**

Run: `cd /home/ianmcvann/nicehash-mcp && python -c "
import asyncio
from nicehash_mcp.server import create_server
async def main():
    server = create_server()
    async with server.client.session.client_session as client:
        tools = await client.list_tools()
        for t in sorted(tools.tools, key=lambda x: x.name):
            print(f'{t.name}: {t.description[:80] if t.description else \"\"}'[:100])
        print(f'\nTotal tools: {len(tools.tools)}')
asyncio.run(main())
"`
Expected: ~63 tools listed, no hashpower order or exchange tools

**Step 3: Final commit if any fixes needed**

```bash
git add -A
git commit -m "fix: adjustments from full test run"
```
