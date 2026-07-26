# Repository conventions

Python project using the Claude Agent SDK (`claude-agent-sdk`) to build
agents that call our group's 7 Parade Week MCP servers, defined once in
`config/mcp_servers.py`. See `README.md` for the full explanation aimed at
non-technical teammates.

- New single agent → add a module to `agents/examples/`, register it with
  `@register("name")` from `agents.registry`, build its options with
  `agents.base.build_agent_options()`, and import it from
  `agents/examples/__init__.py`.
- New multi-agent team → same pattern under `multi_agent/`, using
  `claude_agent_sdk.AgentDefinition` for each subagent and
  `build_agent_options(..., agents={...})` for the coordinator.
- Every agent should request the narrowest `mcp_server_names` and
  `allowed_tools` its job actually needs — don't default to granting a
  whole connector or every tool on it.
- API key resolution and MCP server wiring live only in `agents/base.py`
  — don't duplicate that logic in a new agent file.
- Run agents via `python -m scripts.run_agent <name> "<prompt>"` or
  `--list` to see what's registered.
