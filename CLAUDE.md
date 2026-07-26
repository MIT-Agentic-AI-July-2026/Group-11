# Repository conventions

Python project using the Claude Agent SDK (`claude-agent-sdk`) to build
agents that call our group's 7 Parade Week MCP servers, defined once in
`config/mcp_servers.py`. See `README.md` (non-technical explanation),
`SCAFFOLDING.md` (full glossary), and `CONCEPT_INDEX.md` (which file
demonstrates which concept) — this repo intentionally mirrors the
terminology from the "Anatomy of an AI Agent" and "AI Agent Scaffolding &
Orchestration" course sessions. Use that vocabulary consistently:

- **Six layers**: Model, Context, Tools, Control, Guardrails,
  Observability — not "prompt engineering" or "the agent framework."
- **Body metaphor**: Brain (model), Senses (context in), Voice (messages
  out), Memory (working / task / organizational), Nerves (the agent
  loop), Hands (tools), Gut (token cost), Immune system (guardrails).
- **Loop**: perceive → think → act, or sense → decide → act → check.
  Either phrasing is fine; both appear in `SCAFFOLDING.md`.
- **Action tiers**: read / draft / write / commit, graded in
  `config/action_tiers.py` — never "safe" vs "dangerous" tools.
- **Multi-agent roles**: "lead agent" (not "coordinator" or
  "orchestrator") delegating to "sub-agents" (not "subagents" or
  "workers") — matches the reference deck's diagram exactly.
- **Oversight**: "out of the loop" / "on the loop" / "in the loop" — not
  "autonomous" vs "supervised."

## If the user is asking you to build them an agent

Check this before anything else in this file, no matter what folder the
session's working directory is currently in. If the user's message
answers something like: their department, their agent's goal, a role
boundary (what it never touches), a dollar hard limit above which
something should escalate instead of executing, a named escalation
contact, and a success metric -- or more generally, clearly asks you to
build them a new agent from a role definition with blanks -- that is a
**build-your-agent request**. It doesn't have to match that wording
exactly; recognize the intent (six-ish answers describing a department's
agent), not a literal string.

When you recognize one:

1. Read `build-your-agent/CLAUDE.md` and
   `build-your-agent/BUILD_INSTRUCTIONS.md` and follow that recipe --
   even if the user said "CLAUDE.md in this folder" while sitting at the
   repo root, or anywhere else. Treat "in this folder" as meaning
   `build-your-agent/` for this one purpose, not the current working
   directory. Every path inside `BUILD_INSTRUCTIONS.md` is already
   written relative to the repo root, so the recipe works identically
   whether the session started there or inside `build-your-agent/`
   itself -- the user should never need to `cd` anywhere first.
2. If some of the six answers are missing from their message, use the
   blanks in `build-your-agent/CLAUDE.md` to see exactly what's still
   needed, and ask for those specifically -- don't guess a dollar limit
   or an escalation contact's name.
3. Everything else in this file (the vocabulary, the "Adding a new
   agent" process below, action tiers) still applies once you're in that
   recipe -- `BUILD_INSTRUCTIONS.md` leans on it rather than repeating
   it. You're pointed at a different starting file, not a different
   rulebook.

## Adding a new agent

For a business user who just wants a working agent for their own
department, the section above already recognizes and redirects that
request automatically -- `build-your-agent/` is a six-blank prompt (see
`build-your-agent/README.md`) that a live
Claude session turns into everything steps 1-6 below describe, plus a
live run to prove it works, following the recipe in
`build-your-agent/BUILD_INSTRUCTIONS.md`. What follows here is the manual
version of the same steps, for anything that flow's six questions can't
capture (a multi-agent team, task/organizational memory, more than one
commit-tier tool).

1. Copy `templates/agent_skeleton.py` (single agent) or
   `templates/multi_agent_skeleton.py` (team) -- or an existing file in
   `agents/examples/`, whichever's oversight level is closest.
2. Register it with `@register("name")` from `agents.registry`, and pass
   the identical string as `name=` to `agents.base.build_agent_options()`
   -- that name is how every trace line, cost row, and escalation gets
   attributed. Import it from `agents/examples/__init__.py`,
   `agents/generated/__init__.py` (agents built via `build-your-agent/`),
   or `multi_agent/__init__.py`, whichever this new agent belongs in.
3. Request the narrowest `mcp_server_names` and `allowed_tools` the job
   actually needs — don't default to granting a whole connector or every
   tool on it.
4. **Grade every tool** in `config/action_tiers.py` before adding it to
   an agent's `allowed_tools`. A tool graded `"commit"` (or left
   ungraded — fail closed) is refused at runtime by the `PreToolUse`
   guardrail hook in `observability/hooks.py` regardless of what's in
   `allowed_tools` or the system prompt — that hook is the source of
   truth, not a list to keep in sync by hand. Before giving an agent a
   `write` or `commit`-tier tool, fill out
   `templates/AGENT_SPEC.template.md`. If the rule is a genuine dollar
   threshold ("above $X escalate, at or under it proceed"), pass
   `build_agent_options(spend_limits=..., escalate_to=...)` instead of
   writing that threshold into the system prompt — see the docstring in
   `agents/base.py`.
5. **Add an eval suite** under `evals/cases/<name>.py` (copy an existing
   one) and register it in `scripts/run_evals.py`'s `EVAL_MODULES` dict
   — every agent in this repo ships with one. Running it costs real
   tokens, logged like any other run.
6. Add a row to `CONCEPT_INDEX.md`: its oversight level (out of / on / in
   the loop) and whether it uses task or organizational memory beyond
   working memory.

API key resolution, MCP server wiring, and the standard hooks
(guardrails + trace + cost + escalations) live only in `agents/base.py`
and `observability/hooks.py` — don't duplicate that logic in a new agent
file.

## Running agents

- CLI: `python -m scripts.run_agent <name> "<prompt>"`, or `--list`.
- From inside Claude Code: `/run-agent <name> "<prompt>"` and
  `/agent-costs` (see `.claude/commands/`).
- Evals: `python -m scripts.run_evals <name>` or `--all`.
- Cost ledger: `python -m scripts.show_costs`.
