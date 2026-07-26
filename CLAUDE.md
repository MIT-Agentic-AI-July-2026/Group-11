# Repository conventions

Python project using the Claude Agent SDK (`claude-agent-sdk`) to build
agents that call our group's 7 Parade Week MCP servers, defined once in
`config/mcp_servers.py`. See `README.md` (non-technical explanation) and
`SCAFFOLDING.md` (full glossary) — this repo intentionally mirrors the
terminology from the "Anatomy of an AI Agent" and "AI Agent Scaffolding &
Orchestration" course sessions. Use that vocabulary consistently:

- **Six layers**: Model, Context, Tools, Control, Guardrails,
  Observability — not "prompt engineering" or "the agent framework."
- **Body metaphor**: Brain (model), Senses (context in), Voice (messages
  out), Memory (working / long-term), Nerves (the agent loop), Hands
  (tools), Gut (token cost), Immune system (guardrails).
- **Loop**: perceive → think → act, or sense → decide → act → check.
  Either phrasing is fine; both appear in `SCAFFOLDING.md`.
- **Action tiers**: read / draft / write / commit, graded in
  `config/action_tiers.py` — never "safe" vs "dangerous" tools.
- **Multi-agent roles**: "lead agent" (not "coordinator" or
  "orchestrator") delegating to "sub-agents" (not "subagents" or
  "workers") — matches the reference deck's diagram exactly.

- New single agent → copy `templates/agent_skeleton.py` (or an existing
  file in `agents/examples/`), register it with `@register("name")` from
  `agents.registry`, build its options with
  `agents.base.build_agent_options()`, and import it from
  `agents/examples/__init__.py`.
- New multi-agent team → copy `templates/multi_agent_skeleton.py` (or
  `multi_agent/incident_response.py`), using `claude_agent_sdk.AgentDefinition`
  for each sub-agent and `build_agent_options(..., agents={...})` for the
  lead agent.
- Every agent should request the narrowest `mcp_server_names` and
  `allowed_tools` its job actually needs — don't default to granting a
  whole connector or every tool on it.
- **Grade every tool** in `config/action_tiers.py` before adding it to an
  agent's `allowed_tools`. A tool graded `"commit"` is refused at runtime
  by the `PreToolUse` guardrail hook in `agents/base.py` regardless of
  what's in `allowed_tools` or the system prompt — that hook is the
  source of truth, not a list to keep in sync by hand. Before giving an
  agent a `write` or `commit`-tier tool, fill out
  `templates/AGENT_SPEC.template.md`.
- API key resolution and MCP server wiring live only in `agents/base.py`
  — don't duplicate that logic in a new agent file.
- Run agents via `python -m scripts.run_agent <name> "<prompt>"` or
  `--list` to see what's registered.
