# NiceHash MCP Server Design

## Overview

MCP server for NiceHash's REST API, focused on miner-only functionality. Uses Python FastMCP with `from_openapi()` to auto-generate tools from NiceHash's OpenAPI specs. Auth via HMAC-SHA256 signing with env vars.

## Scope

~63 REST endpoints from 4 OpenAPI specs (extracted from HAR file):

- **Main API** (main-rest-openapi.json) - Accounting, balances, deposits, withdrawals, auto-withdraw, auto-convert, mining algorithms/markets, currencies, fees
- **Rig API** (rig-rest-openapi.json) - Rig management, workers, stats, payouts, groups, rig actions, earnings
- **Rig Management API** (rigmanagement-rest-openapi.json) - Mining address
- **Front API** (api-front-rest-openapi.json) - Server time, health check

### Excluded

- **Hashpower Orders API** - Buyer-only, not miner-relevant
- **WebSocket API** - Streaming doesn't map to MCP tools
- **17 non-miner endpoints** from Main/Front APIs: exchange trades, easy mining withdrawals, hashpower transactions, travel rule, virgin UTXOs, consolidation, admin invoices, media, org enums, system flags

## Architecture

### Auth Layer (`auth.py`)

Custom `httpx.Auth` subclass implementing NiceHash HMAC-SHA256 signing:

- Headers: `X-Time` (ms timestamp), `X-Nonce` (UUID), `X-Organization-Id`, `X-Auth` (key:signature)
- Signature input: `key \0 timestamp \0 nonce \0 \0 org_id \0 \0 method \0 path \0 query \0 body`
- Credentials from env vars: `NICEHASH_API_KEY`, `NICEHASH_API_SECRET`, `NICEHASH_ORG_ID`

### Server (`server.py`)

1. Load each OpenAPI spec JSON file
2. Filter out excluded endpoints by path
3. Create `httpx.AsyncClient` with NiceHash auth and base URL `https://api2.nicehash.com`
4. Use `FastMCP.from_openapi()` for each spec to generate tools
5. Combine into single MCP server via `FastMCP.compose()`
6. Run server

### File Structure

```
nicehash-mcp/
├── openapi-specs/
│   ├── main-rest-openapi.json
│   ├── api-front-rest-openapi.json
│   ├── rig-rest-openapi.json
│   └── rigmanagement-rest-openapi.json
├── src/
│   └── nicehash_mcp/
│       ├── __init__.py
│       ├── server.py
│       └── auth.py
├── pyproject.toml
└── .env.example
```

### Base URLs per Spec

Each spec's endpoints have different path prefixes on the NiceHash API:

- Main API: `https://api2.nicehash.com/main`
- Rig API: `https://api2.nicehash.com/rig`
- Rig Management API: `https://api2.nicehash.com/rigmanagement`
- Front API: `https://api2.nicehash.com`

### Configuration

Environment variables:
- `NICEHASH_API_KEY` (required for private endpoints)
- `NICEHASH_API_SECRET` (required for private endpoints)
- `NICEHASH_ORG_ID` (required for private endpoints)
- `NICEHASH_API_BASE_URL` (optional, defaults to `https://api2.nicehash.com`)
