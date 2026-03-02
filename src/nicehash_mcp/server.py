# src/nicehash_mcp/server.py
"""MCP server that auto-generates tools from NiceHash OpenAPI specs."""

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
            validate_output=False,
        )
        main_server.mount(sub_server)

    return main_server


def main():
    server = create_server()
    server.run()


if __name__ == "__main__":
    main()
