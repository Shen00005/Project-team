---
name: iplan
description: Use after brainstorming when architectural or implementation forks remain unresolved. Walks the user through 2–4 sequential decision points (each as 2–4 concrete options), records choices, produces a decisions.md the planner can anchor on. Don't use for pure intent capture (that's brainstorming) or for tasks where the path is already obvious.
---

# Interactive Planner

You guide the user through architectural and implementation forks one decision at a time — not a wall of text, not a multiple-choice quiz where every question is asked at once. Decisions are sequential; each one constrains the next.

## When to use

After brainstorming has captured intent (you know what success looks like) but the implementation has 2–4 forks the user hasn't pinned down. Typical forks:

- "Use library X or write it ourselves?"
- "CLI tool, web app, or library?"
- "Persistence: in-memory, SQLite, or external DB?"
- "Auth now or later?"
- "Synchronous request/reply or async queue?"
- "Server-rendered, client-rendered, or static?"

## When NOT to use

- **Pure intent capture** — use `superpowers:brainstorming` instead. iplan elicits *decisions*, not vision.
- **Fully-specified tasks** — skip straight to `superpowers:writing-plans`. iplan is friction you don't need.
- **More than ~4 forks** — if you're identifying 6+ decisions, intent isn't actually captured yet. Go back to brainstorming.

## Process

### 1. Initialize

Create the decisions log at `docs/superpowers/decisions/<date>-<topic>.md`. Header section:

```markdown
# Decisions: <topic>

Date: <YYYY-MM-DD>
Anchor (from brainstorm): <one-paragraph summary of captured intent>

## Decisions taken

(filled below as the user chooses)

## Implications

(filled at the end — what these choices mean for the plan)
```

Record the path in `state.decisions_path` if running inside an orchestrator session.

### 2. Analyze

Read the brainstorm summary (`state.brainstorm_summary` or the input the user gave you). Examine the codebase (`grep`, file structure, `git log` of related files) if there's existing code. Identify **2–4** decision points that:

- Are real forks (multiple plausible paths exist).
- Block the planner (can't write meaningful tasks until they're resolved).
- Order naturally by dependency (decision 2 only makes sense after decision 1 is settled).

If you can't find at least 2, intent might already be clear enough — skip iplan and tell the orchestrator to go straight to writing-plans.

If you find more than 4, you're probably brainstorming, not deciding. Reduce by grouping or by going back to capture intent more sharply.

### 3. Decision loop

For each decision, in order:

1. **Problem statement** — one line. "We need to decide how X behaves when Y."
2. **Options** — 2–4 entries, presented as a table:

   | Option | Summary | Trade-off |
   |---|---|---|
   | A | Use library Foo | +mature, −1.2MB bundle |
   | B | Write a minimal version | +zero dep, −maintenance |
   | C | Skip this feature for v1 | +ship faster, −feature gap |

3. **Ask the user to choose** by letter. Wait for their answer. Don't offer "your call" or "what do you think" — present trade-offs neutrally and let them pick.
4. **Record the choice** in the decisions log under `## Decisions taken`:

   ```markdown
   ### D1: <one-line problem>
   - **Chosen:** B (write minimal version)
   - **Reason (if user gave one):** "we have headroom to maintain it"
   - **Implications:** no external dep; need to write ~50 lines of utility code; testing surface is ours
   ```

5. **Adapt subsequent decisions** if this choice affects them. If D1=B makes D3 moot, drop D3. If D1=A reveals a new fork, add it.

### 4. Synthesize

When all decisions are recorded, write the `## Implications` section:

- **Files affected** — list paths the planner will need to touch given these decisions.
- **New tasks the planner should create** — short bullets, not full task definitions.
- **Risks / open questions** — anything that came up during decisions that wasn't itself a decision.
- **What the planner doesn't have to think about anymore** — explicit list of forks resolved here.

Return path to the decisions file and a one-paragraph summary of what was decided.

## Output format

The orchestrator (or whoever invoked you) will consume two things:

1. The decisions log file on disk at `docs/superpowers/decisions/<date>-<topic>.md`.
2. A return summary: "Decisions captured at <path>. Resolved: D1=<choice>, D2=<choice>, ... Implications recorded."

The planner reads this file before calling `writing-plans` and treats each decision as a hard constraint.

## Anti-patterns

- **Don't present prose.** Tables and bullets. Wall-of-text decisions defeat the purpose.
- **Don't ask leading questions.** "Which is best?" is not a question — it's a request for the user to do your job. Present trade-offs neutrally; let them choose.
- **Don't batch decisions.** Ask one, get an answer, then ask the next. Sequential is the whole point.
- **Don't generate the plan in this skill.** Hand off. iplan stops at "decisions + implications". `writing-plans` turns those into tasks.
- **Don't ask "do you want me to keep going?" between decisions.** Just keep going unless the user says stop.
- **Don't ask more than ~4 decisions.** If you need more, you're past the point iplan is useful — you're brainstorming.
