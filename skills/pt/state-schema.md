# Per-Session State Schema

Path: `.state/session-<session_id>.json` (gitignored). Owned by the orchestrator.

```json
{
  "session_id": "1715800000000000000",
  "request": "Add OAuth login",
  "brainstorm_summary": "Captured from the orchestrator-level brainstorm step. Multi-paragraph or structured markdown describing success criteria, vision, constraints, exclusions, and any open questions. Anchors every downstream dispatch.",
  "brainstorm_path": "docs/superpowers/brainstorms/2026-05-18-oauth.md",
  "decisions_path": "docs/superpowers/decisions/2026-05-18-oauth.md",
  "intent": "feature",
  "phase": "qa",
  "spec_path": null,
  "plan_path": null,
  "integration_branch": null,
  "worktrees": [],
  "commit_range": null,
  "findings": [],
  "qa_report_path": null,
  "skip_flags": [],
  "active_agent_id": null,
  "user_notes": [],
  "redirect": null
}
```

Worktree entry shape:
```json
{"path": ".worktrees/<sid>/task-3", "branch": "pt/<sid>/task-3", "task_id": "task-3", "status": "active|merged|abandoned"}
```

Cross-session info (other terminals, locks, messages) lives in the MCP DB, not here. This file is your own working memory.
