"""Wires GUARDRAILS and OBSERVABILITY together for every agent.

`agents.base.build_agent_options()` is the only caller of
`build_standard_hooks()` -- you don't write hook code when adding a new
agent, you get all of this by going through that one function. What it
wires up, at each point the Claude Agent SDK actually exposes (see
SCAFFOLDING.md's hooks table for what the reference deck's six points map
to in this SDK):

  PreToolUse
    1. GUARDRAILS: deny any commit-tier (or ungraded -- fail closed) tool
       call, no matter what the system prompt or allowed_tools says.
    2. OBSERVABILITY: log the attempt to the trace, allowed or not.
    3. If denied: log it to the escalation queue (Rung 4, "escalate") --
       this is how an IN-THE-LOOP action becomes a human's decision
       instead of a silent no-op.

  An optional, per-agent numeric hard limit (``spend_limits``) sits in
  front of that deny: a commit-tier call whose dollar amount is at or
  under the configured limit is let through (and still queued for
  sampled review, same as any write-tier action); over the limit, it is
  denied and escalated exactly like any other commit-tier call. This is
  what "refunds above $X escalate" means in code, not just in a prompt --
  see ``agents/generated/*`` for agents built with a real number here.

  PostToolUse
    1. OBSERVABILITY: log the result to the trace.
    2. If the tool was WRITE-tier: queue it for sampled human review --
       this is what makes an agent ON THE LOOP a real, running thing and
       not just a label in a docstring.

  PostToolUseFailure
    1. OBSERVABILITY: log the failure to the trace.
    2. Escalate (Rung 4) automatically -- "force the escalation ladder.
       The model does not get to improvise past a failure."

  UserPromptSubmit / Stop
    Session-start / session-end proxies (see SCAFFOLDING.md for why
    these are the closest things this SDK exposes to the reference
    deck's "session start" / "session end" hook points) -- logged to the
    trace so a run's full lifecycle is in one file, in order.
"""

from __future__ import annotations

from typing import Any

from claude_agent_sdk import HookMatcher

from config.action_tiers import tier_of
from observability.escalations import log_escalation
from observability.review_queue import log_for_sampled_review
from observability.tracing import TraceRecorder


def _split_mcp_tool_name(tool_name: str) -> tuple[str, str] | None:
    """``mcp__<server>__<tool>`` -> ``(server, tool)``, or None for anything else."""
    parts = tool_name.split("__", 2)
    if len(parts) != 3 or parts[0] != "mcp":
        return None
    return parts[1], parts[2]


def build_standard_hooks(
    agent_name: str,
    allow_commit_tools: frozenset[str],
    spend_limits: dict[str, tuple[str, float]] | None = None,
    escalate_to: str | None = None,
) -> dict[str, list[HookMatcher]]:
    trace = TraceRecorder(agent_name)
    spend_limits = spend_limits or {}

    async def pre_tool_use(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        tool_name = input_data.get("tool_name", "")
        session_id = input_data.get("session_id", "")
        tool_input = input_data.get("tool_input") or {}
        trace.record(
            session_id,
            "pre_tool_use",
            tool_name=tool_name,
            tool_input=tool_input,
            tool_use_id=tool_use_id,
        )

        if tool_name in allow_commit_tools:
            return {}

        split = _split_mcp_tool_name(tool_name)
        if split is None:
            # Not an MCP tool -- nothing to grade (there shouldn't be
            # anything else reachable; see base_tools in agents/base.py).
            return {}
        server_name, bare_tool_name = split
        tier = tier_of(server_name, bare_tool_name)
        # Fail closed: an ungraded tool (tier is None) is treated the
        # same as a commit-tier one.
        if tier in ("read", "draft", "write"):
            return {}

        if tool_name in spend_limits:
            amount_field, limit = spend_limits[tool_name]
            amount = tool_input.get(amount_field)
            if isinstance(amount, (int, float)) and amount <= limit:
                trace.record(
                    session_id,
                    "pre_tool_use_allow_under_spend_limit",
                    tool_name=tool_name,
                    amount=amount,
                    limit=limit,
                )
                # Still a commit-tier action -- queued for the same
                # sampled human review a write-tier call gets (see
                # post_tool_use below), just not blocked outright.
                return {}

        reason = (
            f"{tool_name} is graded commit-tier in config/action_tiers.py "
            "(or isn't graded at all, and is refused by default). "
            "Commit-tier actions need a human approval or a hard rule, "
            "never a model decision alone."
        )
        if tool_name in spend_limits:
            amount_field, limit = spend_limits[tool_name]
            reason += (
                f" Its {amount_field!r} ({tool_input.get(amount_field)!r}) is "
                f"over this agent's configured hard limit of {limit}."
            )
        log_escalation(
            agent_name=agent_name,
            session_id=session_id,
            tool_name=tool_name,
            reason=reason,
            question=(
                f"{agent_name} tried to call {tool_name} with "
                f"{tool_input!r}. Should a human approve and execute this "
                "manually?"
            ),
            escalate_to=escalate_to,
        )
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    reason
                    + " This attempt has been logged to "
                    "observability/escalations.jsonl"
                    + (f" for {escalate_to} to review." if escalate_to else " for a human to review.")
                    + " If this agent is specifically designed and reviewed to "
                    "take this action, add it to build_agent_options(..., "
                    "allow_commit_tools=[...])."
                ),
            }
        }

    async def post_tool_use(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        tool_name = input_data.get("tool_name", "")
        session_id = input_data.get("session_id", "")
        trace.record(
            session_id,
            "post_tool_use",
            tool_name=tool_name,
            tool_use_id=tool_use_id,
            tool_response=input_data.get("tool_response"),
        )

        split = _split_mcp_tool_name(tool_name)
        if split is not None:
            server_name, bare_tool_name = split
            tier = tier_of(server_name, bare_tool_name)
            if tier == "write" or tool_name in spend_limits:
                log_for_sampled_review(
                    agent_name=agent_name,
                    session_id=session_id,
                    tool_name=tool_name,
                    tool_input=input_data.get("tool_input"),
                )
        return {}

    async def post_tool_use_failure(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        tool_name = input_data.get("tool_name", "")
        session_id = input_data.get("session_id", "")
        error = input_data.get("error", "")
        trace.record(
            session_id,
            "post_tool_use_failure",
            tool_name=tool_name,
            tool_use_id=tool_use_id,
            error=error,
        )
        log_escalation(
            agent_name=agent_name,
            session_id=session_id,
            tool_name=tool_name,
            reason=f"tool call failed: {error}",
            question=(
                f"{tool_name} failed during a run of {agent_name}. Retry, "
                "repair, fall back, or halt?"
            ),
            escalate_to=escalate_to,
        )
        return {}

    async def user_prompt_submit(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        trace.record(
            input_data.get("session_id", ""),
            "user_prompt_submit (closest available proxy for session start)",
            prompt=input_data.get("prompt"),
        )
        return {}

    async def stop(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        trace.record(
            input_data.get("session_id", ""),
            "stop (closest available proxy for session end)",
        )
        return {}

    return {
        "PreToolUse": [HookMatcher(hooks=[pre_tool_use])],
        "PostToolUse": [HookMatcher(hooks=[post_tool_use])],
        "PostToolUseFailure": [HookMatcher(hooks=[post_tool_use_failure])],
        "UserPromptSubmit": [HookMatcher(hooks=[user_prompt_submit])],
        "Stop": [HookMatcher(hooks=[stop])],
    }
