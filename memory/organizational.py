"""MEMORY layer, organizational tier.

"Organizational: retrieved policy, records, prior decisions, and
customer history. Across the enterprise." Read-only from an agent's
point of view -- see memory/organizational_notes.md for why, and for the
actual content.
"""

from __future__ import annotations

from pathlib import Path

_NOTES_PATH = Path(__file__).resolve().parent / "organizational_notes.md"


def load_organizational_memory() -> str:
    """Return the organizational notes, to fold into an agent's context.

    Most agents don't need this -- it's for the rare case where a policy
    fact genuinely can't be retrieved live from one of the 7 MCP servers
    at run time. Prefer a live tool call over this file whenever one
    exists (see the refund-cap note inside the file itself for why).
    """
    return _NOTES_PATH.read_text()
