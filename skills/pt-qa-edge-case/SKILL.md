---
name: pt-qa-edge-case
description: Use when the user types /pt-qa-edge-case to dispatch a ProjectTeam QA edge-case agent directly. Finds what breaks under unusual input or state. Read-only on code.
---

# pt-qa-edge-case

Dispatch a `projectteam:pt-qa-edge-case` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-qa-edge-case",
  prompt="<implementation file paths, feature description, and any known edge cases to focus on>"
)
```

The prompt must be self-contained — include the code paths and a description of what the feature is supposed to do.
