"""Shared building blocks every agent in this repo is built from.

Every agent we build is a MODEL wrapped in five more layers we are
responsible for -- this file wires up all six:

    MODEL          Reasoning capacity. Licensed, swappable. -> `model`
    CONTEXT         What it can see: goal, docs, messages, tool results.
                    -> `system_prompt` + what the MCP servers return
    TOOLS           What it can do. -> `mcp_server_names`, `allowed_tools`
    CONTROL         The loop that decides what happens next, and when to
                    stop. -> `max_turns`, and the perceive/think/act loop
                    that `query()` itself runs
    GUARDRAILS      What it is not allowed to do, enforced outside the
                    prompt. -> `base_tools=[]`, least-privilege
                    `allowed_tools`, and the commit-tier hook below
    OBSERVABILITY   Traces and audit records. -> `run_and_print()`

In the body metaphor from the reference deck: MODEL is the Brain,
CONTEXT is the Senses, TOOLS are the Hands, CONTROL is the Nerves,
GUARDRAILS are the Immune system, OBSERVABILITY is the trace a doctor
reads afterward. See SCAFFOLDING.md for the full glossary.

If you're adding a new agent, you shouldn't need to touch this file --
just call `build_agent_options()` from your new agent module (see
`templates/agent_skeleton.py` to start, or `agents/examples/account_briefing.py`
for a finished example).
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
    HookMatcher,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

from config.action_tiers import tier_of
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


# --------------------------------------------------------------------------
# GUARDRAILS layer: a deterministic, pre-tool-call control.
#
# "The model proposes, deterministic code disposes." A system prompt is
# documentation, not a control -- it is the weakest of the four places to
# enforce a rule (Input, Reasoning, Action, Output), because it can be
# argued with, misread, or simply ignored under a strange enough input.
# The Action layer, enforced in code outside the model, is the only one
# that holds under pressure.
#
# This is that Action-layer control: a PreToolUse hook -- the single
# highest-value hook, because it is the last thing standing between a
# decision and the real world -- that vetoes any commit-tier tool call
# before it happens, no matter what the system prompt says or what a bug
# put in `allowed_tools`. Commit-tier actions (move money, publish,
# delete, skip a safety step) need a human approval or a hard rule. They
# are never inferred from a prompt.
# --------------------------------------------------------------------------


def _make_commit_tier_guardrail(allow_commit_tools: frozenset[str]):
    async def _deny_ungraded_commit_tier_tools(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        tool_name = input_data.get("tool_name", "")
        if tool_name in allow_commit_tools:
            return {}

        # Only MCP tools are graded (mcp__<server>__<tool>); everything
        # else (there shouldn't be anything else -- see base_tools below)
        # passes through untouched.
        parts = tool_name.split("__", 2)
        if len(parts) != 3 or parts[0] != "mcp":
            return {}
        _, server_name, bare_tool_name = parts

        tier = tier_of(server_name, bare_tool_name)
        # Fail closed: an ungraded tool (tier is None) is treated the same
        # as a commit-tier one -- we should never reach for a tool we
        # haven't rated yet. Only an explicit read/draft/write grade
        # passes through.
        if tier in ("read", "draft", "write"):
            return {}

        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    f"{tool_name} is graded commit-tier "
                    "(it moves money, publishes, deletes, or is otherwise "
                    "hard to undo -- or it hasn't been graded at all, in "
                    "config/action_tiers.py, and is refused by default). "
                    "Commit-tier actions need a human approval or a hard "
                    "rule, never a model decision alone. If this agent is "
                    "specifically designed and reviewed to take this "
                    "action, add it to build_agent_options(..., "
                    "allow_commit_tools=[...])."
                ),
            }
        }

    return _deny_ungraded_commit_tier_tools


def build_agent_options(
    *,
    system_prompt: str,
    mcp_server_names: Iterable[str] = (),
    allowed_tools: Iterable[str] = (),
    allow_commit_tools: Iterable[str] = (),
    base_tools: list[str] | None = None,
    model: str | None = None,
    max_turns: int | None = 20,
    agents: dict[str, AgentDefinition] | None = None,
    **overrides: Any,
) -> ClaudeAgentOptions:
    """Build a ``ClaudeAgentOptions`` the way every agent in this repo should.

    Args:
        system_prompt: Who this agent is and what it should (and should
            not) do. This is the CONTEXT layer -- along with whatever the
            MCP tools return at run time.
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
            action (e.g. an agent whose entire job is
            ``mcp__mail__approve_and_send``, with a human checkpoint
            elsewhere in its design). Empty by default -- our example
            agents never need this.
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
            alongside the commit-tier guardrail (which is always kept).

    Returns:
        A ``ClaudeAgentOptions`` ready to pass to ``query()`` (see
        ``run_and_print`` below) or to ``ClaudeSDKClient``.
    """
    caller_hooks = overrides.pop("hooks", None) or {}
    guardrail = HookMatcher(hooks=[_make_commit_tier_guardrail(frozenset(allow_commit_tools))])
    hooks = {
        **caller_hooks,
        "PreToolUse": [*caller_hooks.get("PreToolUse", []), guardrail],
    }

    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers=get_mcp_servers(*mcp_server_names),
        tools=[] if base_tools is None else base_tools,
        allowed_tools=list(allowed_tools),
        # Our example agents are also read-only or draft-only by design
        # (see each agent's system prompt and its allowed_tools) -- so
        # nothing they're allowed to call needs an interactive approval
        # prompt on top of the commit-tier hook above, which is required
        # anyway for a non-interactive script.
        permission_mode="bypassPermissions",
        model=model or DEFAULT_MODEL,
        max_turns=max_turns,
        agents=agents,
        hooks=hooks,
        env={"ANTHROPIC_API_KEY": _resolve_api_key()},
        **overrides,
    )


# --------------------------------------------------------------------------
# OBSERVABILITY layer: a minimal trace.
# --------------------------------------------------------------------------


async def run_and_print(options: ClaudeAgentOptions, prompt: str) -> None:
    """Run an agent on ``prompt`` and print what it does as it happens.

    This is the OBSERVABILITY layer in its simplest possible form: a live
    trace of what the agent perceived, decided, and did, plus a one-line
    summary (turns taken, cost) at the end -- "what did it actually do?"
    answered as it happens, not reconstructed later.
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
