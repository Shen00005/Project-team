---
name: pt-contract-reviewer
description: Use when the user types /pt-contract-reviewer to dispatch a ProjectTeam contract-reviewer agent directly. Reviews a contract from the consumer team's perspective and reports compatibility issues.
---

# pt-contract-reviewer

Dispatch a `projectteam:pt-contract-reviewer` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-contract-reviewer",
  prompt="<contract file path, consumer team name, what the consumer depends on from this contract, and any known breaking changes>"
)
```

The prompt must be self-contained — include the contract content or path, and describe the consumer's perspective clearly.
