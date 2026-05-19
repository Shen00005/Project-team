# Dispatch Recipes

Concrete Agent-tool calls per phase. Always uses the named subagent type from the `pt-*` agents directory.

## pt-planner (background)

```
Agent({
  description: "Plan <feature>",
  subagent_type: "pt-planner",
  model: "opus",
  run_in_background: true,
  prompt: <<TEMPLATE>>
})
```

TEMPLATE:
```
State file: .state/session-<sid>.json
Request: <user request, including any state.user_notes>
Skip flags: <list>

Produce: spec, plan, and implementation design notes. The orchestrator has
already run superpowers:brainstorming with the user; state.brainstorm_summary
contains the captured intent. Use it as the anchor and SKIP your own
brainstorming step. Run superpowers:writing-plans (preloaded) to produce
the plan. Append implementation design notes (interfaces, data flow, edge
cases, perf, test seams) to the plan file. Write spec_path and plan_path
into state.

Heartbeat the MCP server with phase="plan" on entry and "plan-done" before
returning.

Status to return: READY | NEEDS_USER_INPUT (with question).
```

## pt-plan-reviewer (background)

Same shape, `subagent_type: "pt-plan-reviewer"`, prompt references `spec_path` and `plan_path` from state. Returns `APPROVED | APPROVED_WITH_FIXES | REJECTED` with findings.

## pt-coder serial (foreground)

```
Agent({
  description: "Implement Task <N>: <name>",
  subagent_type: "pt-coder",
  model: "sonnet" | "opus",
  run_in_background: false,
  prompt: <<TEMPLATE>>
})
```

TEMPLATE:
```
State file: .state/session-<sid>.json
Plan file: <plan_path>
Task: <full task text from plan, including all steps>
Branch: <state.integration_branch>
Worktree: <repo root> (if serial) OR .worktrees/<sid>/<task-id>/ (if parallel)
Model tier: <tier>

Implement exactly the task. Use the test-driven-development and
subagent-driven-development (implementer half) skills preloaded.

Heartbeat with phase="impl-task-<N>" on entry, "impl-task-<N>-done" before
returning.

Status to return: DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT.
```

## pt-coder parallel batch (foreground, multi-call)

Dispatch up to 4 Agent calls in **one message**. Each gets its own worktree path. Wait for all to return, then dispatch pt-integrator merge.

## pt-integrator setup (foreground)

```
Agent({
  description: "Set up worktrees for batch <N>",
  subagent_type: "pt-integrator",
  model: "haiku",
  prompt: "Mode: setup. Tasks: <list of task_ids>. Integration branch: <state.integration_branch>. Create one worktree per task at .worktrees/<sid>/<task-id> on branch pt/<sid>/<task-id>. Update state.worktrees. Heartbeat with phase='integrator-setup'."
})
```

## pt-integrator merge (foreground)

Mode: `merge`. Pass list of branches in dependency order. Subagent merges sequentially, runs full test suite after each, returns `NEEDS_DEBUGGER` on semantic conflicts (orchestrator then runs pt-debugger and re-invokes Integrator).

## pt-debugger (foreground)

```
Agent({
  description: "Debug <issue>",
  subagent_type: "pt-debugger",
  model: "opus" | "sonnet",
  prompt: "Failure: <description>. Use systematic-debugging skill preloaded. Triage first, then fix. If N independent failures, do them sequentially (you cannot dispatch other subagents). Heartbeat phases."
})
```

In conflict-resolution mode, pass the conflicting commits and the conflict diff.

## pt-qa-* parallel (background, multi-call)

Dispatch all 4 QA subagents in **one message** with `run_in_background: true`. Each gets spec, plan, and commit range.

```
Agent({description: "QA functional", subagent_type: "pt-qa-functional", model: "sonnet", run_in_background: true, prompt: ...}),
Agent({description: "QA edge-case", subagent_type: "pt-qa-edge-case", model: "sonnet", run_in_background: true, prompt: ...}),
Agent({description: "QA integration", subagent_type: "pt-qa-integration", model: "opus", run_in_background: true, prompt: ...}),
Agent({description: "QA code-quality", subagent_type: "pt-qa-quality", model: "opus", run_in_background: true, prompt: ...})
```

Wait for all 4 notifications. Consolidate findings. Verdict per QA-Lead policy.
