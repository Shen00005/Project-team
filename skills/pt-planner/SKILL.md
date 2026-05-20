---
name: pt-planner
description: Use when the user types /pt-planner to dispatch a ProjectTeam planner agent directly, skipping the orchestrator. Produces spec, plan, and implementation design notes.
---

# pt-planner

Dispatch a `projectteam:pt-planner` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-planner",
  prompt="<everything the user passed as args, plus any relevant context from the conversation>"
)
```

The prompt must be self-contained — the agent has no memory of this conversation. Include file paths, requirements, constraints, and any decisions already made.
