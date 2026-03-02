# tests/test_server.py
import pytest
from fastmcp import Client

from nicehash_mcp.server import create_server


@pytest.mark.asyncio
async def test_server_has_tools():
    """Server should have tools generated from OpenAPI specs."""
    server = create_server()
    async with Client(server) as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools]
    assert len(tool_names) > 0


@pytest.mark.asyncio
async def test_server_has_accounting_tools():
    """Server should have accounting-related tools."""
    server = create_server()
    async with Client(server) as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools]
    has_balance = any("balance" in name.lower() or "accounts" in name.lower() for name in tool_names)
    assert has_balance, f"No balance tool found in: {tool_names[:10]}..."


@pytest.mark.asyncio
async def test_server_has_mining_tools():
    """Server should have mining rig tools."""
    server = create_server()
    async with Client(server) as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools]
    has_mining = any("mining" in name.lower() or "rig" in name.lower() for name in tool_names)
    assert has_mining, f"No mining tool found in: {tool_names[:10]}..."


@pytest.mark.asyncio
async def test_server_excludes_exchange_tools():
    """Server should NOT have exchange trading tools."""
    server = create_server()
    async with Client(server) as client:
        tools = await client.list_tools()
    tool_names = [t.name for t in tools]
    exchange_tools = [n for n in tool_names if "exchange" in n.lower() and "rate" not in n.lower()]
    assert exchange_tools == [], f"Unexpected exchange tools: {exchange_tools}"
