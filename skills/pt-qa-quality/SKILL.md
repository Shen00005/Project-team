---
name: pt-qa-quality
description: Use when the user types /pt-qa-quality to dispatch a ProjectTeam QA quality agent directly. Reviews code for cleanliness, maintainability, idiomatic style, and test coverage. Read-only on code.
---

# pt-qa-quality

Dispatch a `projectteam:pt-qa-quality` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-qa-quality",
  prompt="<implementation file paths, language/framework conventions to apply, and any quality focus areas>"
)
```

The prompt must be self-contained — include the files to review and any project-specific style rules.
