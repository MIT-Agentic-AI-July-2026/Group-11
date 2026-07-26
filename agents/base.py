"""Shared building blocks every agent in this repo is built from.

If you're adding a new agent, you shouldn't need to touch this file — just
call ``build_agent_options()`` from your new agent module (see
``agents/examples/account_briefing.py`` for the pattern). This file exists
so that the two things every agent needs to get right (which API key to
use, and which MCP connectors it can see) live in exactly one place.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

from config.mcp_servers import get_mcp_servers

# Load a local .env file if one exists (see .env.example). This never
# overrides a value that's already set in the real environment, so it's
# safe alongside the cloud environment's own secrets.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

# The cloud environment for this course stores our key under this name.
# Locally, put the same value in a .env file (see .env.example) under
# whichever of these two names you prefer.
_CLOUD_API_KEY_ENV_VAR = "ANTHROPIC_API_KEY_AGNETIC_AI"
_STANDARD_API_KEY_ENV_VAR = "ANTHROPIC_API_KEY"

# Default model for every agent, unless a call site overrides it.
# Override for the whole repo by setting CLAUDE_AGENT_MODEL in your
# environment or .env file.
DEFAULT_MODEL = os.environ.get("CLAUDE_AGENT_MODEL", "claude-sonnet-5")


def _resolve_api_key() -> str:
    key = os.environ.get(_CLOUD_API_KEY_ENV_VAR) or os.environ.get(
        _STANDARD_API_KEY_ENV_VAR
    )
    if not key:
        raise RuntimeError(
            "No Anthropic API key found. Set "
            f"{_CLOUD_API_KEY_ENV_VAR} (already provided in the cloud "
            f"environment) or {_STANDARD_API_KEY_ENV_VAR} (e.g. in a local "
            ".env file copied from .env.example) before running an agent."
        )
    return key


def build_agent_options(
    *,
    system_prompt: str,
    mcp_server_names: Iterable[str] = (),
    allowed_tools: Iterable[str] = (),
    base_tools: list[str] | None = None,
    model: str | None = None,
    max_turns: int | None = 20,
    agents: dict[str, AgentDefinition] | None = None,
    **overrides: Any,
) -> ClaudeAgentOptions:
    """Build a ``ClaudeAgentOptions`` the way every agent in this repo should.

    Args:
        system_prompt: Who this agent is and what it should (and should
            not) do. This is the main place you shape an agent's behavior.
        mcp_server_names: Short names from ``config/mcp_servers.py`` this
            agent needs (e.g. ``("crm", "support")``). Leave empty to get
            every connector this group has — useful for a coordinator
            agent whose subagents each need a different subset.
        allowed_tools: The exact tool names (e.g.
            ``"mcp__crm__search_accounts"``) this agent may call without
            pausing to ask a human first. Think of this as handing the
            agent specific keys off a keyring, rather than the whole ring.
        base_tools: Which of Claude's general-purpose computer tools
            (Bash, file editing, web search, ...) this agent may see.
            Defaults to none — our agents act only through the business
            MCP tools above. Pass ``["Agent"]`` for a coordinator that
            needs to delegate to subagents.
        model: Override the default model for just this agent.
        max_turns: Safety cap on how many back-and-forth turns a single run
            can take, so a confused agent can't loop forever and run up
            cost. ``None`` removes the cap.
        agents: Subagents this agent can delegate to, for multi-agent
            systems. See ``multi_agent/incident_response.py``.
        **overrides: Any other ``ClaudeAgentOptions`` field, for the rare
            case a specific agent needs something this helper doesn't
            expose.

    Returns:
        A ``ClaudeAgentOptions`` ready to pass to ``query()`` (see
        ``run_and_print`` below) or to ``ClaudeSDKClient``.
    """
    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers=get_mcp_servers(*mcp_server_names),
        tools=[] if base_tools is None else base_tools,
        allowed_tools=list(allowed_tools),
        # Our example agents are read-only or draft-only (see each agent's
        # system prompt) — nothing they're allowed to call sends an email,
        # issues a refund, or posts publicly. That's what makes it safe to
        # let their allowed tools run without an interactive approval
        # prompt, which is required anyway for a non-interactive script.
        permission_mode="bypassPermissions",
        model=model or DEFAULT_MODEL,
        max_turns=max_turns,
        agents=agents,
        env={"ANTHROPIC_API_KEY": _resolve_api_key()},
        **overrides,
    )


async def run_and_print(options: ClaudeAgentOptions, prompt: str) -> None:
    """Run an agent on ``prompt`` and print what it does as it happens.

    This is the simplest possible way to watch an agent work: it prints
    the agent's words as it says them, a short note whenever it uses a
    tool, and a one-line summary (turns taken, cost) at the end.
    """
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
                elif isinstance(block, ToolUseBlock):
                    print(f"  [using tool: {block.name}]")
        elif isinstance(message, ResultMessage):
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd else "n/a"
            print(f"\n(turns: {message.num_turns}, cost: {cost})")
