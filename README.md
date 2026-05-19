# ProjectTeam

A Claude Code plugin that turns one request into a small dev team: planner, contrarian plan reviewer, coder (TDD), integrator, four parallel QA agents, debugger. Multiple terminals on the same repo coordinate through an SQLite-backed MCP server. The orchestrator brainstorms with you up front, so the planner is anchored on real intent, not a one-line reconstruction.

## Install (Windows / PowerShell 5.1+)

```powershell
git clone https://github.com/Shen00005/Project-team.git
cd Project-team
.\install.ps1
```

The script copies the plugin into `~/.claude/plugins/cache/local/projectteam/1.0.0/`, registers it in the local marketplace, pip-installs the Python MCP server, registers it via `claude mcp add -s user`, and verifies the registration. Restart Claude Code after the script finishes.

Linux and macOS install scripts aren't written yet. The plugin layout is platform-agnostic, only the install script needs porting. PRs welcome.

## Use

```
/pt Add a CLI flag --json to the export command
```

Orchestrator brainstorms with you, classifies intent, dispatches the planner, shows you the plan, runs the reviewer, asks about design-level findings, dispatches the coder, runs the integrator, fans out four QA agents in parallel. When done you get a branch name, commit range, and test status.

```
/pt Fix the flaky test in src/billing/test_invoices.py
```

Routes straight to the debugger, skips planning.

```
@pt-plan-reviewer Take another pass at docs/plans/2026-05-15-oauth.md
```

Single specialist, no pipeline.

## Flags

| Flag | Effect |
|---|---|
| `--skip-brainstorm` | Use the raw request as intent. Mechanical tasks only. |
| `--iplan` | Force the interactive decision skill after brainstorming. |
| `--skip-iplan` | Skip even if architecture forks remain. |
| `--skip-review` | Skip plan review. |
| `--skip-qa` | Skip the QA fan-out. |
| `--from <phase>` | Start at a later phase, assuming prior artefacts exist. |
| `--team <name> --program <name>` | Run inside a multi-team program. |

## Pipeline

```
brainstorm -> [iplan?] -> plan -> plan-review -> impl -> integrator-merge -> qa -> done
                                        |                                    |
                                        v APPROVED_WITH_FIXES                v FAIL_FIXABLE
                                   pt-debugger (plan-fix)               pt-debugger (bug-fix)
                                        |                                    |
                                        v                                    v
                                   re-review                             re-qa
```

The first two steps run with you, in the main session. Brainstorming captures success criteria. iplan (conditional) walks you through 2 to 4 architectural forks one at a time. Both anchor every downstream agent. The planner writes from them, it doesn't re-litigate.

## Components

| Name | Type | Role |
|---|---|---|
| `pt` | skill | orchestrator |
| `iplan` | skill | interactive decision walk-through |
| `programdirector` | skill | multi-team decomposer |
| `pt-planner` | subagent | spec, plan, implementation notes |
| `pt-plan-reviewer` | subagent | contrarian review, two findings minimum |
| `pt-coder` | subagent | one task, TDD |
| `pt-integrator` | subagent | worktrees, merges, post-merge verify |
| `pt-debugger` | subagent | root-cause fixes, plan fixes, conflict resolution |
| `pt-qa-functional/edge-case/integration/quality` | subagents | four parallel QA passes |
| `pt-decomposer`, `pt-contract-author`, `pt-contract-reviewer` | subagents | program-level helpers |
| `projectteam-mcp` | MCP server | cross-terminal state (stdio + SQLite) |

3 skills, 12 subagents, 1 MCP server.

## Multi-team mode

`/programdirector <goal>` decomposes a larger goal into N teams with dependencies and contracts, then writes a `.ps1` activation script. Run it and N terminals open, each running `/pt --team <name> --program <name>`. They coordinate via the MCP server: pending dependencies block downstream teams, contract version bumps notify consumers, locks prevent two teams from merging to `main` simultaneously.

## Model tiers

Defaults in `skills/pt/references/model-selection.md`. Plan review gets Opus + extended thinking. Planning and code-quality QA get Opus. Implementation and routine QA get Sonnet. Mechanical lookups get Haiku. When uncertain, pick one tier up.

## Limitations

- Subagents can't dispatch subagents (Claude Code constraint). All fan-out is in the orchestrator.
- Background dispatch is unreliable for write-heavy work. Plan, review, QA run in background; impl, merge, debug run foreground and block the orchestrator until they return. Press Esc to interrupt.
- MCP is local only. SQLite at `~/.claude/projectteam.db`. Cross-machine coordination is a v3 problem.
- A full feature run touches 3 to 6 subagents, sometimes 4 in parallel for QA. Expect $1 to $5 per feature.
- Windows install only right now.

## Uninstall

```powershell
.\uninstall.ps1
```

Removes the plugin cache, removes entries from `installed_plugins.json` and `settings.json`, pip-uninstalls the MCP package. Leaves `~/.claude/projectteam.db` in place.

## Changelog

- **v1.0.0** (2026-05-19). First public release. Orchestrator with interactive brainstorming, planner, contrarian plan-reviewer (≥2 findings or rejected), coder with TDD, integrator for worktrees and merges, debugger, four parallel QA agents (functional, edge-case, integration, code-quality), iplan skill for 2-to-4 architectural decision walk-through, Program Director for multi-team decomposition with contracts and dependencies, SQLite-backed MCP server for cross-terminal coordination.

## License

MIT. See [LICENSE](LICENSE).
