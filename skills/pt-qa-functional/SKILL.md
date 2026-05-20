---
name: pt-qa-functional
description: Use when the user types /pt-qa-functional to dispatch a ProjectTeam QA functional agent directly. Verifies every user-facing claim in the spec is correctly implemented. Read-only on code.
---

# pt-qa-functional

Dispatch a `projectteam:pt-qa-functional` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-qa-functional",
  prompt="<spec file path or spec content, implementation file paths, and what feature/scope to verify>"
)
```

The prompt must be self-contained — include the spec and the code paths to inspect.
