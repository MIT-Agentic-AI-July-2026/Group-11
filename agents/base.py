"""Shared building blocks every agent in this repo is built from.

Every agent we build is a MODEL wrapped in five more layers we are
responsible for -- this file wires up all six:

    MODEL          Reasoning capacity. Licensed, swappable. -> `model`
    CONTEXT         What it can see: goal, docs, messages, tool results,
                    and optionally MEMORY (task/organizational tiers --
                    see the `memory` package). -> `system_prompt`
    TOOLS           What it can do. -> `mcp_server_names`, `allowed_tools`
    CONTROL         The loop that decides what happens next, and when to
                    stop. -> `max_turns`, and the perceive/think/act loop
                    that `query()` itself runs
    GUARDRAILS      What it is not allowed to do, enforced outside the
                    prompt. -> `base_tools=[]`, least-privilege
                    `allowed_tools`, and the commit-tier hook (see
                    `observability/hooks.py`)
    OBSERVABILITY   Trace, cost, escalations, and the sampled-review
                    queue. -> `observability/` package, wired in below
                    for every agent automatically

In the body metaphor from the reference deck: MODEL is the Brain,
CONTEXT is the Senses, TOOLS are the Hands, CONTROL is the Nerves,
GUARDRAILS are the Immune system, OBSERVABILITY is the trace a doctor
reads afterward. See SCAFFOLDING.md for the full glossary, and
CONCEPT_INDEX.md for exactly which file demonstrates which slide.

If you're adding a new agent, you shouldn't need to touch this file --
just call `build_agent_options()` from your new agent module (see
`templates/agent_skeleton.py` to start, or `agents/examples/account_briefing.py`
for a finished example) and run it through `run_and_print()` (or
`evals/framework.py`, for its eval suite) so its cost gets logged.
"""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
)
from dotenv import load_dotenv

from config.mcp_servers import get_mcp_servers
from observability.costs import record_cost
from observability.hooks import build_standard_hooks

# Load a local .env file if one exists (see .env.example). This never
# overrides a value that's already set in the real environment, so it's
# safe alongside the cloud environment's own secrets.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

# The cloud environment for this course stores our key under this name.
# Locally, put the same value in a .env file (see .env.example) under
# whichever of these two names you prefer.
_CLOUD_API_KEY_ENV_VAR = "ANTHROPIC_API_KEY_AGNETIC_AI"
_STANDARD_API_KEY_ENV_VAR = "ANTHROPIC_API_KEY"

# Default model (the Brain) for every agent, unless a call site overrides
# it. Override for the whole repo by setting CLAUDE_AGENT_MODEL.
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
    name: str,
    system_prompt: str,
    mcp_server_names: Iterable[str] = (),
    allowed_tools: Iterable[str] = (),
    allow_commit_tools: Iterable[str] = (),
    spend_limits: dict[str, tuple[str, float]] | None = None,
    escalate_to: str | None = None,
    base_tools: list[str] | None = None,
    model: str | None = None,
    max_turns: int | None = 20,
    agents: dict[str, AgentDefinition] | None = None,
    **overrides: Any,
) -> ClaudeAgentOptions:
    """Build a ``ClaudeAgentOptions`` the way every agent in this repo should.

    Args:
        name: This agent's registry name (the same string passed to
            ``@register(...)``). Used to label every trace line, cost
            row, and escalation this agent produces, so
            ``observability/`` can always tell whose run is whose.
        system_prompt: Who this agent is and what it should (and should
            not) do. This is the CONTEXT layer -- along with whatever the
            MCP tools return at run time, and optionally the contents of
            ``memory.task_memory`` / ``memory.organizational`` if this
            agent loads them (see ``agents/examples/ticket_triage.py``).
        mcp_server_names: Short names from ``config/mcp_servers.py`` this
            agent needs (e.g. ``("crm", "support")``). Leave empty to get
            every connector this group has -- useful for a lead agent
            whose sub-agents each need a different subset.
        allowed_tools: The exact tool names (e.g.
            ``"mcp__crm__search_accounts"``) this agent may call without
            pausing to ask a human first. This is the TOOLS layer. Think
            of it as handing the agent specific keys off a keyring, not
            the whole ring -- and check each tool's grade in
            ``config/action_tiers.py`` before adding it.
        allow_commit_tools: Full tool names that are allowed to bypass the
            commit-tier guardrail below, for the rare agent that is
            specifically designed and reviewed to take a commit-tier
            action. Empty by default -- none of our example agents need
            this; the ones that touch a commit-tier tool (e.g.
            ``refund_recommendation``) do so specifically to demonstrate
            the guardrail refusing it, not to bypass it.
        spend_limits: A per-agent hard dollar limit on specific
            commit-tier tools, as ``{tool_name: (amount_field, limit)}``
            (e.g. ``{"mcp__support__issue_refund": ("amount_usd",
            500.0)}``). A call at or under the limit is let through (and
            still queued for sampled review); over the limit, it is
            denied and escalated exactly like any other commit-tier call.
            This is how "refunds above $X escalate" becomes a real,
            deterministic check instead of a sentence in the system
            prompt -- see ``build-your-agent/BUILD_INSTRUCTIONS.md``.
        escalate_to: The named human (e.g. ``"Priya Natarajan"``) this
            agent's escalations (guardrail denials and tool failures)
            should be addressed to in ``observability/escalations.jsonl``.
            Optional -- omit for an agent with no single obvious owner.
        base_tools: Which of Claude's general-purpose computer tools
            (Bash, file editing, web search, ...) this agent may see.
            Defaults to none -- our agents act only through the business
            MCP tools above. Pass ``["Agent"]`` for a lead agent that
            needs to delegate to sub-agents.
        model: Override the default model (the Brain) for just this agent.
        max_turns: Part of the CONTROL layer -- a hard cap on how many
            perceive/think/act turns a single run can take, so a confused
            agent can't loop forever and run up cost. ``None`` removes it.
        agents: Sub-agents this agent (as lead agent) can delegate to, for
            multi-agent systems. See
            ``multi_agent/incident_response.py`` and
            ``templates/multi_agent_skeleton.py``.
        **overrides: Any other ``ClaudeAgentOptions`` field, for the rare
            case a specific agent needs something this helper doesn't
            expose. Pass ``hooks=...`` here to add your own hooks
            alongside the standard ones (which are always kept) -- see
            ``observability/hooks.py`` for what "standard" means.

    Returns:
        A ``ClaudeAgentOptions`` ready to pass to ``query()`` (see
        ``run_and_print`` below, or ``evals/framework.py``) or to
        ``ClaudeSDKClient``.
    """
    caller_hooks = overrides.pop("hooks", None) or {}
    standard_hooks = build_standard_hooks(
        name,
        frozenset(allow_commit_tools),
        spend_limits=spend_limits,
        escalate_to=escalate_to,
    )
    hooks = {
        event: [*caller_hooks.get(event, []), *standard_hooks.get(event, [])]
        for event in {*caller_hooks, *standard_hooks}
    }

    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers=get_mcp_servers(*mcp_server_names),
        tools=[] if base_tools is None else base_tools,
        allowed_tools=list(allowed_tools),
        # Our example agents are also read-only or draft-only by design
        # (see each agent's system prompt and its allowed_tools) -- so
        # nothing they're allowed to call needs an interactive approval
        # prompt on top of the hooks above, which is required anyway for
        # a non-interactive script.
        permission_mode="bypassPermissions",
        model=model or DEFAULT_MODEL,
        max_turns=max_turns,
        agents=agents,
        hooks=hooks,
        env={"ANTHROPIC_API_KEY": _resolve_api_key()},
        **overrides,
    )


