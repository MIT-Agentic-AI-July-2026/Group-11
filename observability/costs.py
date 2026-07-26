"""OBSERVABILITY layer: cost, in tokens and dollars.

"Gut: tokens as fuel." "Outcome metrics: task success verified against
system state, cost per task, escalation rate, human override rate."

Every agent, when run through `agents.base.run_and_print()` or the eval
runner (`evals/framework.py`), appends exactly one row here per run --
this is the single ledger every agent's spend goes through, so nobody
has to reconstruct cost from memory or from scattered terminal output.

`observability/costs.jsonl` is runtime data (see .gitignore), same as
`observability/traces/`. Read it with `python -m scripts.show_costs`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COST_LOG_PATH = Path(__file__).resolve().parent / "costs.jsonl"


def record_cost(agent_name: str, result_message: Any) -> None:
    """Append one row for a finished run.

    Call this with the ``ResultMessage`` that ``query()`` yields at the
    end of a run -- it's the only message carrying token usage and
    dollar cost. If a run errors before producing one (e.g. no API key),
    there is nothing to log yet, which is correct: we didn't spend
    anything.
    """
    usage = result_message.usage or {}
    model_usage = result_message.model_usage or {}
    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "session_id": result_message.session_id,
        "models": list(model_usage.keys()),
        "num_turns": result_message.num_turns,
        "stop_reason": result_message.stop_reason,
        "is_error": result_message.is_error,
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
        "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
        "total_cost_usd": result_message.total_cost_usd,
    }
    COST_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with COST_LOG_PATH.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")


def read_all(path: Path = COST_LOG_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def summarize(path: Path = COST_LOG_PATH) -> dict[str, Any]:
    """Total spend, and spend per agent, across every run ever logged."""
    totals: dict[str, Any] = {"total_cost_usd": 0.0, "total_runs": 0, "by_agent": {}}
    for row in read_all(path):
        cost = row.get("total_cost_usd") or 0.0
        totals["total_cost_usd"] += cost
        totals["total_runs"] += 1
        agent_totals = totals["by_agent"].setdefault(
            row["agent"], {"cost_usd": 0.0, "runs": 0, "output_tokens": 0}
        )
        agent_totals["cost_usd"] += cost
        agent_totals["runs"] += 1
        agent_totals["output_tokens"] += row.get("output_tokens") or 0
    return totals
