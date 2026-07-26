"""A simple name -> agent lookup table.

Every agent file (single-agent or multi-agent) registers itself here with
the ``@register("some-name")`` decorator. This is what lets
``scripts/run_agent.py`` (and any future script) look agents up by name
without needing to know how each one is built internally.
"""

from __future__ import annotations

from collections.abc import Callable

from claude_agent_sdk import ClaudeAgentOptions

# A "builder" is just a zero-argument function that returns a ready-to-run
# ClaudeAgentOptions. Keeping it as a function (not a pre-built object)
# means each run starts fresh and re-reads the API key/model from the
# environment.
AgentBuilder = Callable[[], ClaudeAgentOptions]

AGENTS: dict[str, AgentBuilder] = {}


def register(name: str) -> Callable[[AgentBuilder], AgentBuilder]:
    """Register a builder function under ``name``.

    Usage::

        @register("account-briefing")
        def build() -> ClaudeAgentOptions:
            return build_agent_options(...)
    """

    def decorator(builder: AgentBuilder) -> AgentBuilder:
        if name in AGENTS:
            raise ValueError(
                f"An agent named {name!r} is already registered. "
                "Pick a different name."
            )
        AGENTS[name] = builder
        return builder

    return decorator
