---
description: Show contracts this team owns or consumes
---

# Team Contracts

Show contract state for the current team session.

## Process

1. Read `.state/session-<id>.json` to get `team_id` and `program_id`.
2. Call MCP `list_contracts(program_id)`.
3. For each contract, determine: are we owner, subscriber, or neither?
4. For subscribed: also check `accepted_version` vs current `version` to flag staleness.

## Output

```
Team: api · Program: crm-saas

Owned (this team is the source of truth):
| Name | Version | Status | Subscribers |
|---|---|---|---|
| orders-api | 2 | proposed | web (v1, stale), billing (v2, current) |

Subscribed (this team depends on these contracts):
| Name | Owner | Current Version | Accepted | Status |
|---|---|---|---|---|
| auth-jwt | auth | 1 | 1 | current |
```
