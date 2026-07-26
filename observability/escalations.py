"""Rung 4 of the escalation ladder: "hand to a named human with the full
trace and a specific question. Not a generic alert."

Two things land here automatically, for every agent, via the hooks in
`observability/hooks.py`:

  - a commit-tier tool call the GUARDRAILS layer refused (see
    `agents/base.py` / `observability/hooks.py`) -- this is how an
    IN-THE-LOOP action surfaces for human approval in this repo: the
    agent cannot commit it itself, so the attempt becomes a named,
    reviewable question instead of a silent failure.
  - a tool call that failed outright (`PostToolUseFailure`).

Pass ``escalate_to`` (a person's name) when an agent's spec names one --
see ``build_agent_options(escalate_to=...)`` in ``agents/base.py`` -- so
Rung 4 is a named human in the log itself, not just in a paragraph
somewhere else.

`observability/escalations.jsonl` is runtime data (see .gitignore) --
read it directly, or build a small script that turns each row into
whatever your team actually uses for a queue (an email, a ticket, a
Slack message).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ESCALATIONS_PATH = Path(__file__).resolve().parent / "escalations.jsonl"


def log_escalation(
    *,
    agent_name: str,
    session_id: str,
    tool_name: str,
    reason: str,
    question: str | None = None,
    escalate_to: str | None = None,
) -> None:
    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "session_id": session_id,
        "tool_name": tool_name,
        "reason": reason,
        "question": question,
        "escalate_to": escalate_to,
        "status": "pending",
    }
    ESCALATIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with ESCALATIONS_PATH.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")
