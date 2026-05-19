# Multi-Team Handoff

When this session is part of a program (`--program` flag was set), you have access to extra MCP tools and conventions.

## Discovery

- `list_sessions_by_program(program_id)` — every team session under this program
- `get_team_board(program_id)` — high-level grid view
- `list_teams(program_id)` — your peers
- `read_messages(session_id)` — pull any pending notes from other teams (heartbeat-time)

## When to message another team

Send a message via `send_message(from_session, to_session, body)` when:
- You just satisfied a dependency they declared
- You bumped a contract version they consume
- You hit a blocker that requires their input
- You finished work that affects them

The receiving session reads its inbox on phase transitions and at user-initiated `/team-board` checks.

## When to claim a resource

Always claim `("branch", "main")` (program-scoped) before merging to main. Release after merge. This serializes simultaneous merges across teams.

## What the user sees

The user can run `/team-board` from any terminal to see all teams in the program. They can also run `/team-deps` and `/team-contracts` (v0.3+) from this session.
