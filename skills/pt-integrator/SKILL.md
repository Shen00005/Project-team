---
name: pt-integrator
description: Use when the user types /pt-integrator to dispatch a ProjectTeam integrator agent directly. Handles worktrees, merging branches, and post-merge verification.
---

# pt-integrator

Dispatch a `projectteam:pt-integrator` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-integrator",
  prompt="<mode (setup / merge), branch names, integration branch, repo path, and any merge conflict context>"
)
```

The prompt must be self-contained — include branch names, target branch, and what verification should happen after merge.
