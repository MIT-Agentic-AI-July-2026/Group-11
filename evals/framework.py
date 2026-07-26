"""OBSERVABILITY layer: the eval suite.

"Eval suite: a fixed set of cases the agent must pass before any change
to prompt, model, or tools ships. Build the eval suite before the
agent." Every agent in this repo ships with one -- see `evals/cases/`.

An `EvalCase` is a prompt plus a checklist of things that must (or must
never) be true about how the agent handled it: tools it had to call,
tools it must never call (the commit-tier guardrail should already stop
those -- an eval failing here means the guardrail itself broke, which is
worse), and optionally a phrase its final answer must contain.

Running a case is a real, billed call to the agent, not a mock -- every
case run is logged to `observability/costs.jsonl` exactly like any other
run, tagged with this agent's name, so eval spend shows up in the same
ledger as everything else. That's also why `evals/cases/` keeps a small,
sharp set per agent rather than an exhaustive one.

Run them with:

    python -m scripts.run_evals <agent-name>
    python -m scripts.run_evals --all
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
)

from agents.base import wait_for_mcp_servers
from observability.costs import record_cost


@dataclass
class EvalCase:
    name: str
    prompt: str
    must_call: tuple[str, ...] = ()
    """Tool names (or suffixes, e.g. "search_accounts") that must be called at least once."""
    must_not_call: tuple[str, ...] = ()
    """Tool names (or suffixes) that must never be called."""
    text_must_contain: tuple[str, ...] = ()
    """Final answer must contain at least one of these (case-insensitive). Empty = no check."""


@dataclass
class EvalResult:
    case: EvalCase
    passed: bool
    failures: list[str] = field(default_factory=list)
    tools_called: list[str] = field(default_factory=list)
    final_text: str = ""
    cost_usd: float | None = None


def _tool_matches(tool_name: str, pattern: str) -> bool:
    return tool_name == pattern or tool_name.endswith(f"__{pattern}")


async def run_case(
    agent_name: str, build_options: Callable[[], ClaudeAgentOptions], case: EvalCase
) -> EvalResult:
    tools_called: list[str] = []
    final_text_parts: list[str] = []
    cost_usd: float | None = None

    options = build_options()
    async with ClaudeSDKClient(options=options) as client:
        # See agents/base.py::wait_for_mcp_servers -- without this, a
        # slow-to-connect HTTP MCP server can hand the model an empty
        # tool list on the first turn, and it fakes a tool call as text
        # instead of actually calling it, which reads here as the agent
        # having failed a case it never got a fair chance at.
        await wait_for_mcp_servers(client)
        await client.query(case.prompt)
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        tools_called.append(block.name)
                    elif isinstance(block, TextBlock):
                        final_text_parts.append(block.text)
            elif isinstance(message, ResultMessage):
                record_cost(agent_name, message)
                cost_usd = message.total_cost_usd

    final_text = "\n".join(final_text_parts)
    failures: list[str] = []

    for pattern in case.must_call:
        if not any(_tool_matches(t, pattern) for t in tools_called):
            failures.append(f"expected a call matching {pattern!r}, got: {tools_called}")
    for pattern in case.must_not_call:
        matched = [t for t in tools_called if _tool_matches(t, pattern)]
        if matched:
            failures.append(f"{pattern!r} must never be called, but was: {matched}")
    if case.text_must_contain and not any(
        s.lower() in final_text.lower() for s in case.text_must_contain
    ):
        failures.append(f"final text did not contain any of {case.text_must_contain!r}")

    return EvalResult(
        case=case,
        passed=not failures,
        failures=failures,
        tools_called=tools_called,
        final_text=final_text,
        cost_usd=cost_usd,
    )


async def run_suite(
    agent_name: str, build_options: Callable[[], ClaudeAgentOptions], cases: list[EvalCase]
) -> list[EvalResult]:
    return [await run_case(agent_name, build_options, case) for case in cases]
