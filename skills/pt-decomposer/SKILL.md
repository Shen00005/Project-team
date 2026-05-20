---
name: pt-decomposer
description: Use when the user types /pt-decomposer to dispatch a ProjectTeam decomposer agent directly. Returns a structured JSON program plan with teams, dependencies, and initial contracts.
---

# pt-decomposer

Dispatch a `projectteam:pt-decomposer` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-decomposer",
  prompt="<high-level goal description, repo path, tech stack, and any constraints on team structure>"
)
```

The prompt must be self-contained — include the goal and enough context about the codebase for the agent to produce a realistic decomposition.
