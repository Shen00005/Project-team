# projectteam-mcp

Stdio MCP server for ProjectTeam cross-session coordination. SQLite-backed.

## Install

```bash
cd ~/.claude/mcp-servers/projectteam-mcp
pip install -e .
```

Then register in `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "projectteam-mcp": {
      "command": "projectteam-mcp"
    }
  }
}
```

## DB location

`~/.claude/projectteam.db` (override with `PROJECTTEAM_DB` env var).

## Tools

8 tools, listed in `server.py`. See `docs/specs/2026-05-15-projectteam-design.md` §9 for the full contract.

## Tests

```bash
python -m pytest tests/ -v
```

11 tests covering session lifecycle, locking, and messaging.
