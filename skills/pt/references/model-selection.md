# Model Selection Reference

Single source of truth for which model tier to use per dispatched subagent.

## Tiers

| Tier | Model | Agent-tool arg | When |
|---|---|---|---|
| xhigh | claude-opus-4-7 + extended thinking | `model: "opus"` + prompt directive | Plan review, hardest debug, conflict resolution |
| high | claude-opus-4-7 | `model: "opus"` | Planning, integration QA, code-quality QA |
| mid | claude-sonnet-4-6 | `model: "sonnet"` | Impl, functional/edge-case QA, routine merges |
| low | claude-haiku-4-5-20251001 | `model: "haiku"` | Worktree setup, mechanical lookups |

## Phase defaults

| Phase | Subagent | Tier |
|---|---|---|
| Plan | pt-planner | high |
| Plan review | pt-plan-reviewer | xhigh |
| Implementation (per task) | pt-coder | mid → high based on scope |
| Integrator setup | pt-integrator | low |
| Integrator merge | pt-integrator | mid; high if conflict classification needed |
| QA functional | pt-qa-functional | mid |
| QA edge-case | pt-qa-edge-case | mid |
| QA integration | pt-qa-integration | high |
| QA code-quality | pt-qa-quality | high |
| Debug triage | pt-debugger | high |
| Debug fix | pt-debugger | mid (high for cross-cutting) |
| Conflict resolution | pt-debugger | xhigh |

## Decision rules for pt-coder

1. 1 file, fully-specified mechanical → mid
2. 1 file with ambiguity OR 2-3 files integration → mid
3. Cross-cutting / architectural touch / multiple modules → high
4. When uncertain → one tier up

## xhigh effort directive

When dispatching at `xhigh`, include in the prompt:

> "Think extensively and use extended reasoning. This is judgment-heavy work and worth taking time on."

## Cost note for the orchestrator

A typical 5-task feature pipeline runs roughly:
- 1× pt-planner (high) + 1× pt-plan-reviewer (xhigh) — ~$5-10
- 5× pt-coder (mid average) — ~$3-8
- 1× pt-integrator (mid) — ~$1-2
- 4× pt-qa-* in parallel — ~$5-10
- Possibly 1× pt-debugger (mid) — ~$1-3

Total: $15-35 for a clean run, double on failure-and-retry. Show this to the user before kicking off.
