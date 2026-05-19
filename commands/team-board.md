---
description: Show the multi-team status board for a program
---

# Team Board

You are rendering the status board for a ProjectTeam program.

## Process

1. If the user passed an argument, treat it as the program name. Otherwise:
   - Read the current session's state file at `.state/session-<id>.json` (if running inside a team session) to get `program_id`.
   - Or call MCP `list_programs(status="active")` and ask the user which one.
2. Call MCP `get_team_board(program_id)`.
3. Render a markdown table with columns: Team | Status | Phase | Repo | Charter (truncated).
4. Below the table, call `list_sessions_by_program(program_id)` and show: total active sessions, oldest heartbeat age.
5. If v0.3+: also call `list_pending_dependencies` per team and add a Blockers column. If v0.3+: list contracts via `list_contracts(program_id)`.

## Output format

```
Program: <name>  (id: <program_id>)

| Team | Status | Phase | Repo | Charter |
|---|---|---|---|---|
| api | active | impl | D:/crm/api | own the REST API |
| web | blocked | plan | D:/crm/web | React frontend |
| auth | complete | done | D:/crm/auth | JWT issuance + refresh |
| billing | inactive | — | — | Stripe integration |

4 teams · 2 active sessions · oldest heartbeat 18s ago
```

Do NOT modify any state. This is a read-only view.
