"""OVERSIGHT DESIGN: "on the loop."

"The agent acts. A human reviews samples, exceptions, and alerts. Fits:
write-tier actions at volume, mature workflows with good telemetry."

Every WRITE-tier tool call, for every agent, lands here automatically
(see `observability/hooks.py`) -- the action already ran (write-tier is
reversible with an audit trail, so that's fine), but it's queued here for
a human to sample later. This is deliberately per action **tier**, not
per agent: an agent that's mostly out-of-the-loop (read-only) still gets
its rare write-tier call queued here the same way an on-the-loop agent's
routine ones are.

`observability/write_actions_for_review.jsonl` is runtime data (see
.gitignore) -- a human (or a script you write) samples rows from it
periodically; nothing here blocks the agent the way the commit-tier
guardrail does.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REVIEW_QUEUE_PATH = Path(__file__).resolve().parent / "write_actions_for_review.jsonl"


def log_for_sampled_review(
    *, agent_name: str, session_id: str, tool_name: str, tool_input: Any
) -> None:
    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "session_id": session_id,
        "tool_name": tool_name,
        "tool_input": tool_input,
        "sampled": False,
    }
    REVIEW_QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REVIEW_QUEUE_PATH.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")
