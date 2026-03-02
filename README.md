# NiceHash MCP Server

MCP server for the NiceHash mining API. Exposes 57 miner-focused tools covering account balances, mining rigs, payouts, withdrawals, auto-withdraw, auto-convert, and more.

Built with [FastMCP](https://github.com/jlowin/fastmcp) and auto-generated from NiceHash's OpenAPI specifications.

## Tools

| Category | Tools | Examples |
|----------|-------|---------|
| **Accounting** | 15 | `getAllAccountBalances`, `getTransactions`, `submitWithdrawal` |
| **Mining Rigs** | 23 | `getRigs2`, `getRig2`, `updateRigsStatus2`, `getActiveWorkers`, `getRigsPayouts` |
| **Auto Withdraw** | 7 | `createAutoWithdrawJob`, `editAutoWithdrawJob`, `getAutoWithdrawJobs` |
| **Auto Convert** | 7 | `addAutoConvertRule`, `getAutoConvertRules`, `getAvailableAutoConvertCurrencies` |
| **Public/System** | 5 | `serverTime`, `getCurrencyDetailList`, `getMiningAlgorithmDetailList` |

## Setup

### Prerequisites

- Python 3.11+
- NiceHash API key with mining permissions ([create one here](https://www.nicehash.com/my/settings/keys))

### Install

```bash
git clone https://github.com/ianmcvann/nicehash-mcp.git
cd nicehash-mcp
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Configure

Create a `.env` file (or set environment variables):

```bash
cp .env.example .env
```

Edit `.env` with your NiceHash API credentials:

```
NICEHASH_API_KEY=your-api-key
NICEHASH_API_SECRET=your-api-secret
NICEHASH_ORG_ID=your-org-id
```

### Run

```bash
nicehash-mcp
```

## Claude Code Integration

Add to `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "nicehash": {
      "command": "/path/to/nicehash-mcp/.venv/bin/nicehash-mcp",
      "env": {
        "NICEHASH_API_KEY": "your-api-key",
        "NICEHASH_API_SECRET": "your-api-secret",
        "NICEHASH_ORG_ID": "your-org-id"
      }
    }
  }
}
```

## Claude Desktop Integration

Add to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "nicehash": {
      "command": "/path/to/nicehash-mcp/.venv/bin/nicehash-mcp",
      "env": {
        "NICEHASH_API_KEY": "your-api-key",
        "NICEHASH_API_SECRET": "your-api-secret",
        "NICEHASH_ORG_ID": "your-org-id"
      }
    }
  }
}
```

## Development

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

## API Coverage

This server covers the miner-relevant portions of the NiceHash API v2:

- **Main API** - Accounting, balances, deposits, withdrawals, auto-withdraw, auto-convert, currencies, algorithms, markets
- **Rig API** - Rig management, workers, stats, payouts, groups, rig actions, earnings history
- **Rig Management API** - Mining address
- **Front API** - Server time, health check

Excluded (not relevant for miners): hashpower order marketplace, exchange trading, WebSocket streams, travel rule compliance, org admin endpoints.

## License

MIT
