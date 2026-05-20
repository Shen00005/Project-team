---
name: pt-plan-reviewer
description: Use when the user types /pt-plan-reviewer to dispatch a ProjectTeam plan-reviewer agent directly. Runs a contrarian deep review of a plan + spec before implementation. Classifies findings as DESIGN or FIXABLE.
---

# pt-plan-reviewer

Dispatch a `projectteam:pt-plan-reviewer` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-plan-reviewer",
  prompt="<the plan/spec content or file paths, plus any review focus the user specified>"
)
```

The prompt must be self-contained — include the full plan or the file paths where it lives. The agent reads it cold with no prior context.
