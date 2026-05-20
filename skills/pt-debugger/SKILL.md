---
name: pt-debugger
description: Use when the user types /pt-debugger to dispatch a ProjectTeam debugger agent directly. Handles bug-fix, plan-fix, and conflict-resolution modes.
---

# pt-debugger

Dispatch a `projectteam:pt-debugger` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-debugger",
  prompt="<bug description or failing test output, relevant file paths, mode (bug-fix / plan-fix / conflict-resolution), and any context needed to reproduce>"
)
```

The prompt must be self-contained — include error messages, stack traces, file paths, and reproduction steps.
