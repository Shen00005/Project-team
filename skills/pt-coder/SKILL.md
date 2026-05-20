---
name: pt-coder
description: Use when the user types /pt-coder to dispatch a ProjectTeam coder agent directly. Writes tests, writes code, runs tests, commits. Follows TDD.
---

# pt-coder

Dispatch a `projectteam:pt-coder` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-coder",
  prompt="<the implementation task description, relevant file paths, spec or plan content, and any constraints>"
)
```

The prompt must be self-contained — include file paths, the spec/plan to implement, and any conventions the agent needs to follow.
