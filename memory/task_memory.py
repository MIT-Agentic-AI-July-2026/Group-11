"""MEMORY layer, task tier.

"Task: learned preferences, approved templates, corrections a human made
last time. Across runs of one job. Needs a review path. Bad learning
becomes permanent policy."

Each agent's task memory is one JSON file at ``memory/task/<agent_name>.json``,
holding a list of dated, attributed notes. Unlike organizational memory
(one shared file) or working memory (thrown away when a run ends), task
memory is per-agent and persists across runs on purpose -- it's where "a
human corrected me last time" is supposed to live.

The review path for this tier, in this repo, is git itself: a note only
gets added by a human editing (or approving a PR that edits) the JSON
file below. There is no code path in this repo that lets an agent write
its own task memory -- that's deliberate. An agent that could silently
teach itself new "policy" every run is exactly the risk the reference
deck calls out: "If a human corrects the agent once and that correction
is stored, you have just created policy with no approval workflow and no
owner."
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TASK_MEMORY_DIR = Path(__file__).resolve().parent / "task"


def load_task_memory(agent_name: str) -> list[dict[str, Any]]:
    """Return this agent's task-memory notes, or an empty list if it has none yet.

    To add a note: edit (or add) ``memory/task/<agent_name>.json`` by hand
    and open it for review like any other change -- see the module
    docstring for why there's no ``remember()`` function here for an
    agent to call on its own.
    """
    path = TASK_MEMORY_DIR / f"{agent_name}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text()).get("notes", [])


def format_for_prompt(agent_name: str) -> str:
    """Render this agent's task memory as a short block to append to its
    system prompt. Empty string if there are no notes yet."""
    notes = load_task_memory(agent_name)
    if not notes:
        return ""
    lines = [
        f"- {note['note']} (added by {note['added_by']}, {note['date']})"
        for note in notes
    ]
    return "Corrections a human has made in previous runs:\n" + "\n".join(lines)
