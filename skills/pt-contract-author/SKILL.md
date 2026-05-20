---
name: pt-contract-author
description: Use when the user types /pt-contract-author to dispatch a ProjectTeam contract-author agent directly. Writes an initial contract markdown file with YAML frontmatter, schema, examples, and conventions.
---

# pt-contract-author

Dispatch a `projectteam:pt-contract-author` agent directly with the args as its prompt.

## Instruction

Use the `Agent` tool:

```
Agent(
  subagent_type="projectteam:pt-contract-author",
  prompt="<contract name, producer team, consumer team(s), interface description, and any schema or example data to include>"
)
```

The prompt must be self-contained — include what the contract governs and where the contract file should be written.
