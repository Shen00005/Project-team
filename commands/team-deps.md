---
description: Show this session's pending and satisfied dependencies
---

# Team Deps

Show the dependency state for the current team session.

## Process

1. Read `.state/session-<id>.json` to get `team_id`. If absent, error: "not in a team session."
2. Call MCP `list_pending_dependencies(team_id)` → render as a table.
3. Also call `list_outgoing_dependencies(team_id)` — show "outgoing deliveries" (other teams waiting on us).

## Output

```
Team: api (in program crm-saas)

Pending (this team is waiting on):
| Capability | From | Description | Declared |
|---|---|---|---|
| jwt-issuance-v1 | auth | issue JWT for /me | 5m ago |

Provided by us (other teams waiting on us):
| Capability | To | Status | Description |
|---|---|---|---|
| orders-endpoints-v1 | web | pending | POST /api/v1/orders |
| orders-endpoints-v1 | billing | pending | (same — multiple consumers) |
```
