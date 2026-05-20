---
name: pt-qa-integration
description: Use when the user types /pt-qa-integration to dispatch a ProjectTeam QA integration agent directly. Verifies the implementation plays nicely with existing callers and the rest of the system. Read-only on code.
---

# pt-qa-integration

Dispatch a `projectteam:pt-qa-integration` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-qa-integration",
  prompt="<implementation file paths, list of known callers or dependent modules, and what integration surface to check>"
)
```

The prompt must be self-contained — include which modules interact with the changed code.
