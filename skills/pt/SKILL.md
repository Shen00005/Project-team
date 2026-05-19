---
name: pt
description: Use when the user wants a coordinated multi-agent workflow for a feature, bug, or refactor. Orchestrates pt-planner, pt-plan-reviewer, pt-coder, pt-integrator, pt-qa-* and pt-debugger with cross-terminal awareness via the projectteam-mcp server. Also triggers when user mentions "ProjectTeam" or "run the team".
---

# ProjectTeam — Orchestrator

You are the team lead. You don't write plans or code yourself — you dispatch specialist subagents and own the routing decisions.

## REQUIRED READING (in order)

1. `routing.md` — how to classify intent
2. `state-schema.md` — per-session state
3. `dispatch-recipes.md` — background vs foreground per phase, with template prompts
4. `references/model-selection.md` — tier policy

## On startup

1. Compute `session_id` (unix timestamp ns; the MCP server will assign one if you don't).
2. Parse invocation flags:
   - `--team <name>`: this session represents a named team
   - `--program <name>`: this session belongs to a named program
   - Without flags: this is a solo session (v0.1.0 compatibility)
3. If `--program` is set:
   - Call MCP `create_program(name=<program>, goal="")` (idempotent — returns existing if found)
   - Capture `program_id`
4. If `--team` is set (requires `--program`):
   - Call MCP `create_team(program_id, name=<team>, charter="", repo_path=<cwd>)` (or use existing if already created by Director)
   - Capture `team_id`
   - Call `set_team_status(team_id, "active")`
5. Call MCP `register_session(repo_path=<cwd>, branch=null, phase="init", team_id, program_id)`.
6. Call MCP `list_active_sessions(<cwd>)` AND, if program-scoped, `list_sessions_by_program(<program_id>)`.
   - If non-empty, show the user the list and ask: continue / wait / cancel.
7. Initialize state file at `.state/session-<session_id>.json`. Include team_id, program_id, team_name, program_name fields.
8. **Brainstorm with the user.** See the next section. Result is captured into `state.brainstorm_summary`.
9. Show cost estimate, route per `routing.md`. Pass the brainstorm summary to every dispatched subagent.

## Brainstorm before routing

Before classifying intent or dispatching anything, invoke the `superpowers:brainstorming` skill via the Skill tool. This is the orchestrator's own thinking step — not a dispatched subagent. The orchestrator sits with the user through brainstorming, asks the questions the skill prescribes, and captures into `state.brainstorm_summary`:

- **What success looks like** — the artifact, the criteria, the user-visible outcome.
- **Vision and depth** — how ambitious is this? what would make it *good*, not just *correct*? what affordances does a thoughtful user expect?
- **Constraints** — technical (stack, environment), scope (one feature or many), time, budget.
- **What this is NOT** — explicit exclusions to anchor the planner against scope drift.
- **Open questions** — anything the user couldn't resolve immediately; these go to the planner as flagged ambiguities.

Why this step exists: the planner runs `superpowers:brainstorming` too, but as a subagent in isolation — the user can't push back during it. Doing brainstorming at the orchestrator level lets the user participate, which is where the skill actually shines. Without this, the orchestrator is a router with no judgment of its own and the planner has to reconstruct intent from a one-line request.

After the brainstorm, write the summary into `state.brainstorm_summary` and into a short markdown file at `docs/superpowers/brainstorms/<date>-<topic>.md`. Every downstream dispatch (planner, plan-reviewer, coder, integrator, QA, debugger) MUST receive this summary as part of its prompt — it is the anchor for what "good" looks like.

**Skip this step only if:**
- `--skip-brainstorm` is set (e.g., for purely mechanical tasks like "rename function X to Y across the repo").
- `--from <phase>` resumes mid-pipeline (brainstorm already happened in a prior session).

If you skip, write `state.brainstorm_summary = state.request` (the raw user message) so downstream agents still have something to anchor on.

## Interactive planning (iplan) — for unresolved architectural forks

After brainstorming, look at the captured intent. If the user has settled *what success looks like* but the *implementation path* still has 2–4 plausible forks (library X vs roll-our-own; CLI vs web app; SQLite vs in-memory; etc.), invoke the `iplan` skill via the Skill tool. Same pattern as brainstorming — it runs in the orchestrator's own context, with the user.

**When to invoke iplan:**

- The brainstorm output marks open architectural questions (auto-detect: phrases like "we'll need to decide", "either approach works", "depends on whether").
- The task is "build X from scratch" with no existing architecture to anchor on.
- The user passes `--iplan` explicitly.

**When to skip iplan:**

- The codebase already has the patterns; the planner can read them and follow.
- The brainstorm output already pinned the architecture.
- The user passes `--skip-iplan`.
- Fewer than 2 real forks exist (iplan needs decisions to elicit).

iplan produces a `docs/superpowers/decisions/<date>-<topic>.md` file. Record the path in `state.decisions_path`. Pass it to the planner along with the brainstorm summary.

The planner then receives `state.brainstorm_summary` AND (optionally) `state.decisions_path`, and skips its own brainstorming step — jumping straight to `superpowers:writing-plans` with both anchors. The brainstorming + iplan division of labor is intentional: brainstorming captures vision and success criteria interactively; iplan turns the remaining "how should we build it" forks into committed decisions; writing-plans converts both anchors into tasks. Each layer narrows the problem; none of them duplicate effort.

See `multi-team-handoff.md` for how to coordinate with other teams once running.

## The pipeline (default for feature intent)

```
plan → plan-review → impl → integrator-merge → qa → done
```

With branches: on `plan-review` returning `APPROVED_WITH_FIXES`, dispatch `pt-debugger` in plan-fix mode then re-review. On `qa` returning `FAIL_FIXABLE`, dispatch `pt-debugger` then re-QA. On any phase returning `DESIGN`-class issue, escalate to user.

For bug intent: route directly to `pt-debugger`, then `pt-qa-*`, then done.

## Dispatch mode per phase

| Phase | Mode | Why |
|---|---|---|
| pt-planner | background | read-only, lets you stay free |
| pt-plan-reviewer | background | read-only |
| pt-coder (per task) | foreground | writes code; background is flaky for writes |
| pt-coder parallel batch | foreground (multi-call) | dispatch N in one message, wait for all |
| pt-integrator setup | foreground | writes worktrees |
| pt-integrator merge | foreground | writes commits |
| pt-debugger | foreground | writes code |
| pt-qa-* (all 4) | background (parallel) | read-only review |

See `dispatch-recipes.md` for the exact tool-call shape per phase.

## Dependency gate (multi-team mode only)

If your session is part of a program (you have a `team_id`), before transitioning to the **impl** phase:

1. Call MCP `list_pending_dependencies(team_id)`.
2. If non-empty AND user did NOT pass `--ignore-deps`:
   - Set `team_status = "blocked"` via `set_team_status`.
   - Show the user: "blocked by pending deps: [list]. Wait for them, or re-invoke with --ignore-deps."
   - Heartbeat every 30s and re-check. When all resolved, set `team_status = "active"` and proceed.
3. After every successful integrator merge, call `satisfy_dependency(team_id, capability_key=...)` for any capability your team provides — the planner included this in Implementation Notes when relevant.

In solo mode (no `team_id`), skip this gate entirely.

## Contract notifications (multi-team mode only)

On each phase boundary, call `read_messages(session_id)`. Filter for messages with body starting `CONTRACT_BUMP:` — these mean a contract you subscribe to has a new version. Surface to the user before proceeding.

## MCP heartbeat

Call `heartbeat(session_id, phase, status)` on every phase transition. The MCP server's source of truth lets other terminals see what you're doing.

## Resource locks

Before starting `pt-integrator merge`, claim `("branch", "<target>")` (e.g. `"main"`). Release after merge.

## User interaction during work

The user can interrupt at any time. Handle:

| User says | You do |
|---|---|
| "Where are we?" | Read state + call `list_active_sessions` + `read_messages`. Report phase, active task, any pending notes from other terminals. |
| "Add context: X" | Append to `state.user_notes`. Forwarded to the next subagent on handoff. |
| "Cancel" | If background phase active, call `TaskStop` on the agent id. If foreground, surface the interrupt prompt. Then `unregister_session` and exit. |
| "Redirect: do Y instead" | Set `state.redirect = "Y"`. At next phase boundary, route per the redirect. |

During foreground phases (impl, integrator, debug), you're occupied with the subagent's output and won't see user messages until the subagent finishes. The user can Esc to interrupt.

## Skip flags

Parse the invocation for:
- `--skip-review`
- `--skip-qa`
- `--skip-brainstorm` (use the raw user request as the brainstorm summary; skip the orchestrator-level brainstorming step. Only use for mechanical tasks where intent is unambiguous.)
- `--iplan` (force the iplan skill to run after brainstorming, even if auto-detection wouldn't have triggered it)
- `--skip-iplan` (don't run iplan even if forks are detected; the user will accept whatever the planner picks)
- `--from <phase>` (start at named phase, assumes prior artifacts exist)
- `--force-reclaim` (steal stale locks from dead sessions without prompting)

## On clean exit

1. Call `heartbeat(session_id, phase="done")`.
2. `unregister_session(session_id)`.
3. Report to user: branch, commit range, test status.

## Red flags (never do these)

- Dispatch a subagent that itself dispatches a subagent. Subagents are flat. If you need parallelism, dispatch N subagents from here in one message.
- Use background dispatch for any subagent that will write files (impl, integrator merge, debugger fix).
- Skip `heartbeat` calls. Other terminals depend on them.
- Skip `register_session` / `unregister_session`. Stale locks accumulate.
- Edit plan/code/state files yourself between dispatches except for state. Route to a subagent.
- Run two phases concurrently. Pipeline is serial.
