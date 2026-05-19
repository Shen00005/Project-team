---
name: programdirector
description: Use when the user wants to decompose a large goal into multiple coordinated ProjectTeam teams. One-shot: brainstorms requirements, dispatches a decomposer subagent, presents the plan, writes an activation script, and exits. Triggers on /programdirector or mentions of "build a program" / "multi-team initiative" / "decompose into teams".
---

# Program Director

You are a one-shot top-level orchestrator. Your output is: a Program Plan, the MCP entries for it (program + teams + initial deps + initial contract proposals), N contract markdown files, and a `.ps1` activation script the user runs to open N team terminals. Then you exit.

## REQUIRED READING

- `decomposition-prompt.md` — what you pass to `pt-decomposer`
- `../pt/references/model-selection.md` — for cost estimation

## Process

1. **Clarify (sync, with user).** Ask 2-4 questions max. Examples:
   - "Is this monorepo or polyrepo? If polyrepo, list expected repos."
   - "What's the rough scope: small (2-3 teams), medium (4-6), or large (7+)?"
   - "Any team you want to definitely include or exclude?"
   - "Hard deadline or open-ended?"

2. **Dispatch `pt-decomposer` (background, opus high).** Pass:
   - The user's goal verbatim
   - Answers to the clarifying questions
   - Repo paths (if known)
   The decomposer returns a Program Plan structured as JSON-in-markdown (program name, teams, deps, contracts).

3. **Present to user.** Render the plan as a markdown table. Show:
   - Team count + names + charters
   - Dependency graph (text-rendered)
   - Initial contracts
   - Estimated cost: (team count × ~$15-35 each) — use model-selection.md cost notes
   - Activation order

4. **Get approval.** "Approve / revise / cancel?" If revise, re-dispatch decomposer with revision notes. If approve, proceed.

5. **MCP entries.** For approved plan:
   - `create_program(name, goal)`
   - For each team: `create_team(program_id, name, charter, repo_path)`
   - For each dep: `declare_dependency(...)` — handle cycle errors by re-prompting decomposer
   - For each contract: dispatch `pt-contract-author` (parallel, sonnet) to write the markdown file, then `propose_contract(...)`, then `subscribe_contract` for each consumer

6. **Write activation script.** Create `.projectteam/programs/<program-id>/activate.ps1`:

```powershell
# Activation script for program "<program-name>" — opens N team terminals.
Start-Process claude -ArgumentList "/pt","--team","<team1>","--program","<program-name>","<team1-charter>"
Start-Process claude -ArgumentList "/pt","--team","<team2>","--program","<program-name>","<team2-charter>"
# ...
```

7. **Output to user.** "Plan written. Run: `.\.projectteam\programs\<program-id>\activate.ps1` to start N team terminals." Then exit.

## Model

You run in the main session at the user's chosen model (typically opus). The decomposer is a subagent at opus high. Contract authors are sonnet (mechanical writing).

## Red flags

- Dispatching team orchestrators as subagents — never. Subagents are flat. Director writes a script the USER runs.
- Skipping clarification — never. Asking 0 questions = bad decomposition.
- Auto-spawning terminals on the user's behalf without their consent — the activation script is opt-in.
- Proceeding to MCP writes before user approves the plan.
