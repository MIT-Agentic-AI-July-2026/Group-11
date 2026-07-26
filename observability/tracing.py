"""OBSERVABILITY layer: the trace.

"Trace: every step, tool call, argument, and result for a single run, in
order and timestamped. Answers: what did it actually do?"

Every agent built with `agents.base.build_agent_options()` gets this for
free — you don't write any code to get a trace, but you do need this
file's format to read one back when investigating a run.

Each run's trace is a JSONL file (one JSON object per line, in order,
each stamped with a UTC timestamp) at::

    observability/traces/<agent_name>__<session_id>.jsonl

`session_id` comes from the Claude Agent SDK itself, so a trace file and
that run's row in `observability/costs.jsonl` share the same ID — you can
always join "what did it do" to "what did it cost."

Trace files are runtime data, not something we check in (see
.gitignore) — same as application logs anywhere else.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TRACE_DIR = Path(__file__).resolve().parent / "traces"


class TraceRecorder:
    """Appends one JSON line per lifecycle event a run passes through."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name

    def _path_for(self, session_id: str) -> Path:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        safe_session_id = session_id or "unknown-session"
        return TRACE_DIR / f"{self.agent_name}__{safe_session_id}.jsonl"

    def record(self, session_id: str, event: str, **fields: Any) -> None:
        row = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "agent": self.agent_name,
            "event": event,
            **fields,
        }
        with self._path_for(session_id).open("a") as f:
            f.write(json.dumps(row, default=str) + "\n")