# --------------------------------------------------------------------------
# CONTROL layer: wait out the MCP handshake before the first turn.
#
# Our MCP servers are HTTP connectors (see config/mcp_servers.py), and
# connecting one takes longer than firing off a stdio subprocess. The
# one-shot `query()` helper sends the first prompt immediately on
# connect, before the CLI's `system/init` message necessarily reflects
# a server that has finished connecting -- so the model can get handed
# an empty tool list and, having no real tool to call, narrate a fake
# one as plain text instead (e.g. printing `get_queue_stats()` instead
# of actually invoking it). Waiting for every configured server to
# leave "pending" before sending the prompt closes that race.
# --------------------------------------------------------------------------


async def wait_for_mcp_servers(
    client: ClaudeSDKClient, *, timeout: float = 30.0, poll_interval: float = 0.2
) -> None:
    """Block until every configured MCP server reaches a terminal status.

    Terminal here means anything other than "pending" (connected, failed,
    needs-auth, disabled) -- we don't require success, just that the CLI
    is done trying, so a genuinely broken server doesn't hang a run past
    ``timeout``. Call this right after ``client.connect()`` and before
    the first ``client.query(...)``.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = await client.get_mcp_status()
        servers = status.get("mcpServers", [])
        if all(server.get("status") != "pending" for server in servers):
            return
        await asyncio.sleep(poll_interval)


# --------------------------------------------------------------------------
# OBSERVABILITY layer: the trace and the cost ledger, for a single run.
#
# The per-tool-call trace and the sampled-review / escalation queues are
# written by the hooks in observability/hooks.py, on every event, whether
# you call run_and_print() or drive a client yourself (e.g. from
# evals/framework.py). This function additionally prints that trace live
# to the terminal, and is the one place that logs the finished run's
# token cost -- see observability/costs.py.
# --------------------------------------------------------------------------


async def run_and_print(name: str, options: ClaudeAgentOptions, prompt: str) -> None:
    """Run an agent on ``prompt``, print what it does as it happens, and
    log its cost.

    ``name`` must match the ``name=`` passed to ``build_agent_options()``
    for this same agent -- it's how the cost row gets attributed to the
    right agent in ``observability/costs.jsonl``.
    """
    async with ClaudeSDKClient(options=options) as client:
        await wait_for_mcp_servers(client)
        await client.query(prompt)
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        print(block.text)
                    elif isinstance(block, ToolUseBlock):
                        print(f"  [using tool: {block.name}]")
            elif isinstance(message, ResultMessage):
                record_cost(name, message)
                cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd else "n/a"
                print(f"\n(turns: {message.num_turns}, cost: {cost})")
