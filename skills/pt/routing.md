# Routing Rules

Routing runs AFTER the orchestrator-level brainstorm (see `SKILL.md §Brainstorm before routing`). The brainstorm summary in `state.brainstorm_summary` is your input here, not the raw user message — the brainstorm has already disambiguated intent in most cases. If the brainstorm produced a clear "this is a feature, this is what it does, here's what it isn't", classification should be obvious.

Skip the brainstorm only when `--skip-brainstorm` is set, in which case the raw user message is the input below.

## Intent classification

Read the brainstorm summary (or raw request if `--skip-brainstorm`), match against this table, pick exactly one:

| Signals in user message | Intent | First dispatch |
|---|---|---|
| "add", "build", "implement", "feature", "support for X" | feature | pt-planner |
| "fix", "broken", "failing", "regression", error messages, stack traces | bug | pt-debugger |
| "refactor", "clean up", "restructure" | refactor | pt-planner (treat as feature) |
| Direct subagent reference (`@pt-...`) | direct | that subagent only, no pipeline |
| Ambiguous | ask once, then route normally | — |

## Ambiguity resolution

Ask at most ONE clarifying question. Example: "Is this a new feature or a fix in existing code?" Then commit.

## Skip-flag handling

Parse before classifying. `--from impl` skips plan/review/design — load `plan_path` from state or ask user.

## Multi-team flag parsing

Before classifying intent, scan the invocation for these flags (any order):

| Flag | Meaning |
|---|---|
| `--team <name>` | session belongs to a named team in a program |
| `--program <name>` | session belongs to a named program |
| `--ignore-deps` | skip dependency-pending checks at phase boundaries (v0.3+ only) |

Flags are removed from the message before intent classification. Example:

```
/pt --team api --program crm-saas "Add the orders endpoint"
```

The intent-classification input becomes "Add the orders endpoint".

If `--team` is set without `--program`, error to the user: "team requires --program".
