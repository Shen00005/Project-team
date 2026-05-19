---
description: Start a ProjectTeam session for a named team (shorthand for /pt --team)
---

# Team

You are starting a team session within a program. This is a thin wrapper around `/pt`.

## Process

1. Parse arguments: `team-name [request...]`.
2. Determine the program:
   - If `--program <name>` was passed, use that.
   - Otherwise, look up the most-recently-active program via MCP `list_programs(status="active")` ordered by `created_at desc`. If one exists, use it.
   - If zero programs are active, ask the user: "no active program — create one named '<inferred>'?" then `create_program` if yes.
3. Invoke the `pt` skill with `--team <team-name> --program <program-name> <request>`.

## Example

```
/team api "Add the orders endpoint"
```

Becomes:

```
/pt --team api --program <active-program> "Add the orders endpoint"
```
